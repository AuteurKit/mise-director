"""Offline checks for the director record and the existing project Markdown."""
# SPDX-License-Identifier: MIT
# Provenance: mise-director v1.3.0 | Author: AuteurKit | Source: https://github.com/AuteurKit/mise-director
import contextlib
import copy
import html
import inspect
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
import xml.etree.ElementTree as ET
from decimal import Decimal
from pathlib import Path
from unittest import mock

import character_asset_lint as cal
import sd20_lint
import shotlist as sl
from sd20_lint import (
    COMPASS,
    FENCE,
    audit,
    audit_sapi,
    audit_sd26,
    audit_svg,
    audit_unit,
    check_ref_caps,
    check_style_policy,
    classify_sapi_margin,
    cross_check_svg,
    declarations,
    html_parity_check,
    joins_line,
    parse_speech_norm,
    read,
    run_speech_probe,
    scan_shot_common,
)
from shotlist import DOF_OPENER_RE, Review, _format_move_line, camera_check, compile_board, markdown, serialize_shot, style_tail

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "evals/photo.txt"
SOURCE_TEXT = read(SOURCE)
PHOTO = json.loads(read(ROOT / "evals/photo.json"))
NHW_PLAN = json.loads(read(ROOT / "evals/neutral_happywan_sample.json"))
NHW_SRC = read(ROOT / "evals/neutral_happywan_sample.txt")
_FENCE = "`" * 3

_BASE_STYLE_LOCK = (
    "风格：35mm有机胶片真人实拍电影质感，高光柔和滚落、暗部丰润有层次；禁3D/CG渲染与HDR感。"
    "灯光：室内暖黄台灯实景光照随距离自然柔和衰减，暗部沉实通透。"
    "色彩：深棕暗影作底、墨蓝衣料为主、米白相纸点缀。"
    "镜头：物理电影定焦光学，柔顺焦面过渡，横竖透视线笔直。"
    "皮肤：自然哑光真实肤质，保留真实毛孔与细微皮纹。表演：克制眼神停顿与自然呼吸微变，情绪不外放。"
    "技术与物理：24fps电影级实拍运动，重力惯性与接触阴影真实，人物外观与基础服化跨镜一致。\n"
    "音频：中文普通话轻声对白清晰贴耳；安静木室底噪。音乐：无配乐。画面纯净，无字幕、水印与乱码。"
)

_STYLE_2D = (
    "风格：精致2D剧场版动画美术质感，干净稳定手绘线稿、通透明快赛璐璐明暗二分。"
    "灯光：室内暖黄窗光与台灯明确受光面与投影边线。"
    "色彩：暖褐旧木与深蓝作底，米白相纸点缀。"
    "镜头：清晰景别切换、前中后手绘分层透视与平稳画面缩放，透视线笔直。"
    "材质：角色肤色与服装呈干净柔和赛璐璐二分阴影与利落轮廓线。表演：眼神转向与口型节奏清晰干脆，情绪借呼吸停顿落位。"
    "技术与物理：24fps动画节奏，眼神与口型同步准确，角色造型跨镜一致。\n"
    "音频：中文普通话轻声对白清晰；安静木室底噪。音乐：无配乐。画面纯净，无字幕、水印与乱码。"
)

_TRACK_A_PHOTO = (
    "3:4 竖版单人定妆肖像，平视近正面，取景从完整发顶到上胸，肩背挺直，双眼自然睁开，目光沉静。"
    "28岁男性，方颌高鼻梁，黑短发偏右分，深灰粗呢翻领外套配双针明线与角质扣。中浅灰无缝背景，左前柔光，"
    "电影剧组实拍棚拍定妆照质感，哑光皮肤质感，皮肤通透，发丝清晰可读，画面干净锐利。单人单幅无字。"
)

_TRACK_A_2D = (
    "3:4 竖版单人定妆立绘，平视近正面，取景从完整发顶到膝下，肩背舒展，双眼自然睁开，目光清亮笃定。"
    "22岁女性，轮廓利落的鹅蛋脸、高挑眉骨与明晰鼻唇线条；银灰中长发偏自身左侧分缝、耳后别一枚青铜细发扣。"
    "身着深靛蓝厚织立领斗篷叠米白亚麻束腰内衬，宽皮腰带稳固承重，金属搭扣与发扣呼应。"
    "中浅灰无缝背景，方向性柔和侧前光，精致 2D 动画角色设定图质感，干净线稿与清晰明暗二分，发丝分组清晰。单人单幅无字。"
)


def _track_b(*, layout="headless", extra_g3="", body="哑光皮肤质感，皮肤通透。", neg="", prefix="3:4 竖版 2×2 四视图角色设定卡。"):
    g3 = (
        f"颈部裁切，完全出框，空手{extra_g3}，等比缩放，灵活留白。"
        if layout == "headless"
        else f"正面全身站姿，空手{extra_g3}。"
    )
    g4 = "全身背面，显示大小各自独立。" if layout == "headless" else "全身背面。"
    lines = [
        prefix,
        "- 格 1（左上）：正脸。",
        "- 格 2（右上）：放松自然正侧面。",
        f"- 格 3（左下）：{g3}",
        f"- 格 4（右下）：{g4}",
        body,
    ]
    if neg:
        lines.append(neg)
    return "\n".join(lines)


def _fenced(*blocks):
    return "\n\n".join(f"{_FENCE}text\n{b}\n{_FENCE}" for b in blocks) + "\n"


def _svg(body, vb="0 0 800 400", attrs="", header=""):
    a = f" {attrs}" if attrs else ""
    return f'{header}<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}"{a}>\n{body}\n</svg>\n'


@contextlib.contextmanager
def _tmp_files(files=None):
    with tempfile.TemporaryDirectory() as folder:
        d = Path(folder)
        for rel, content in (files or {}).items():
            p = d / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, bytes):
                p.write_bytes(content)
            else:
                p.write_text(content, encoding="utf-8")
        yield d


def _audit_svg_str(svg_text, name="t.svg"):
    with _tmp_files({name: svg_text}) as d:
        return audit_svg(d / name)


def _template_css_js():
    tpl = read(ROOT / "templates/HTML_TEMPLATE.md")
    css = re.search(r"```css\r?\n(.*?)\r?\n```", tpl, re.S).group(1).strip().replace("\r\n", "\n")
    js = re.search(r"```javascript\r?\n(.*?)\r?\n```", tpl, re.S).group(1).strip().replace("\r\n", "\n")
    return tpl, css, js


def _style_tmpl(*, skin="皮肤：[皮肤]。", env="环境活动：[环境活动]。", version="v1", tp="占位。", audio="占位。", lens="镜头：[镜头]。", frontmatter=True):
    fm = f"---\nversion: {version}\n---\n" if frontmatter else ""
    return (
        f"{fm}{_FENCE}text\n"
        f"风格：[风格]。灯光：[灯光]。色彩：[色彩]。{lens}{skin}表演：[表演]。技术与物理：{tp}\n"
        f"{env}音频：{audio}音乐：无配乐。禁字幕与水印。\n<时长>秒。9:16。\n{_FENCE}"
    )


def _run_script(script_name, *cli_args, input_text=None, timeout=60, cwd=None):
    return subprocess.run(
        [sys.executable, "-X", "utf8", "-B", str(ROOT / "scripts" / script_name), *[str(a) for a in cli_args]],
        input=input_text, cwd=str(cwd) if cwd is not None else None,
        capture_output=True, text=True, encoding="utf-8", timeout=timeout,
    )


def _run_lint_cli(*cli_args, cwd=None):
    proc = _run_script("sd20_lint.py", *cli_args, cwd=cwd)
    return proc.returncode, (json.loads(proc.stdout) if proc.stdout.strip() else {}), proc.stderr


def _make_plan(model="neutral", *, with_audio=False, strict_style=None, dialogue_rule=None, unit_lock=False, plot_overview=None):
    p = copy.deepcopy(PHOTO)
    p.pop("proposal_only", None)
    p.update(model=model, fps=24, no_music=True)
    p["units"][0]["style"] = _BASE_STYLE_LOCK
    if plot_overview is not None:
        p["units"][0]["plot_overview"] = plot_overview
    if model == "neutral":
        p.update(require_style=True, integer_unit_seconds=True)
    elif strict_style is not None:
        p["strict_style"] = strict_style
    if dialogue_rule:
        p["dialogue_rule"] = dialogue_rule
    p["assets"]["林夏"].update(file="C01林夏.png", role="主角")
    if unit_lock:
        p["assets"]["林夏"]["unit_locks"] = {"U-01": "窄脸短黑发，墨蓝开衫（按单元裁剪）"}
    p["assets"]["旧照"].update(file="P01旧照.png", role="旧照")
    p["assets"]["房间"].update(file="S01房间.png", role="场景")
    if with_audio:
        p["assets"]["林夏音色"] = {
            "kind": "audio", "for": "林夏", "file": "A01林夏.mp3",
            "role": "音色", "lock": "绑定林夏音色，排除底噪",
        }
        p["voices"]["林夏"] = "（参考音色）"
    else:
        p["voices"]["林夏"] = "低中音，咬字轻而清楚"
    return p


def _load_nhw():
    return copy.deepcopy(NHW_PLAN), NHW_SRC


def _check_pass(tc, plan, src=None, **kw):
    units, rep = compile_board(plan, SOURCE_TEXT if src is None else src, **kw)
    tc.assertTrue(rep["pass_text"], (rep["veto"], rep["revise"]))
    return units, rep


def _check_veto(tc, plan, needle=None, src=None, **kw):
    _, rep = compile_board(plan, SOURCE_TEXT if src is None else src, **kw)
    tc.assertFalse(rep["pass_text"])
    if needle is not None:
        tc.assertTrue(any(needle in v for v in rep["veto"]), (needle, rep["veto"]))
    return rep


class BoardTests(unittest.TestCase):
    def setUp(self):
        self.plan = copy.deepcopy(PHOTO)
        self.unit = self.plan["units"][0]
        self.one, self.two, self.three = self.unit["shots"]

    def run_board(self):
        return compile_board(self.plan, SOURCE_TEXT)

    def rejects(self, reason):
        return _check_veto(self, self.plan, reason)

    def test_readable_neutral(self):
        units, result = _check_pass(self, self.plan)
        body = markdown(self.plan, units, result)
        for absent in ("单幅电影剧照", "**图片提示词**", "操作员上传清单", "我回来了。。"):
            self.assertNotIn(absent, body)
        for req in ("夜内，木桌", "50mm", "（音效：脚步声停）"):
            self.assertIn(req, units[0]["video"])

    def test_question(self):
        self.plan["beats"][-1].update(line="她走了？", quote="她走了？")
        self.three["steps"][1]["speech"][1] = "她走了？"
        units, _ = _check_pass(self, self.plan, SOURCE_TEXT.replace("我回来了。", "她走了？"))
        self.assertIn("“她走了？”", units[0]["video"])
        self.assertNotIn("？。", units[0]["video"])

    def test_missing_beat(self):
        self.two["owns"] = []
        self.rejects("唯一归属")

    def test_missing_source(self):
        self.plan["beats"][1]["quote"] = "扔下相片"
        self.rejects("原文缺失")

    def test_lost_punctuation(self):
        self.three["steps"][1]["speech"][1] = "我回来了"
        self.rejects("逐字复原")

    def test_chain(self):
        self.three["in"]["旧照"] = "左手"
        self.rejects("首态未承接")

    def test_action_evidence(self):
        self.two["steps"][-1].pop("changes")
        self.rejects("动作证据")

    def test_axis(self):
        self.two["axis"] = "对侧"
        self.rejects("重定场")

    def test_screen(self):
        self.two["screen"]["林夏"] = "左"
        self.rejects("翻转")

    def test_look(self):
        self.one["screen"]["旧照"] = "左"
        self.one["looks"] = [["林夏", "旧照", "右"]]
        self.rejects("错误方向")

    def test_time(self):
        self.two["steps"][0]["until"] = 2.1
        self.rejects("落点越界")

    def test_vertical(self):
        self.three["heights"] = [0, 1.6]
        self.rejects("高差")

    def test_projection(self):
        self.one["projection"] = {"gate_mm": 36, "points": [[1.2, 0, 1.0]]}
        self.rejects("超出视锥")

    def test_costume(self):
        self.plan["assets"]["林夏"]["conflicts"] = ["白西装"]
        self.one["composition"] += "，换成白西装"
        self.rejects("版本矛盾")

    def test_contradictory_camera(self):
        self.one["move"] = "固定机位推近"
        self.rejects("冲突")

    def test_veto_blocks_even_above_90(self):
        self.two["purpose"] = "把待定照片放回桌面观察细节"
        self.assertEqual(self.rejects("占位内容")["minimum"], 95)

    def test_score_repair(self):
        self.two.update(purpose=self.two["reason"], light="电影感拉满的暖黄台灯光晕")
        result = self.run_board()[1]
        self.assertFalse(result["veto"])
        self.assertFalse(result["pass_text"])
        self.assertIn("U-01-S02", result["below_90"])
        self.two.update(purpose="把磨损的纸角单独交给观众", light="灯从左上压出纸边短影，后方木纹虚化")
        _check_pass(self, self.plan)

    def test_safe_recovery(self):
        self.three.pop("in")
        self.three["steps"][-1].pop("until")
        self.three["steps"][1]["speech"][1] = None
        self.one["purpose"] = "视线落向褪色相纸。视线落向褪色相纸。"
        units, result = _check_pass(self, self.plan)
        self.assertEqual(len(result["repairs"]), 4)
        self.assertEqual(units[0]["video"].count("我回来了。"), 1)
        self.assertEqual(units[0]["shots"][2]["shot"]["in"], units[0]["shots"][1]["shot"]["out"])
        self.assertNotIn("in", self.three)

    def test_failed_export_writes_nothing(self):
        self.one["seconds"] = 0
        with _tmp_files({"plan.json": json.dumps(self.plan)}) as d:
            out = d / "out.md"
            run = _run_script("shotlist.py", d / "plan.json", "--source", SOURCE, "--out", out)
            self.assertEqual(run.returncode, 1)
            self.assertFalse(out.exists())

    def test_cross_scene_carry(self):
        self.unit["shots"].pop()
        self.unit["seconds"] = 4
        scene = copy.deepcopy(self.plan["scenes"]["1-1"])
        scene["opening"] = dict(self.three["in"], 旧照="桌上")
        self.plan["scenes"]["1-2"] = scene
        self.plan["beats"][-1]["scene"] = "1-2"
        self.plan["units"].append(dict(self.unit, id="U-02", scene="1-2", transition="视线接反打",
                                       carry=["旧照"], seconds=3, shots=[self.three]))
        self.rejects("跨场接力不符")

    def test_multi_unit(self):
        self.unit["shots"].pop()
        self.unit["seconds"] = 4
        self.plan["units"].append(dict(self.unit, id="U-02", seconds=3, shots=[self.three]))
        _check_pass(self, self.plan)
        self.three["in"]["旧照"] = "桌面平放"
        self.rejects("首态未承接")

    def test_english_fragments(self):
        self.assertTrue(joins_line(["Well? Yes."], ["Well?", "Yes."]))
        self.assertFalse(joins_line(['"Well?" Yes.'], ["Well?", "Yes."]))
        self.assertFalse(joins_line(["Well? Yes."], ["Well?", "Well?", "Yes."]))

    def sd20(self):
        self.plan.update(model="Seedance 2.0", dialogue_rule="仅林夏开口")
        self.unit.update(style="风格：暖褐，夜内现场声。")
        self.plan["assets"]["林夏"].update(file="夏.png", role="面貌")
        return _check_pass(self, self.plan)[0][0]

    def test_handle_order_and_pairs(self):
        u = self.sd20()
        self.assertEqual(declarations("@棋 @比例 (棋) — 说明 @棋"), ["棋", "比例"])
        self.assertTrue(audit_unit(u["operator"], u["video"], pairs=[["夏", "乙"]], strict_style=False)[0])
        self.assertTrue(audit_unit(u["operator"], u["video"].replace("@夏", "@李"), strict_style=False)[0])

    def test_project_columns(self):
        u = self.sd20()
        errs_bg, warns_bg, _, _ = audit_unit(u["operator"], u["video"].replace("机位：", "机位：背景虚化"), strict_style=False)
        self.assertEqual(errs_bg, [])
        self.assertTrue(any("机位提及背景" in w and "软提示" in w for w in warns_bg), warns_bg)
        for bad in ("机位：50mm近景眼眸和鞋跟", "机位：Ref2VA", "机位：" + "长" * 5000):
            self.assertTrue(audit_unit(u["operator"], u["video"].replace("机位：", bad), strict_style=False)[0])

    def test_markdown_html(self):
        u = self.sd20()
        body = _fenced(u["operator"], u["video"])
        page = '<div class="prompt-block">' + html.escape(u["video"]) + '</div>'
        self.assertEqual(FENCE.findall(body)[1], u["video"])
        self.assertNotIn("HTML", str(audit(body, page=page)["errors"]))
        self.assertIn("HTML", str(audit(body, page=page.replace("林夏", "林秋"))["errors"]))

    def test_listener_and_speaker_have_distinct_performance(self):
        self.three["faces"].append("听者")
        self.three["visible"].append("听者")
        self.plan["assets"]["听者"] = {"kind": "image", "lock": "短发与灰外套"}
        self.rejects("逐人覆盖")
        self.three["acting"]["听者"] = {"cue": "问候落下时", "response": "眉头松开，闭唇听完"}
        video = self.sd20()["video"]
        self.assertIn("- 听者：问候落下时", video)
        self.assertEqual(video.count("⚠️⚠️⚠️微表演细节："), 2)
        self.assertEqual(video.count("我回来了。"), 1)

    def test_missing_acting(self):
        self.plan["micro_acting_mode"] = "separate"
        self.three.pop("acting")
        self.rejects("逐人覆盖")
        self.three["faces"] = []
        self.rejects("主动视线缺微表演")

    def test_empty_performance(self):
        self.three["acting"]["林夏"]["response"] = "非常激动"
        self.rejects("缺可见表演")

    def test_bare_string_acting_rejected(self):
        self.three.pop("faces")
        self.three["acting"] = "问候说完，眼睫缓缓垂下"
        self.rejects("逐人覆盖")

    def test_insert_has_no_face(self):
        self.two["acting"] = {"林夏": {"cue": "手抬起", "response": "失望地垂眼"}}
        self.rejects("无可读面孔")

    def test_insert_read_point(self):
        self.two["focus"] = "桌面"
        self.rejects("必读部位")

    def test_copy_box(self):
        self.one["looks"] = [["林夏", "旧照", "左"]]
        self.one["screen"]["旧照"] = "左"
        self.one["cut_on"] = "指尖将触到纸边时"
        u = self.sd20()
        self.assertIn("林夏面朝画左", u["video"])
        action_lines = [ln for ln in u["video"].splitlines() if ln.startswith("动作：")]
        self.assertTrue(action_lines and all(ln.startswith("动作：①") for ln in action_lines))
        self.assertTrue(all("画左" not in ln and "画右" not in ln for ln in action_lines))
        self.assertEqual(audit_unit(u["operator"], u["video"], strict_style=False)[:2], ([], []))
        self.assertIn("指尖将触到纸边时，硬切镜头2", u["video"])
        errors = audit_unit(u["operator"], u["video"].replace("⚠️⚠️⚠️微表演细节：", "", 1), strict_style=False, acting_shots={1, 3})[0]
        self.assertTrue(any("微表演与镜头记录不一致" in msg for msg in errors))

    def test_single_voice_line(self):
        self.three["acting"]["林夏"]["cue"] = "听见“我回来了。”瞬间"
        _check_pass(self, self.plan)
        self.three["acting"]["林夏"]["response"] = "我回来了。"
        self.rejects("不复述整句对白")

    def test_raw_cut(self):
        u = self.sd20()
        for before, after in (("[2-4s]", "[2.1-4s]"), ("7秒。9:16。", "8秒。9:16。"), ("镜头2", "镜头1")):
            self.assertTrue(audit_unit(u["operator"], u["video"].replace(before, after), strict_style=False)[0])

    def test_visual_anchor_layout_and_compass_ban(self):
        u = self.sd20()
        for req in ("⚠️空间布局（以主视角面对夜内木桌与暗窗为统一舞台）：", "- 布局与人物：", "- 动作与构图边界："):
            self.assertIn(req, u["video"])
        self.assertEqual(audit_unit(u["operator"], u["video"], strict_style=False)[0], [])
        for bad_compass in ("赌桌西北侧", "东墙百叶窗", "北偏西过肩", "west side of the room"):
            errs = audit_unit(u["operator"], u["video"].replace("桌边齐胸侧拍", bad_compass), strict_style=False)[0]
            self.assertTrue(any("罗盘方位词" in m for m in errs), (bad_compass, errs))
        errs_abs = audit_unit(u["operator"], u["video"].replace("桌边齐胸侧拍", "架在位置A外侧平拍"), strict_style=False)[0]
        self.assertTrue(any("抽象位置代号" in m for m in errs_abs), errs_abs)

    def test_natural_dialogue_interruptions_overlaps_and_rule_conflicts(self):
        self.plan["model"] = "Seedance 2.0"
        self.plan.pop("dialogue_rule", None)
        self.unit["style"] = _BASE_STYLE_LOCK
        self.plan["assets"]["林夏"].update(file="夏.png", role="面貌")
        self.plan["assets"]["陈默"] = {"kind": "image", "lock": "深色外套青年", "file": "默.png", "role": "面貌"}
        self.plan["voices"]["陈默"] = "低哑快语速"
        self.plan["beats"] = [
            {"id": "A", "scene": "1-1", "quote": "她走到木桌前。"},
            {"id": "B", "scene": "1-1", "quote": "她低头看旧照。"},
            {"id": "C", "scene": "1-1", "quote": "我回来——", "speaker": "林夏", "line": "我回来——"},
            {"id": "D", "scene": "1-1", "quote": "别说！", "speaker": "陈默", "line": "别说！"},
        ]
        custom_source = "她走到木桌前。\n她低头看旧照。\n>`我回来——`\n>`别说！`\n"
        self.three.update(
            owns=["C", "D"],
            visible=list(dict.fromkeys(self.three["visible"] + ["陈默"])),
            faces=["林夏", "陈默"],
            lens="85mm长焦定焦，F1.4极浅景深",
            steps=[
                {"action": "她微抬下颌欲解释", "until": 1.4, "speech": ["C", "我回来——"], "delivery": "急促开口"},
                {"action": "陈默骤然吸气抢话打断", "from": 1.2, "until": 3.0, "speech": ["D", "别说！"], "delivery": "压声急喝"},
            ],
            acting={
                "林夏": {"cue": "听到别说！骤然被截断", "response": "嘴唇微张停住，呼吸一滞"},
                "陈默": {"cue": "未等我回来——说完抢话", "response": "眉心骤紧、胸腔急吸气后发声"},
            },
        )
        self.three["screen"]["陈默"] = "左" if self.three["screen"].get("林夏") == "右" else "右"
        u = _check_pass(self, self.plan, custom_source)[0][0]
        self.assertIn("85mm长焦定焦，F1.4极浅景深", u["video"])
        self.assertNotIn("⚠️对白规则：", u["video"])
        self.assertIn("5.2至7秒", u["video"])
        self.assertEqual(audit_unit(u["operator"], u["video"], strict_style=True)[:2], ([], []))

        rigid_video = u["video"].replace(
            "⚠️本视频严格只有3个镜头",
            "⚠️对白规则：中文原声对白，口型精准匹配，听者保持闭口，禁叠加任何字幕。\n⚠️本视频严格只有3个镜头",
        )
        self.assertTrue(any("对白规则过于绝对" in m for m in audit_unit(u["operator"], rigid_video, strict_style=True)[0]))
        bad_mime = u["video"].replace("嘴唇微张停住", "听者跟读台词")
        self.assertTrue(any("跟读" in m for m in audit_unit(u["operator"], bad_mime, strict_style=True)[0]))


def _sample_unit(
    *,
    fps="24fps",
    music="无配乐",
    light="后景书架柔和虚焦；暖阳透过窗帘漫入室内，映亮杯沿微光",
    action="①0至2.0秒林夏抬头望向桌对面，林夏（参考音色）平静开口：{Hello world.}；②2.0至5.0秒林夏轻放瓷杯，静候回应。",
    tail_color="60:30:10——60%浅木墙面与窗帘 / 30%米白针织衫 / 10%陶瓷杯点缀",
    media_root=None,
    audio_root=None,
    with_audio=True,
    spoken=True,
):
    roots = [
        *([] if media_root is None else [f"  • 视觉资产根：{media_root}"]),
        *([] if audio_root is None else [f"  • 角色音色根：{audio_root}"]),
    ]
    roots_block = ("\n- 本地素材根路径：\n" + "\n".join(roots)) if roots else ""
    aud_slot = "\n- 音频参考：\n  1. @林夏声 ← 林夏声.mp3 (林夏音色)" if with_audio else ""
    op = (
        "【Unit U-01 操作员上传清单】\n"
        f"- 平台与规格：Seedance 2.0 | 5s | 9:16 竖屏{roots_block}\n"
        f"- 图片参考：\n  1. @林夏 ← 角色\\林夏.png (林夏){aud_slot}"
    )
    aud_decl = "\n@林夏声 (林夏音色) — 绑定林夏，仅参考音色与共鸣，不复述原音频台词，排除环境声与底噪。" if with_audio else ""
    acting_block = "\n⚠️⚠️⚠️微表演细节：\n- 林夏：话音落下前喉结轻动，说完平稳眨眼一次。" if spoken else ""
    video = (
        f"@林夏 (林夏) — 短黑发，米白针织衫。{aud_decl}\n\n"
        "单镜头（one-shot，无剪辑）。\n"
        "⚠️空间布局（以主视角面对室内木桌与明窗为统一舞台）：\n"
        "- 布局与人物：木桌居中，林夏立于木桌前侧面对窗口。\n"
        "⚠️本视频严格只有1个镜头。\n\n"
        "[0-5s] 镜头1\n"
        "机位：50mm标准定焦，F2.0浅景深，齐眼中近景，林夏落画左三分线面向画右。\n"
        "摄影机运动：固定机位，焦点稳锁在林夏双眸上。\n"
        f"背景与光影：{light}。\n"
        f"动作：{action}{acting_block}\n\n"
        "风格：真人实拍电影质感，自然写实影调。"
        "灯光：仅使用室内实景日光与台灯（5600K自然日光与3000K桌面暖光），伴极微弱室内空气感。"
        f"色彩：{tail_color}。"
        "镜头：大光圈物理电影定焦，柔顺焦面过渡与自然焦外剥离，180°快门运动模糊，无光学畸变。"
        "皮肤：自然哑光真皮肤。表演：眼神与呼吸驱动的克制真实微表演，情绪通过细微停顿显露。"
        f"技术与物理：{fps}电影级运动，重力与接触阴影真实，身份与基础服化跨镜一致。\n"
        f"环境活动：室内安静整洁。音频：英文原声对白；室内自然混响与窗外轻风。音乐：{music}。禁字幕与水印。\n"
        "5秒。9:16。"
    )
    return op, video, _fenced(op, video)


class Sd20LintUpgradeTests(unittest.TestCase):
    def test_profile_fps_and_music_policy(self):
        op, video, _ = _sample_unit(fps="30fps", music="轻柔原声钢琴铺底")
        errs_def = audit_unit(op, video, strict_style=True)[0]
        self.assertTrue(any("帧率" in e for e in errs_def) and any("无配乐" in e for e in errs_def), errs_def)
        self.assertEqual(audit_unit(op, video, strict_style=True, fps="30fps", no_music=False)[:2], ([], []))

        op25, video25, _ = _sample_unit(fps="25fps", music="轻柔钢琴配乐")
        self.assertEqual(audit_unit(op25, video25, strict_style=True, fps=None, no_music=False)[0], [])
        self.assertTrue(audit_unit(op25, video25.replace("25fps", "电影帧率"), strict_style=True, fps=None, no_music=False)[0])

        _, _, md = _sample_unit(fps="30fps", music="温暖轻缓原声吉他配乐")
        with _tmp_files({"bright.md": md, "profile.json": json.dumps({"fps": "30fps", "no_music": False})}) as d:
            rc, data, err = _run_lint_cli(d / "bright.md", "--profile", d / "profile.json")
            self.assertEqual((rc, data["errors"], data["review"]), (0, [], []), err or data)

    def test_action_screen_side_and_kelvin_warnings(self):
        op, vid, _ = _sample_unit(action="①0至2.0秒林夏立于画左桌旁，林夏（参考音色）开口：{Hello world.}；②2.0至5.0秒她停住呼吸。")
        e, w, _, _ = audit_unit(op, vid, strict_style=True)
        self.assertEqual(e, [])
        self.assertTrue(any("动作栏含画面方位词" in x and "软提示" in x for x in w), w)

        op_d, vid_d, _ = _sample_unit(action="①0至2.0秒林夏直视桌对面，林夏（参考音色）平静开口：{画左那张旧照还在吗？}；②2.0至5.0秒林夏垂眼等待。")
        ed, wd, _, _ = audit_unit(op_d, vid_d, strict_style=True)
        self.assertEqual(ed, [])
        self.assertFalse(any("动作栏含画面方位词" in x for x in wd), wd)

        for kw, needle in (
            ({"light": "后景书架柔和虚焦；5800K冷白窗光压出清冷氛围"}, "单镜背景与光影含色温刻度"),
            ({"tail_color": "60:30:10——60%深灰墙 / 30%2700K暖灯墙 / 10%金扣"}, "尾段色彩占比含色温刻度"),
        ):
            ek, wk, _, _ = audit_unit(*_sample_unit(**kw)[:2], strict_style=True)
            self.assertEqual(ek, [])
            self.assertTrue(any(needle in x for x in wk), (needle, wk))

    def test_broadened_abstract_pos_and_removed_patch_words(self):
        for tok in ("站位A", "点位B2", "区域C", "位置D1"):
            op, vid, _ = _sample_unit(action=f"①0至2.0秒林夏退至{tok}，林夏（参考音色）低声：{{Hello world.}}；②2.0至5.0秒她稳住脚步。")
            errs = audit_unit(op, vid, strict_style=True)[0]
            self.assertTrue(any("抽象位置代号" in e for e in errs), (tok, errs))
        op_c, vid_c, _ = _sample_unit(action="①0至2.0秒林夏按咏春步法收肘落腕，林夏（参考音色）开口：{Hello world.}；②2.0至5.0秒林夏回身稳立。")
        self.assertEqual(audit_unit(op_c, vid_c, strict_style=True)[:2], ([], []))

    def test_speech_norm_matching(self):
        _, _, md = _sample_unit(action="①0至3.5秒林夏轻声开口，林夏（参考音色）低语：{And the wine she drank in ninety-four…}；②3.5至5.0秒她沉默垂眸。")
        raw_script = "> `And the wine she drank in '94…`\n"
        self.assertTrue(any("对白分片与定稿原文不符" in e for e in audit(md, script=raw_script)["errors"]))
        self.assertEqual(audit(md, script=raw_script, speech_norm=[("in '94…", "in ninety-four…")])["errors"], [])
        with _tmp_files({"ep.md": md, "script.md": raw_script}) as d:
            rc, data, err = _run_lint_cli(d / "ep.md", "--script", d / "script.md", "--speech-norm", "in '94…=in ninety-four…")
            self.assertEqual((rc, data["errors"]), (0, []), err or data)

    def test_svg_audit_clean_leaks_overflow_and_overlap(self):
        clean_svg = _svg(
            '  <g transform="translate(100, 80)">\n'
            '    <text x="0" y="0" font-size="14" text-anchor="middle">主舞台俯视图</text>\n'
            '    <text x="0" y="40" font-size="12"><tspan>前段</tspan><tspan dx="6">后段</tspan></text>\n'
            '    <text x="0" y="0" font-size="12" transform="rotate(45)">旋转忽略重叠</text>\n'
            '  </g>',
            vb="0 0 1000 600", attrs='data-assets="S33.png"',
            header='<?xml version="1.0" encoding="UTF-8"?>\n<!-- underlying-assets: @C01林夏, S33.png -->\n',
        )
        leak_svg = _svg(
            '  <text x="50" y="50" font-size="12">@C01林夏 站位</text>\n'
            '  <text x="50" y="100" font-size="12"><tspan>背景 S33.png</tspan><tspan x="50" dy="18">voice.mp3</tspan></text>',
            vb="0 0 800 500",
        )
        overflow_svg = _svg(
            '  <g transform="translate(790, 50)"><text x="20" y="0" font-size="14">右侧明显超出画布边界标签</text></g>',
            vb="0 0 800 500",
        )
        overlap_svg = _svg(
            '  <text x="200" y="200" font-size="14" text-anchor="middle">主角初始站位</text>\n'
            '  <text x="202" y="201" font-size="14" text-anchor="middle">对手正面站位</text>',
            vb="0 0 800 500",
        )
        with _tmp_files({
            "clean.svg": clean_svg, "leak.svg": leak_svg, "overflow.svg": overflow_svg,
            "overlap.svg": overlap_svg, "board.md": _sample_unit()[2],
        }) as d:
            ec, wc, ic = audit_svg(d / "clean.svg")
            self.assertEqual((ec, wc, ic["overlaps"], ic["overflows"]), ([], [], 0, 0))
            el, _, il = audit_svg(d / "leak.svg")
            self.assertTrue(any("SVG 含底层句柄或文件名泄漏" in e for e in el) and len(il["leaks"]) >= 3)
            eo, wo, io_ = audit_svg(d / "overflow.svg")
            self.assertTrue(eo == [] and io_["overflows"] >= 1 and any("超出画布" in w for w in wo))
            eov, wov, iov = audit_svg(d / "overlap.svg")
            self.assertTrue(eov == [] and iov["overlaps"] == 1 and any("文字重叠" in w for w in wov))

            rc_c, dc, _ = _run_lint_cli(d / "board.md", "--svg", d / "clean.svg")
            self.assertEqual((rc_c, len(dc["svg_checks"]), dc["svg_checks"][0]["overlaps"]), (0, 1, 0))
            rc_l, dl, _ = _run_lint_cli(d / "board.md", "--svg", d / "leak.svg")
            self.assertEqual(rc_l, 1)
            self.assertTrue(any("SVG 含底层句柄或文件名泄漏" in e for e in dl["errors"]))

    def test_check_files_existing_missing_and_overrides(self):
        with _tmp_files({
            "imgs/角色/林夏.png": b"png", "auds/林夏声.mp3": b"mp3", "alt_auds/林夏声.mp3": b"mp3",
        }) as d:
            md_path = d / "board.md"
            md_path.write_text(_sample_unit(media_root=str(d / "imgs"), audio_root=str(d / "auds"))[2], encoding="utf-8")
            rc_ok, d_ok, err = _run_lint_cli(md_path, "--check-files")
            self.assertEqual((rc_ok, d_ok["files"]["checked"], d_ok["files"]["missing"]), (0, 2, []), err or d_ok)

            (d / "auds/林夏声.mp3").unlink()
            rc_m, d_m, _ = _run_lint_cli(md_path, "--check-files")
            self.assertEqual((rc_m, len(d_m["files"]["missing"])), (1, 1))
            self.assertTrue(any("缺失参考文件 @林夏声" in e for e in d_m["errors"]))

            rc_o, d_o, _ = _run_lint_cli(md_path, "--check-files", "--audio-root", d / "alt_auds")
            self.assertEqual((rc_o, d_o["files"]["missing"]), (0, []), d_o)

    def test_sapi_silent_and_spoken_windows(self):
        files = {
            "silent.md": _sample_unit(with_audio=False, spoken=False, action="①0至2.5秒林夏推开木门走向桌前；②2.5至5.0秒林夏伸手拂过相框停住。")[2],
            "ok.md": _sample_unit(action="①0至3.0秒林夏抬头望向桌对面，林夏（参考音色）平静开口：{Hello world.}；②3.0至5.0秒她静候回应。")[2],
            "bad.md": _sample_unit(action="①0至0.4秒林夏急声开口，林夏（参考音色）开口：{That's all the ink you're getting from me.}；②0.4至5.0秒她收回目光。")[2],
        }
        with _tmp_files(files) as d:
            rc_s, ds, _ = _run_lint_cli(d / "silent.md", "--sapi")
            self.assertEqual((rc_s, ds["sapi"]["spans"], ds["sapi"]["overruns"]), (0, 0, 0), ds)
            if sys.platform != "win32":
                self.skipTest("SAPI speech_probe.ps1 requires Windows")
            rc_ok, dok, err = _run_lint_cli(d / "ok.md", "--sapi")
            self.assertEqual((rc_ok, dok["sapi"]["spans"], dok["sapi"]["overruns"]), (0, 1, 0), err or dok)
            self.assertGreater(dok["sapi"]["min_margin"], 0.2)
            rc_bad, dbad, _ = _run_lint_cli(d / "bad.md", "--sapi")
            self.assertEqual((rc_bad, dbad["sapi"]["overruns"]), (1, 1), dbad)
            self.assertTrue(any("SAPI 净发声超窗" in e for e in dbad["errors"]), dbad["errors"])

    def test_intra_unit_continuity_allowed_but_cross_unit_flagged(self):
        op = "【Unit U-01 操作员上传清单】\n- 平台与规格：Seedance 2.0 | 8s | 9:16 竖屏\n- 图片参考：\n  1. @林夏 ← 角色\\林夏.png (林夏)"
        base_video = (
            "@林夏 (林夏) — 深栗棕长卷发，深黑双排扣羊绒大衣，右袖撕裂渗血。\n\n"
            "多机位剪辑（multi-shot）。\n⚠️空间布局（以主视角面对斜停哑黑车身掩体侧为统一舞台）：\n"
            "- 布局与人物：哑黑越野车掩体侧紧贴湿水泥地，林夏扑倒翻滚后背靠下门板稳住重心。\n"
            "⚠️本视频严格只有2个镜头，镜间清晰硬切。\n\n"
            "[0-5.0s] 镜头1\n"
            "机位：35mm广角定焦，F2.8中景深，低位齐膝斜拍车身外侧积水通道；林夏自画左斜扑滚向画右车身掩体下。\n"
            "摄影机运动：低位平稳右摇跟入防弹车身掩体后稳停。\n"
            "背景与光影：中景深保持人物、车身与远处冷暗废仓整体清晰；冷青白工业顶光映亮飞溅水花，滚入车侧后沉入低暗掩体氛围。\n"
            "动作：①0至5.0秒林夏扑倒在地顺势连翻一圈滚躲进哑黑防弹车身掩体下，背脊抵实冷硬车门 <重砸水洼声与衣料摩擦声>。\n"
            "⚠️⚠️⚠️微表演细节：\n- 林夏：滚抵车门时紧咬牙关强压痛颤，双肩抵实车身稳住重心。\n⚠️滚抵车侧掩体，硬切镜头2。\n\n"
            "[5.0-8.0s] 镜头2\n"
            "机位：85mm长焦定焦，F1.8极浅景深，低位齐肩沿车身贴拍背靠防弹下门板的林夏紧近景；林夏落画中偏右面向画左。\n"
            "摄影机运动：承接上镜剧烈翻滚后转为绝对稳停的固定机位，焦点稳锁渗血右袖与咬牙稳息的面庞。\n"
            "背景与光影：斜向防弹车门下缘与冷湿地面重度虚焦化作深黑暗底；掩体下低沉冷暗的工业光映亮右袖湿亮血泽与鼻颊冷汗。\n"
            "动作：①5.0至8.0秒背靠车门稳住呼吸的林夏垂眼扫过渗血右袖半拍，左手轻托伤臂下方收稳急促起伏的胸腔 <齿缝克制急息声>。\n"
            "⚠️⚠️⚠️微表演细节：\n- 林夏：垂眼确认裂口后咬肌收紧，放缓吸气节奏压住痛颤。\n\n"
            f"{_BASE_STYLE_LOCK}\n8秒。9:16。"
        )
        self.assertEqual(audit_unit(op, base_video, strict_style=True)[:2], ([], []))
        e1 = audit_unit(op, base_video.replace("低位平稳右摇跟入防弹车身掩体后稳停。", "承接上镜扑救动势右摇跟入防弹车身掩体后稳停。"), strict_style=True)[0]
        self.assertTrue(any("单元首镜含跨片段相对指代" in e for e in e1), e1)
        e2 = audit_unit(op, base_video.replace("背靠车门稳住呼吸的林夏", "承接上单元姿势的林夏"), strict_style=True)[0]
        self.assertTrue(any("跨单元相对指代" in e for e in e2), e2)

    def test_medium_adaptive_style_block_and_branch_leaks(self):
        op, video, _ = _sample_unit()
        render_vid = video.replace("风格：真人实拍电影质感，自然写实影调。", "风格：真人实拍电影渲染质感（或按项目选胶片），自然写实影调。")
        er, wr, _, _ = audit_unit(op, render_vid, strict_style=True, medium="photoreal")
        self.assertEqual(er, [])
        self.assertTrue(any("CG/渲染触发词" in w for w in wr) and any("条件分支说明" in w for w in wr), wr)

        vid_3d = video.replace("真人实拍电影质感", "高精度风格化3D剧场版动画质感").replace("皮肤：自然哑光真皮肤。", "材质：哑光次表面柔光质感。")
        self.assertEqual(audit_unit(op, vid_3d, strict_style=True, medium="stylized3d")[:2], ([], []))
        e3b = audit_unit(op, vid_3d.replace("高精度风格化3D剧场版动画质感", "高精度风格化3D剧场版动画质感；禁3D渲染"), strict_style=True, medium="stylized3d")[0]
        self.assertTrue(any("风格化 3D 媒介下风格锁含冲突禁词" in e for e in e3b), e3b)

        vid_no_skin = video.replace("皮肤：自然哑光真皮肤。", "")
        vid_obj = vid_no_skin.replace("表演：眼神与呼吸驱动的克制真实微表演，情绪通过细微停顿显露。", "")
        self.assertTrue(any("风格锁字段" in e for e in audit_unit(op, vid_no_skin, strict_style=True, medium="photoreal")[0]))
        self.assertEqual(audit_unit(op, vid_no_skin, strict_style=True, medium="2d")[0], [])
        self.assertEqual(audit_unit(op, vid_no_skin, strict_style=True, medium="photoreal", object_only=True)[0], [])
        self.assertEqual(audit_unit(op, vid_obj, strict_style=True, medium="photoreal", object_only=True)[0], [])
        self.assertTrue(any("风格锁字段" in e for e in audit_unit(op, vid_obj, strict_style=True, medium="2d")[0]))

        with _tmp_files({"ep3d.md": _fenced(op, vid_3d), "obj.md": _fenced(op, vid_obj)}) as d:
            self.assertEqual(_run_lint_cli(d / "ep3d.md")[0], 1)
            rc3, d3, e3 = _run_lint_cli(d / "ep3d.md", "--medium", "stylized3d")
            self.assertEqual((rc3, d3["errors"]), (0, []), e3 or d3)
            rco, do, eo = _run_lint_cli(d / "obj.md", "--object-only")
            self.assertEqual(rco, 0, eo or do)

    def test_ten_field_strict_enforcement_and_legacy_rejection(self):
        op, base_vid, _ = _sample_unit()
        head = base_vid[:base_vid.rfind("\n风格：")]

        style_blocks = re.findall(r"```text\n(.*?)\n```", read(ROOT / "references/STYLE_BLOCK.md"), flags=re.S)
        self.assertEqual(len(style_blocks), 1)
        for sb in style_blocks:
            self.assertEqual(audit_unit(op, f"{head}\n{sb}\n5秒。9:16。", strict_style=True, medium="photoreal")[:2], ([], []))

        pre_blocks = [b for b in re.findall(r"```text\n(.*?)\n```", read(ROOT / "evals/sample_sd20_prompts.md"), re.S) if not b.startswith("【Unit ")]
        self.assertEqual(len(pre_blocks), 2)
        for p in pre_blocks:
            self.assertEqual(audit_unit("", p, strict_style=True, medium="photoreal")[:2], ([], []))

        old_9 = base_vid.replace("表演：眼神与呼吸驱动的克制真实微表演，情绪通过细微停顿显露。", "")
        for cand, med in (
            (old_9, "photoreal"),
            (old_9.replace("皮肤：自然哑光真皮肤。", "材质：风格化3D材质。"), "stylized3d"),
        ):
            self.assertTrue(any("风格锁字段、次序或帧率不符" in e for e in audit_unit(op, cand, strict_style=True, medium=med)[0]))

        obj_8 = old_9.replace("皮肤：自然哑光真皮肤。", "")
        for cand in (obj_8, obj_8.replace("环境活动：室内安静整洁。", ""), old_9.replace("皮肤：自然哑光真皮肤。", "材质：哑光旧木与黄铜质感。")):
            self.assertEqual(audit_unit(op, cand, strict_style=True, medium="photoreal", object_only=True)[0], [])

        for med in ("2d", "stylized3d", "painterly"):
            self.assertEqual(audit_unit(op, base_vid.replace("皮肤：自然哑光真皮肤。", "材质：手绘质感层次清晰。"), strict_style=True, medium=med)[0], [])
            self.assertEqual(audit_unit(op, base_vid.replace("皮肤：自然哑光真皮肤。", ""), strict_style=True, medium=med)[0], [])

        legacy_14 = (
            "风格：真人实拍电影质感。摄影：自然构图。灯光：5600K自然日光。色彩：冷灰与暖褐。"
            "镜头：物理定焦，180°快门。皮肤：自然哑光真皮肤。表演：克制微表演。物理：重力真实。"
            "构图：三分法。连续性：全镜一致。技术：24fps电影级运动。\n"
            "环境活动：室内安静。音频：英文原声对白；自然混响。音乐：无配乐。禁字幕与水印。"
        )
        swapped = (
            "风格：真人实拍电影质感。色彩：冷灰与暖褐。灯光：5600K日光。"
            "镜头：物理定焦，180°快门。皮肤：自然哑光真皮肤。表演：克制微表演。技术与物理：24fps电影级运动。\n"
            "环境活动：安静。音频：英文原声对白。音乐：无配乐。禁字幕与水印。"
        )
        bad_variants = [
            f"{head}\n{legacy_14}\n5秒。9:16。",
            f"{head}\n{swapped}\n5秒。9:16。",
            re.sub(r"技术与物理：[^\n]+", "", base_vid),
            base_vid.replace("色彩：", "灯光：重复灯光。色彩：", 1),
            *(base_vid.replace("灯光：", lo + "灯光：", 1) for lo in ("摄影：暗调曝光。", "构图：居中构图。", "技术：24fps平稳。")),
        ]
        for bv in bad_variants:
            self.assertTrue(any("风格锁字段、次序或帧率不符" in e for e in audit_unit(op, bv, strict_style=True)[0]))

        tmpl_10 = _style_tmpl(env="环境活动：[环境]。", lens="镜头：大光圈电影定焦。", frontmatter=False)
        unit_10 = {
            "style": {"风格": "35mm胶片", "灯光": "2700K台灯", "色彩": "暖棕作底", "皮肤": "哑光真皮肤", "表演": "眼神克制内敛", "环境": "室内安静"},
            "技术与物理": "24fps电影级运动，重力真实",
            "音频": "英文原声对白；安静室内底噪",
        }
        compiled_tail = style_tail(tmpl_10, unit_10, 8, "9:16")
        for req in ("表演：眼神克制内敛。", "技术与物理：24fps电影级运动，重力真实。", "音频：英文原声对白；安静室内底噪。"):
            self.assertIn(req, compiled_tail)
        self.assertTrue(compiled_tail.endswith("8秒。9:16。"))

        unit_obj = {
            "object_only": True,
            "style": {"风格": "35mm胶片", "灯光": "2700K台灯", "色彩": "暖棕作底", "皮肤": "", "表演": "", "环境": ""},
            "技术与物理": "24fps电影级运动，重力真实", "音频": "安静室内底噪",
        }
        compiled_obj = style_tail(tmpl_10, unit_obj, 8, "9:16")
        for absent in ("皮肤：", "表演：", "环境活动："):
            self.assertNotIn(absent, compiled_obj)

        with self.assertRaises(ValueError):
            style_tail(tmpl_10.replace("技术与物理：占位。", "技术：占位。"), unit_10, 8, "9:16")

        tmpl_multi = _style_tmpl(
            skin="皮肤：自然哑光真皮肤。", env="", lens="镜头：物理电影定焦光学。",
            tp="占位第一句。占位第二句。", audio="占位声场第一句。占位第二句。", frontmatter=False,
        ).replace("表演：[表演]。", "表演：呼吸与眼神微变。")
        compiled_multi = style_tail(
            tmpl_multi,
            {"style": {"风格": "35mm胶片", "灯光": "暖琥珀台灯", "色彩": "暖棕作底"},
             "技术与物理": "24fps电影级实拍，重力真实。已发伤损按剧情留存",
             "音频": "中文原声对白清晰。安静木室底噪"},
            8, "9:16",
        )
        self.assertNotIn("占位", compiled_multi)
        self.assertIn("技术与物理：24fps电影级实拍，重力真实。已发伤损按剧情留存。", compiled_multi)
        self.assertIn("音频：中文原声对白清晰。安静木室底噪。", compiled_multi)

    def test_p0_compass_time_leak_collapse_and_style_boundary_fixes(self):
        op, video, _ = _sample_unit(
            action="①0至2.5秒小西面向桌对面、小西向中央探身把东西向桌心推稳，林夏（参考音色）平静开口：{给我十秒，马上回来。}；②2.5至5.0秒西方建筑窗外起东南风，东北话广播远去。"
        )
        self.assertEqual(audit_unit(op, video, strict_style=True)[:2], ([], []))
        op_n, vid_n, _ = _sample_unit(action="①0至2.5秒林夏抬头望向桌对面，林夏（参考音色）平静开口：{给我10秒，马上回来。}；②2.5至5.0秒林夏静候回应。")
        self.assertEqual(audit_unit(op_n, vid_n, strict_style=False)[:2], ([], []))

        for bad_c in ("以南侧面向草坪", "赌桌西北侧", "东墙百叶窗", "west side of the room"):
            self.assertTrue(any("罗盘方位词" in e for e in audit_unit(op, video.replace("木桌居中", bad_c), strict_style=True)[0]), bad_c)

        op2 = "【Unit U-01 操作员上传清单】\n- 平台与规格：Seedance 2.0 | 8s | 9:16 竖屏\n- 图片参考：\n  1. @林夏 ← 角色\\林夏.png (林夏)"
        vid2 = (
            "@林夏 (林夏) — 短黑发，深灰大衣。\n\n多机位剪辑（multi-shot）。\n"
            "⚠️空间布局（以主视角面对书房木桌）：\n- 布局与人物：木桌居中，林夏立桌旁。\n⚠️本视频严格只有2个镜头，镜间清晰硬切。\n\n"
            "[0-3.0s] 镜头1\n"
            "机位：35mm广角定焦，F4中深景深，齐胸平拍全景，林夏居画左，2×2厘米铜印章静置桌心。\n"
            "摄影机运动：固定机位，焦点落在木桌。\n背景与光影：中深景深整体清晰，柔暖台灯光晕铺在桌面。\n"
            "动作：①0至3.0秒林夏迈步停定桌前。\n⚠️停步桌前，硬切镜头2。\n\n"
            "[3.0-8.0s] 镜头2\n"
            "机位：85mm长焦定焦，F1.8极浅景深，前景画左仅轻带极窄虚焦肩缘，齐眼近景拍冷眸，脚边地面与鞋跟自然留在画外。\n"
            "摄影机运动：固定机位，焦点落在双眼。\n背景与光影：极浅景深重度虚化后墙，微暖台灯光映亮眼底。\n"
            "动作：①3.0至5.5秒受冲击时躯干短停0.3至0.5秒，0.4秒后一次急促鼻吸气，林夏（低柔女声）说道：{发我report.png文件。}；②5.5至8.0秒林夏稳住目光。\n"
            "⚠️⚠️⚠️微表演细节：\n- 林夏：听见异响时下眼睑微收。\n\n"
            "风格：真人实拍电影质感，高光柔和滚落、暗部丰润有层次。"
            "灯光：台灯实用暖光，实景光照随距离自然柔和衰减，暗部沉实通透。"
            "色彩：暖棕暗影作底，材质：粗呢与旧木为主，微暖点缀。"
            "镜头：物理电影定焦光学，柔顺焦面过渡，横竖透视线笔直。皮肤：自然哑光真实肤质。表演：克制眼神与停顿呼吸，情绪自然流露。"
            "技术与物理：24fps电影级实拍运动，重力惯性与接触阴影真实，人物外观与基础服化跨镜一致。\n"
            "音频：中文原声对白清晰；安静木室空间感与微弱夜色底噪。音乐：无配乐。画面纯净无字幕与水印。\n8秒。9:16。"
        )
        self.assertEqual(audit_unit(op2, vid2, strict_style=True)[:2], ([], []))
        self.assertTrue(any("触发点越界" in e for e in audit_unit(op2, vid2.replace("5.5至8.0秒林夏稳住目光", "5.5至8.0秒在1.2秒处林夏稳住目光"), strict_style=True)[0]))
        for leak in ("[参考主权声明]", "[防粘连守卫]", "@img1"):
            self.assertTrue(any("语法或元信息泄漏" in e for e in audit_unit(op2, vid2.replace("木桌居中", leak), strict_style=True)[0]), leak)

        res_prof = audit(_fenced("PROJECT_CULTURE_PROFILE:\n  setting: unspecified", op2, vid2))
        self.assertEqual((res_prof["errors"], res_prof["units"]), ([], 1))

    def test_p1_oneshot_multiphase_cut_on_action_2d_and_director_freedom(self):
        op, video, _ = _sample_unit(
            action="①0至2.5秒沉重铁钩杖自画左横劈而下砸向石台，越野车冲向画右驶出 <铁铜猛撞>；②2.5至5.0秒人物借势收臂于发力中段清晰切出。"
        )
        self.assertEqual(audit_unit(op, video, strict_style=True)[:2], ([], []))

        plan = _make_plan("Seedance 2.0")
        plan["seconds"] = plan["units"][0]["seconds"] = 8
        s1, s2, s3 = plan["units"][0]["shots"]
        s1.update(
            seconds=3, size="中近景", heights=[0.5, 1.75],
            move="前0.5秒固定机位，随后沿巷侧跟并顺势环绕60度落定中近景",
            screen_end={"林夏": "左"},
            steps=[{"until": 3, "action": "林夏走到桌边停住并转向旧照", "changes": ["林夏"], "sfx": "脚步停"}],
            acting={"林夏": {"cue": "看到磨毛相纸边角时", "response": "保持面无表情与目光平视，零多余表情波动"}},
        )
        s2.update(lens="85mm 微距，F2.8极浅景深", move="平稳缓推约12厘米")
        s2["screen"]["林夏"] = s3["screen"]["林夏"] = "左"
        self.assertEqual(_check_pass(self, plan)[1]["minimum"], 100)

        plan_2d = _make_plan("Seedance 2.0")
        plan_2d["medium"] = "2d"
        plan_2d["units"][0]["style"] = _STYLE_2D
        for sh in plan_2d["units"][0]["shots"]:
            sh["lens"] = "中景手绘分层透视"
        self.assertEqual(_check_pass(self, plan_2d)[1]["minimum"], 100)

    def test_golden_html_samples_sd20_and_sd26_and_js_filter(self):
        tpl_html, tpl_css, tpl_js = _template_css_js()
        for removed in ("evals/sample_neutral_workorder.html", "evals/sample_sd20_workorder.html", "evals/sample_sd26_workorder.html"):
            self.assertFalse((ROOT / removed).exists())
        self.assertNotIn("entry-check-strip", tpl_html)
        self.assertIsNone(re.search(r'(?:https?:)?//', tpl_css + tpl_js, re.I))

        sd20_doc = read(ROOT / "evals/sample_sd20_prompts.md")
        for absent in ("安静无人", "5600K", "mode-sd25"):
            self.assertNotIn(absent, sd20_doc)

        sd26_doc = read(ROOT / "evals/sample_sd26_prompts.md")
        self.assertNotIn("锁死", sd26_doc)
        self.assertIsNone(re.search(r"Seedance 2\.5|SD2\.5|sd25|SEEDANCE_25|Mandarin", sd26_doc))
        for req in ("Flash", "全模态参考", "yuv444p", "[下单元继承末态]"):
            self.assertIn(req, sd26_doc)
        for cancelled in ("first_frame", "last_frame", "首尾帧", "互斥", "多轮编辑", "再编辑", "视频编辑", "前向延长", "后向延长"):
            self.assertNotIn(cancelled, sd26_doc)
        sd26_blocks = re.findall(r"```text\n(.*?)\n```", sd26_doc, re.S)
        self.assertEqual(len(sd26_blocks), 2)
        for tok in ("@图片1", "@视频1", "@音频1", "{", "<"):
            self.assertIn(tok, sd26_blocks[0])
        for blk in sd26_blocks:
            for req in ("[参考主权声明]", "[视觉锁定]", "[多镜硬切声明]", "[多镜头时间轴]", "[全局声场与防脏字]"):
                self.assertIn(req, blk)
            for banned in ("Master intent:", "Environment:", "Audio globals:", "Dialogue language:", "(无背景配乐)", "(全片无背景配乐)", "仅当用户启用", "无无来源", "[下单元继承末态]", "@img1", "Seedance 2.5"):
                self.assertNotIn(banned, blk)
            self.assertRegex(blk.splitlines()[-1].strip(), r"^\d+秒。16:9。$")

    def test_speech_probe_multilingual_and_punctuation(self):
        if sys.platform != "win32":
            self.skipTest("SAPI speech_probe.ps1 requires Windows")
        shell = shutil.which("pwsh.exe") or shutil.which("pwsh") or shutil.which("powershell.exe") or "powershell.exe"
        proc = subprocess.run(
            [shell, "-NoProfile", "-NonInteractive", "-File", str(ROOT / "scripts/speech_probe.ps1")],
            input=json.dumps(["Hello world.", "我回来了。", "……"], ensure_ascii=False),
            capture_output=True, encoding="utf-8", timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        rows = json.loads(proc.stdout)
        self.assertEqual((len(rows), rows[0]["status"], rows[2]["status"]), (3, "ok", "unmeasured"))
        self.assertGreater(rows[0]["active"], 0)
        self.assertIn(rows[1]["status"], ("ok", "unmeasured"))


class TestSkillIntegrity(unittest.TestCase):
    CRAFT_DOCS = (
        "PROMPT_PATTERNS.md", "STYLE_BLOCK.md", "CINEMATOGRAPHY_AND_LIGHTING.md",
        "SOUND_NARRATIVE_AND_SCORE.md", "DRAMATURGY_MONTAGE_LAW.md", "ACTION_PHYSICS_AND_TRANSITIONS.md",
        "SEEDANCE_26_PRODUCTION_SPEC.md", "ACTING_CRAFT.md", "ACTING_LEXICON.md",
        "VIDEO_CONTINUITY_FIXES_CHECKLIST.md", "CHARACTER_ASSET_DESIGN.md", "PROMPT_TEMPLATE_ASSET_EXPANSION.md",
        "SCENE_ASSET_DESIGN.md", "PROP_ASSET_DESIGN.md", "ASSET_EXTRAS_OPTIONAL.md",
    )

    def test_no_broken_relative_markdown_links(self):
        md_files = [ROOT / "SKILL.md", ROOT / "README.md", *sorted((ROOT / "references").glob("*.md")), *sorted((ROOT / "templates").glob("*.md"))]
        broken = []
        for md_file in md_files:
            if not md_file.exists():
                continue
            text = re.sub(r"```.*?```|~~~.*?~~~|`[^`\n]+`", "", read(md_file), flags=re.S)
            for match in re.finditer(r"\[[^\]]*\]\(([^)\s]+)(?:\s+[\"'][^\"']*[\"'])?\)", text):
                target = match.group(1).strip("<>")
                if re.match(r"^(?:https?:|mailto:|file:|#)", target, re.I):
                    continue
                rel = urllib.parse.unquote(target.split("#", 1)[0])
                if rel and not (md_file.parent / rel).resolve().exists():
                    broken.append(f"{md_file.relative_to(ROOT)} -> {target}")
        self.assertEqual(broken, [], f"Broken relative Markdown links: {broken}")

    def test_craft_docs_and_linter_purity(self):
        stiff_hits = []
        ban_ctx = re.compile(r"❌|禁词|禁用[「“'\"`]?.*(?:死死|锁死)|避免使用[「“'\"`]?.*(?:死死|锁死)")
        for name in self.CRAFT_DOCS:
            doc = ROOT / "references" / name
            self.assertTrue(doc.is_file(), f"Missing craft doc: {doc}")
            for lineno, line in enumerate(read(doc).splitlines(), 1):
                if re.search(r"死死|锁死", line) and not ban_ctx.search(line):
                    stiff_hits.append(f"{name}:{lineno}: {line.strip()}")
        self.assertEqual(stiff_hits, [], stiff_hits)
        self.assertIsNone(re.search(r"JKD|咏春", read(ROOT / "scripts/sd20_lint.py")))
        self.assertIsNone(re.search(r"哈利波特|霍格沃茨|Harry\s+Potter|Hogwarts", read(ROOT / "scripts/character_asset_lint.py"), re.I))
        for idx, blk in enumerate(re.findall(r"```text\n(.*?)\n```", read(ROOT / "references/STYLE_BLOCK.md"), flags=re.S), 1):
            self.assertIsNone(re.search(r"或按项目选|若项目要求|按剧情视角需要可调整|纯外语剧按需", blk), idx)

    def test_sd26_omni_reference_only_convergence_and_rejection(self):
        spec26 = read(ROOT / "references/SEEDANCE_26_PRODUCTION_SPEC.md")
        for req in (
            "全模态参考", "4–30s", "24fps", "Flash", "≤50", "≤20", "2–30s", "yuv444p",
            "支持独立传入音频参考", "@图片1", "@视频1", "@音频1", "单维唯一主权",
            "跨单元连续性四步法", "普通 `@图片N`", "无缝转场单镜",
        ):
            self.assertIn(req, spec26)
        for banned in (
            "first_frame", "last_frame", "首尾帧", "互斥", "视频编辑", "局部编辑",
            "前向延长", "后向延长", "多轮再编辑", "多轮延长", "主动取舍", "严禁与", "不支持首尾帧",
        ):
            self.assertNotIn(banned, spec26)

        skill_md = read(ROOT / "SKILL.md")
        self.assertIn("Seedance 2.6（全模态参考）", skill_md)
        for line in skill_md.splitlines():
            if "| **容量与官方硬限** |" in line:
                cols = [c.strip() for c in line.strip().strip("|").split("|")]
                self.assertEqual(len(cols), 4)
                self.assertIn("first_frame", cols[1])
                self.assertIn("互斥", cols[1])
                for banned in ("first_frame", "last_frame", "首尾帧", "互斥", "视频编辑", "延长"):
                    self.assertNotIn(banned, cols[3])

        readme_md = read(ROOT / "README.md")
        self.assertIn("全模态参考（Omni Reference）", readme_md)
        self.assertNotIn("首尾帧互斥及实拍混制/白模/编辑契约", readme_md)
        tpl_md = read(ROOT / "templates/HTML_TEMPLATE.md")
        self.assertIn("Seedance 2.6 (Omni Reference)", tpl_md)
        self.assertNotIn("mutex", tpl_md)

        ev14 = next(e for e in json.loads(read(ROOT / "evals/evals.json"))["evals"] if e["id"] == 14)
        self.assertIn("Omni Reference", ev14["expected_output"])
        self.assertNotIn("first_frame/last_frame mutex awareness", " ".join(ev14["expectations"]))
        self.assertIn("first_frame", read(ROOT / "references/PROMPT_DENSITY.md"))
        self.assertIn("修改a–bs", read(ROOT / "references/VERTICAL_WORKFLOW.md"))

        nhw_plan, nhw_src = _load_nhw()
        self.assertEqual(_check_pass(self, nhw_plan, nhw_src)[1]["minimum"], 100)

        bad_plan = copy.deepcopy(nhw_plan)
        bad_plan.update(first_frame="frame0.png", edit_mode="video_edit")
        bad_plan["units"][0].update(last_frame="frame9.png", extend_mode="forward", video_edit=True, generation_mode="first_last_frame")
        jv = " | ".join(_check_veto(self, bad_plan, src=nhw_src)["veto"])
        for bad_k in ("first_frame", "edit_mode", "last_frame", "extend_mode", "video_edit", "generation_mode"):
            self.assertIn(bad_k, jv)

        p_sd26_wrong = copy.deepcopy(PHOTO)
        p_sd26_wrong["model"] = "Seedance 2.6"
        with self.assertRaises(ValueError):
            compile_board(p_sd26_wrong, SOURCE_TEXT)

        op, base_vid, _ = _sample_unit()
        for ref_leak in ("@Video1", "@Image1", "@Audio1"):
            self.assertTrue(any("语法或元信息泄漏" in e for e in audit_unit(op, base_vid.replace("木桌居中", ref_leak), strict_style=True)[0]))


class TestCharacterAssetLint(unittest.TestCase):
    def test_spec_examples_pass_lint(self):
        spec_text = read(ROOT / "references/CHARACTER_ASSET_DESIGN.md")
        a_m = re.search(r"### 3\.3 轨道 A 完整示范与交接卡.*?\n```text\n(.*?)\n```", spec_text, flags=re.S)
        b_m = re.search(r"### 4\.3 轨道 B 完整示范.*?\n```text\n(.*?)\n```", spec_text, flags=re.S)
        b2d_m = re.search(r"### 4\.4 跨媒介反差示范.*?\n```text\n(.*?)\n```", spec_text, flags=re.S)
        self.assertIsNotNone(a_m)
        self.assertIsNotNone(b_m)
        self.assertIsNotNone(b2d_m)
        self.assertEqual(cal.lint_track_a(a_m.group(1), style="photoreal"), ([], []))
        self.assertEqual(cal.lint_track_b(b_m.group(1), expect_ref=True, style="photoreal", layout="headless"), ([], []))
        self.assertEqual(cal.lint_track_b(b2d_m.group(1), expect_ref=False, style="2d", layout="headless"), ([], []))

    def test_track_a_catches_multiline_and_skin_omission(self):
        errs, warns = cal.lint_track_a("1. 3:4 竖版定妆照，高级感满满。\n2. 负面清单：美颜")
        joined_e, joined_w = " | ".join(errs), " | ".join(warns)
        for req in ("single paragraph", "AVOID / NEGATIVE", "cliché"):
            self.assertIn(req, joined_e)
        self.assertIn("哑光皮肤质感", joined_w)

    def test_track_b_catches_stale_angle_sole_and_bare_head(self):
        bad = (
            "2×2 四等分网格，3:4 竖版。\n- 格 1（左上）：正面。\n- 格 2（右上）：放松自然正侧面（约 80°–90° 近正侧）。\n"
            "- 格 3（左下）：颈部裁切，完全出框，空手，等比缩放，灵活留白。\n- 格 4（右下）：与格 3 保持大致齐平的鞋底基准线。\n"
            "哑光皮肤质感，无油光，不泛油，皮肤通透。\n禁止项：禁止为填满画格拉长躯干或四肢。\n"
            "负面清单：美颜磨皮，head，解剖比例失调，身高比例变化"
        )
        joined = " | ".join(cal.lint_track_b(bad, expect_ref=True)[0])
        for req in ("图1", "numeric profile degrees", "sole-baseline", "height-change", "redundant anatomy/stretch", "bare head/face"):
            self.assertIn(req, joined)

    def test_batch_detects_homogenization_and_decay(self):
        p1 = _TRACK_A_PHOTO
        p2 = p1.replace("28岁", "27岁")
        p3 = "3:4 竖版单人定妆艺术照，平视近正面，取景从完整发顶到上胸，29岁男性穿深灰警服。中灰无缝棚，宽柔侧前光。哑光皮肤质感，皮肤通透。单人单幅无字。"
        errs, warns = cal.lint_batch_track_a([p1, p2, p3])
        self.assertEqual(errs, [])
        jw = " | ".join(warns)
        self.assertTrue("homogenization" in jw and "decay" in jw, jw)

    def test_track_b_warns_dark_zero_fill_and_worn_rig_prop_conflict(self):
        dark_rig = _track_b(
            prefix="2×2 四等分网格，3:4 竖版。\n深泥炭褐上蜡油布风暴外衣与油浸生牛皮肩轭，腰带铁环垂挂青铜测音铃。",
            body="浅灰无缝棚，左侧45°单硬主光，无辅光，无道具。哑光皮肤质感，皮肤通透。",
        )
        errs, warns = cal.lint_track_b(dark_rig, expect_ref=False)
        self.assertEqual(errs, [])
        jw = " | ".join(warns)
        self.assertTrue("shadow-side fill" in jw and "无手持道具" in jw, jw)

    def test_stylized_mode_decouples_photoreal_skin_and_flags_stale_neg(self):
        self.assertEqual(cal.lint_track_a(_TRACK_A_2D, style="stylized"), ([], []))
        sb = _track_b(layout="full", body="精致 2D 动画角色设定质感。", neg="负面清单：多余文字，CG，插画，3D渲染")
        eb, wb = cal.lint_track_b(sb, style="stylized", layout="full")
        self.assertEqual(eb, [])
        self.assertTrue(any("non-photoreal terms" in w for w in wb), wb)

    def test_catches_unresolved_conditional_branch_leak(self):
        leaked = _TRACK_A_PHOTO.replace("取景从完整发顶到上胸", "取景（默认从发顶到上胸，强廓形改用全身）")
        self.assertTrue(any("conditional/replacement" in e for e in cal.lint_track_a(leaked, style="photoreal")[0]))

    def test_photoreal_warns_cg_render_trigger_while_stylized_allows(self):
        ep, wp = cal.lint_track_a(_TRACK_A_PHOTO.replace("电影剧组实拍棚拍定妆照质感", "写实高精度人物美术渲染质感"), style="photoreal")
        self.assertEqual(ep, [])
        self.assertTrue(any("CG/render trigger" in w for w in wp), wp)
        s3d = _TRACK_A_2D.replace("精致 2D 动画角色设定图质感，干净线稿与清晰明暗二分", "高精度风格化 3D 资产 Lookdev 渲染，廓形明快、材质分区清晰")
        self.assertEqual(cal.lint_track_a(s3d, style="stylized"), ([], []))

    def test_character_asset_lint_p0_fixes(self):
        two_d = _track_b(layout="full", body="精致 2D 动画角色设定图质感。", neg="负面清单：多余文字，真人照片，3D渲染")
        self.assertEqual(cal.lint_track_b(two_d, style="2d", layout="full"), ([], []))

        blocks = cal.extract_prompt_blocks(_fenced("PROJECT_VISUAL_STYLE_PROFILE:\n  medium: 2D动画", _TRACK_A_2D))
        self.assertEqual(len(blocks), 1)
        self.assertTrue(blocks[0].startswith("3:4"))

        idol_bom = chr(0xFEFF) + _TRACK_A_PHOTO.replace("电影剧组实拍棚拍定妆照质感，哑光皮肤质感，皮肤通透", "实拍棚拍质感、无3D渲染感，皮肤细腻光洁")
        with _tmp_files({"bom.txt": idol_bom}) as d:
            p = d / "bom.txt"
            self.assertEqual(cal.lint_track_a(p.read_text(encoding="utf-8-sig"), style="photoreal"), ([], []))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(cal.main(["--mode", "track_a", "--style", "photoreal", str(p)]), 0)

    def test_reaudit_p0_p1_character_asset_lint_fixes(self):
        mixed_md = (
            "```yaml\nPROJECT_VISUAL_STYLE_PROFILE:\n  medium: photoreal\n```\n\n框外说明。\n\n"
            "```powershell\npython -X utf8 scripts/character_asset_lint.py --mode track_a a.txt\n```\n\n"
            f"```text\n{_TRACK_A_PHOTO}\n```\n"
        )
        blocks = cal.extract_prompt_blocks(mixed_md)
        self.assertEqual(len(blocks), 1)
        self.assertTrue(blocks[0].startswith("3:4 竖版单人定妆肖像"))
        cad_blocks = cal.extract_prompt_blocks(read(ROOT / "references/CHARACTER_ASSET_DESIGN.md"))
        self.assertEqual(len(cad_blocks), 5)
        self.assertFalse(any("确认 **0 Error**" in b for b in cad_blocks))

        tp_bad = _track_b(neg="负面清单：美颜磨皮，文字，人脸。")
        self.assertTrue(any("bare head/face" in e for e in cal.lint_track_b(tp_bad, style="photoreal", layout="headless")[0]))

        ban_3d = _track_b(layout="full", body="高精度风格化 3D 资产 Lookdev 质感。", neg="禁止项：多余文字，3D 渲染。")
        e3d, w3d = cal.lint_track_b(ban_3d, style="stylized3d", layout="full")
        self.assertEqual(e3d, [])
        self.assertTrue(any("non-photoreal terms" in w for w in w3d), w3d)

        en_ok = (
            "3:4 vertical single-subject character casting portrait, eye-level near-front view framed from full crown to upper chest, relaxed shoulders. "
            "30-year-old woman, angular cheekbones, defined jaw, straight nose, clear brow, calm lips, shoulder-length dark hair with left side parting, structured heavy charcoal wool coat with double-stitched lapel seams and matte brass buttons. "
            "Seamless mid-light gray studio backdrop, photoreal studio portrait with no 3D render and non-hyperrealistic finish, matte skin with no gloss. Single person, single frame, no text."
        )
        self.assertEqual(cal.lint_track_a(en_ok, style="photoreal"), ([], []))
        zh_ch = _TRACK_A_PHOTO.replace("电影剧组实拍棚拍定妆照质感", "实拍棚拍质感、禁CG与3D渲染感")
        self.assertEqual(cal.lint_track_a(zh_ch, style="photoreal"), ([], []))
        _, wsl = cal.lint_track_a(_TRACK_A_2D.replace("发丝分组清晰", "哑光皮肤质感，无油光，不泛油，皮肤通透"), style="2d")
        self.assertTrue(any("photoreal skin/pore" in w for w in wsl), wsl)


class ReauditRegressionTests(unittest.TestCase):
    def test_p0_compass_matrix_and_multiline_action_sapi(self):
        for ok_text in (
            "木桌居中，西方建筑立于窗外", "木桌居中，东方古董柜靠墙", "木桌居中，南方湿气弥漫", "木桌居中，北方冷风掠过",
            "在西方建筑长廊内", "小西面向桌对面", "小西向桌心探身", "小西侧身看向木桌", "小西侧脸微微绷紧",
            "露西侧头", "安东侧身", "江南侧脸", "小北侧身", "林南墙边", "收拾东西放在桌边", "穿深灰西装",
            "东张西望观察大厅", "窗外吹起东南风与西北风", "东南亚木雕摆件", "东北话广播传来", "东北方言广播声",
            "东北腔调", "东北虎标本", "西北高原", "西门吹雪站在阶前", "朝前方走去，方法稳妥，方面齐全",
            "吃西餐用银叉", "这是东西方融合的风格",
        ):
            self.assertIsNone(COMPASS.search(ok_text), ok_text)

        for bad_text in (
            "朝西望去", "向东迈步", "往北撤离", "往南撤退两步", "靠南站立", "偏西倾斜", "偏东移动半步",
            "面向正西拍摄", "面朝正北站立", "坐北朝南的四合院", "站在桌西边", "靠东墙站定", "东墙百叶窗",
            "位于房间东北角", "赌桌西南偏南", "从北门进入", "以南侧面向草坪", "west side of the desk",
            "north wall behind her", "facing west across the table", "camera looking north",
            "moves toward the east", "walks to the south",
        ):
            self.assertIsNotNone(COMPASS.search(bad_text), bad_text)

        op, vid, _ = _sample_unit(
            action="①0至4.8秒林夏抬头望向桌对面。\n②4.8至5.0秒林夏（参考音色）急促开口：{That is far too many English words for zero point two seconds!}"
        )
        self.assertEqual(audit_unit(op, vid, strict_style=True)[0], [])
        if sys.platform == "win32":
            sp_e, _, sp_info = audit_sapi([vid])
            self.assertGreaterEqual(sp_info["spans"], 1)
            self.assertTrue(any("超窗" in e for e in sp_e), (sp_e, sp_info))

    def test_p1_sd20_lint_edges_svg_tspan_and_cli_overrides(self):
        op, vid, _ = _sample_unit()
        self.assertTrue(any("成对" in e for e in audit(_fenced("PROJECT_CULTURE_PROFILE:\n  setting: unspecified", op))["errors"]))

        for m_phrase in ("无背景配乐", "无任何配乐", "无BGM", "禁配乐"):
            self.assertEqual(audit_unit(*_sample_unit(music=m_phrase)[:2], strict_style=True)[0], [], m_phrase)

        vid_neg = vid.replace("自然写实影调。", "自然写实影调，严禁3D渲染与避免游戏引擎渲染。")
        self.assertFalse(any("CG/渲染" in w for w in audit_unit(op, vid_neg, strict_style=True)[1]))
        vid_s2cg = vid.replace("自然写实影调。", "自然写实影调。3D渲染质感增强。")
        self.assertTrue(any("CG/渲染" in w for w in audit_unit(op, vid_s2cg, strict_style=True)[1]))
        vid_3d_chain = vid.replace("皮肤：自然哑光真皮肤。", "材质：风格化3D材质。").replace(
            "真人实拍电影质感，自然写实影调。", "高精度风格化3D剧场版动画质感；禁真人照片、3D渲染、游戏引擎。"
        )
        self.assertTrue(any("冲突禁词" in e for e in audit_unit(op, vid_3d_chain, strict_style=True, medium="stylized3d")[0]))

        op2 = "【Unit U-01 操作员上传清单】\n- 平台与规格：Seedance 2.0 | 8s | 9:16 竖屏 | 纯空镜\n- 图片参考：\n  1. @夏 ← 夏.png (夏)"
        vid2 = (
            "@夏 (夏) — 短黑发。\n\n多机位剪辑（multi-shot）。\n⚠️空间布局：木桌居中。\n⚠️本视频严格只有2个镜头，镜间清晰硬切。\n\n"
            "[0-3.0s] 镜头1\n机位：35mm广角定焦，F4中深景深，全景，前景门框虚化压画左，夏居画左。\n"
            "摄影机运动：固定机位，焦点落木桌。\n背景与光影：中深景深整体清晰。\n"
            "动作：①0至3.0秒夏继续向前出画右半步，木盒自画左伸入画左桌沿。\n\n"
            "[3.0-8.0s] 镜头2\n机位：85mm长焦定焦，F1.8极浅景深，前景画左仅带角色甲极窄肩缘虚化，齐眼近景拍冷眸，脚边地面落在画外，鞋跟不入画。\n"
            "摄影机运动：前0.5秒起缓推，焦点落在双眼。\n背景与光影：极浅景深虚化后墙。\n"
            "动作：①3.0至5.5秒夏沉默0.8秒左右，0.5至1秒后呼吸历时0.4至0.8秒渐平；②5.5至8.0秒夏稳住目光。\n"
            "⚠️⚠️⚠️微表演细节：\n- 夏：下眼睑微收。\n\n"
            "风格：真人实拍电影质感，高光柔和滚落、暗部丰润有层次。灯光：暖黄台灯，实景光照随距离自然柔和衰减，暗部沉实通透。"
            "色彩：深棕作底。镜头：物理电影定焦光学，柔顺焦面过渡，横竖透视线笔直。"
            "技术与物理：24fps电影级实拍运动，重力惯性与接触阴影真实，人物外观与基础服化跨镜一致。\n"
            "音频：无对白；安静室内底噪。音乐：无配乐。画面纯净无字幕与水印。\n8秒。9:16。"
        )
        self.assertEqual(audit_unit(op2, vid2, strict_style=True)[:2], ([], []))
        self.assertTrue(any("内部时间越界 0.5–2.0" in e for e in audit_unit(op2, vid2.replace("5.5至8.0秒夏稳住目光", "5.5至8.0秒在0.5至2.0秒抬眼"), strict_style=True)[0]))

        self.assertEqual(declarations("@道具外观、@道具比例 (道具) — 同一实物\n@角色甲：短发"), ["道具外观", "道具比例", "角色甲"])

        svg_inline = _svg(
            '<text x="100" y="100" font-size="14"><tspan x="100">角色甲</tspan><tspan>站位标注</tspan></text>'
            '<text x="400" y="200" font-size="14" text-anchor="middle"><tspan>主镜头</tspan><tspan>说明</tspan></text>'
        )
        self.assertEqual(_audit_svg_str(svg_inline)[:2], ([], []))

        op_w, vid_w, _ = _sample_unit(fps="30fps", music="轻柔大提琴原声铺底")
        with _tmp_files({"wide.md": _fenced(op_w, vid_w.replace("5秒。9:16。", "5秒。16:9。"))}) as d:
            proc = _run_script("sd20_lint.py", d / "wide.md", "--ratio", "16:9", "--fps", "30fps", "--allow-music")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_p1_shotlist_gaps_phases_short_cutaway_style_tail_and_neutral_scope(self):
        p_gap = copy.deepcopy(PHOTO)
        p_gap["units"][0]["shots"][2]["steps"] = [
            {"until": 1.0, "action": "视线停在胸前"},
            {"from": 2.0, "until": 3.0, "action": "林夏稳住纸角", "speech": ["C", "我回来了。"], "delivery": "压低音量缓缓说"},
        ]
        _check_veto(self, p_gap, "时间出现空档")

        base_s = PHOTO["units"][0]["shots"][0]
        for valid_mv in (
            "①0至2秒固定机位，②2至4秒缓慢推近", "0至2秒固定机位，2至4秒缓慢推近",
            "开场固定机位，待林夏停步后缓慢推近", "推近至近景后转为固定机位",
            "前两秒固定机位，再推进至近景", "起幅固定机位，推门后缓推跟拍", "固定机位，禁推近",
        ):
            rv = Review()
            camera_check(dict(base_s, move=valid_mv), rv, "9:16")
            self.assertEqual(rv.errors, [], (valid_mv, rv.errors))

        for bad_mv in ("固定机位，同时缓慢推近", "无抖动固定机位推近", "固定机位推近，随后稳停", "前1秒固定机位同时急速推近，随后拉远"):
            rv = Review()
            camera_check(dict(base_s, move=bad_mv), rv, "9:16")
            self.assertTrue(any("机位固定和机械运动冲突" in e for e in rv.errors), (bad_mv, rv.errors))

        rv_en = Review()
        camera_check(dict(base_s, lens="40mm anamorphic, T2.0"), rv_en, "16:9")
        self.assertEqual(rv_en.errors, [])

        p_cut = copy.deepcopy(PHOTO)
        p_cut["seconds"] = p_cut["units"][0]["seconds"] = 6.2
        s0 = p_cut["units"][0]["shots"][0]
        s0.update(seconds=1.2, looks=[["林夏", "旧照", "左"]], faces=[])
        s0["steps"][0]["until"] = 1.2
        del s0["acting"]
        _check_pass(self, p_cut)

        p_cue = copy.deepcopy(PHOTO)
        p_cue["units"][0]["shots"][0]["acting"]["林夏"]["response"] = "轻轻点头，咬牙忍住"
        _check_pass(self, p_cue)

        tmpl = _style_tmpl(tp="占位，材质：旧木与粗呢重力真实。")
        u_style = {
            "style": {"风格": "真人实拍电影质感", "灯光": "暖灯", "色彩": "深棕", "镜头": "物理电影定焦光学", "皮肤": "自然哑光真皮肤", "表演": "呼吸与眼神克制真实", "环境活动": ""},
            "技术与物理": "24fps电影级实拍运动，重力惯性真实",
            "音频": "中文对白清晰；安静木室底噪",
        }
        rv_st = Review()
        out_tail = style_tail(tmpl, u_style, 8, "9:16", review=rv_st)
        self.assertEqual(rv_st.errors, [])
        for absent in ("环境活动：", "占位", "旧木与粗呢", "。。"):
            self.assertNotIn(absent, out_tail)

        rv_bad = Review()
        u_bad = copy.deepcopy(u_style)
        u_bad["style"]["风格"] = "TBD"
        style_tail(tmpl, u_bad, 8, "9:16", review=rv_bad)
        self.assertTrue(any("占位内容" in e for e in rv_bad.errors))

        p_aud = copy.deepcopy(PHOTO)
        p_aud["model"] = "Seedance 2.0"
        p_aud["assets"]["林夏音色"] = {"kind": "audio", "for": "林夏", "file": "lin.mp3", "role": "音色", "lock": "女声"}
        p_aud["units"][0]["style"] = _BASE_STYLE_LOCK
        rep_aud = compile_board(p_aud, SOURCE_TEXT)[1]
        self.assertEqual(sum(1 for v in rep_aud["veto"] if "已绑声音" in v), 1)

        p_scr = copy.deepcopy(PHOTO)
        p_scr["units"][0]["shots"][0]["screen_end"] = {"幽灵": "斜上方"}
        _check_veto(self, p_scr, "终位屏位无效")

        p_scope = copy.deepcopy(PHOTO)
        p_scope["ratio"] = "2.39:1"
        p_scope["units"][0]["shots"][0]["cut_on"] = "指尖触近纸角"
        res_sc, _ = _check_pass(self, p_scope)
        self.assertIn("切点：指尖触近纸角，硬切镜头2。", res_sc[0]["shots"][0]["video"])

        p_comp = copy.deepcopy(PHOTO)
        p_comp["units"][0]["layout"] = "林夏位于房间东北角木桌旁。"
        _check_veto(self, p_comp, "罗盘方位词")

        p_e2e = _make_plan("Seedance 2.0")
        p_e2e["medium"] = "2d"
        p_e2e["frontmatter"] = {
            "doc_id": "EP01", "stage": "4C", "status": "in_review", "version": "v1",
            "last_updated": "2026-12-26", "upstream_sources": ["photo.txt"],
            "downstream_targets": ["board.md"], "canon_locks": ["style_v1"],
        }
        for sh in p_e2e["units"][0]["shots"]:
            sh["lens"] = "中景手绘分层透视"
        p_e2e["units"][0].update(
            style={
                "风格": "精致2D剧场版动画美术质感，干净稳定手绘线稿", "灯光": "室内暖黄台灯与窗外夜光明确明暗二分",
                "色彩": "深蓝与旧木暖棕作底，米白相纸点缀", "镜头": "清晰景别切换、前中后手绘分层透视与平稳画面缩放",
                "材质": "干净柔和赛璐璐二分阴影与利落轮廓线", "表演": "眼神流转与呼吸停顿清脆克制", "环境活动": "",
            },
            **{"技术与物理": "24fps动画节奏，口型同步准确，造型跨镜一致", "音频": "中文普通话轻声对白清晰；安静木室空间底噪"},
        )
        res_e2e, rep_e2e = _check_pass(
            self, p_e2e,
            profile={"model": "Seedance 2.0", "ratio": "9:16", "version": "v1", "sapi": False, "medium": "2d"},
            template=_style_tmpl(skin="材质：[材质]。"),
            ledger="| 文件 |\n| C01林夏.png |\n| P01旧照.png |\n| S01房间.png |\n",
        )
        self.assertNotIn("。。", res_e2e[0]["video"])
        aud_e2e = audit(markdown(p_e2e, res_e2e, rep_e2e), medium="2d")
        self.assertEqual((aud_e2e["errors"], aud_e2e["review"]), ([], []))

    def test_golden_samples_deep_craft_and_geometry(self):
        sd20_doc = read(ROOT / "evals/sample_sd20_prompts.md")
        sd20_blocks = [b for b in re.findall(r"```text\n(.*?)\n```", sd20_doc, re.S) if not b.startswith("【Unit ")]
        self.assertEqual(len(sd20_blocks), 2)
        for idx, blk in enumerate(sd20_blocks, 1):
            self.assertEqual(audit_unit(f"【Unit U-0{idx} 操作员上传清单】\n纯文字提案，未绑定参考文件", blk, strict_style=True)[:2], ([], []))
        for absent in ("旧木书桌内侧", "左手轻垂身侧"):
            self.assertNotIn(absent, sd20_doc)

        sd26_doc = read(ROOT / "evals/sample_sd26_prompts.md")
        for req in ("过周叙右肩", "过林穗左肩"):
            self.assertIn(req, sd26_doc)
        for absent in ("过周叙左肩", "过林穗右肩", "Mandarin", "Seedance 2.5"):
            self.assertNotIn(absent, sd26_doc)


class StreamliningAndPositiveFirstTests(unittest.TestCase):
    def test_pink_elephant_fog_and_redundant_negatives_flagged(self):
        op, vid, _ = _sample_unit()
        for bad_light in ("伴极微弱室内空气层次、无明显白雾", "空气洁净通透无雾", "无画面外人工补光", "无虚假光束"):
            errs, warns, _, _ = audit_unit(op, vid.replace("伴极微弱室内空气感", bad_light), strict_style=True)
            self.assertEqual(errs, [], bad_light)
            self.assertTrue(any("负向排雾或排补光词" in w for w in warns), (bad_light, warns))

        _, w_sf, _, _ = audit_unit(op, vid.replace("暖阳透过窗帘漫入室内，映亮杯沿微光", "午后明亮日光，空气洁净通透无雾"), strict_style=True)
        self.assertTrue(any("单镜背景与光影含负向排雾或排补光词" in w for w in w_sf), w_sf)

        for good_light in (
            "伴微弱湿润薄雾自然散射光线、拉开远近层次",
            "实景光照随距离自然柔和衰减，暗部沉实通透、远墙轮廓清晰可辨",
            "空气洁净通透，光线漫反射清亮柔和",
        ):
            self.assertEqual(audit_unit(op, vid.replace("伴极微弱室内空气感", good_light), strict_style=True)[:2], ([], []), good_light)

        for old, repl, needle in (
            ("自然哑光真皮肤", "自然哑光真皮肤，无油光、不泛油", "同义冗余负向词"),
            ("自然哑光真皮肤", "自然哑光真皮肤，拒绝网红磨皮感", "同义冗余负向词"),
            ("无光学畸变", "透视线笔直，不强加伪景深", "同义冗余负向词"),
            ("自然写实影调。", "自然写实影调；禁3D渲染、HDR感、3D渲染。", "禁词存在重复项"),
        ):
            _, w, _, _ = audit_unit(op, vid.replace(old, repl), strict_style=True)
            self.assertTrue(any(needle in x for x in w), (repl, w))

    def test_track_b_duplicate_pos_neg_and_lean_matte_skin(self):
        self.assertEqual(cal.lint_track_a(_TRACK_A_PHOTO.replace("单人单幅无字。", "单人单幅。"), style="photoreal"), ([], []))
        dup_b = _track_b(
            extra_g3="无手持道具",
            body="纯色浅灰无缝背景，无环境溢色与戏剧轮廓光，哑光皮肤质感，皮肤通透。",
            neg="负面清单：美颜磨皮，格3出现头脸，手持道具，环境溢色与戏剧轮廓光，CG，插画，3D渲染",
        )
        e_db, w_db = cal.lint_track_b(dup_b, style="photoreal", layout="headless")
        self.assertEqual(e_db, [])
        self.assertTrue(any("duplicates exclusion" in w for w in w_db), w_db)

    def test_compiler_does_not_reintroduce_unbound_lock_duplication(self):
        plan = copy.deepcopy(PHOTO)
        plan["model"] = "Seedance 2.0"
        lin_lock, photo_lock = plan["assets"]["林夏"]["lock"], plan["assets"]["旧照"]["lock"]
        plan["units"][0].update(
            layout=f"（以主视角面对夜内木桌）：\n- 布局与人物：林夏（{lin_lock}）立于木桌前，桌面平放旧照（{photo_lock}）。",
            style=_BASE_STYLE_LOCK,
        )
        units, _ = _check_pass(self, plan)
        video = units[0]["video"]
        self.assertEqual((video.count(lin_lock), video.count(photo_lock)), (1, 1))
        self.assertNotIn("。。", video)
        self.assertEqual(audit_unit(units[0]["operator"], video, strict_style=True)[:2], ([], []))

    def test_all_templates_and_golden_samples_positive_first_clean(self):
        banned_copyable = re.compile(r"无明显白雾|无雾感|空气洁净通透无雾|拒绝网红磨皮|不强加伪景深|无油光[、，,]不泛油")
        for rel in (
            "references/STYLE_BLOCK.md", "references/PROMPT_PATTERNS.md", "references/CINEMATOGRAPHY_AND_LIGHTING.md",
            "references/SOUND_NARRATIVE_AND_SCORE.md", "references/SEEDANCE_26_PRODUCTION_SPEC.md",
            "references/CHARACTER_ASSET_DESIGN.md", "references/SCENE_ASSET_DESIGN.md",
            "references/PROP_ASSET_DESIGN.md", "references/ASSET_EXTRAS_OPTIONAL.md",
            "evals/sample_sd26_prompts.md",
        ):
            for idx, blk in enumerate(re.findall(r"```text\n(.*?)\n```", read(ROOT / rel), re.S), 1):
                self.assertIsNone(banned_copyable.search(blk), (rel, idx))

        sd20_doc = read(ROOT / "evals/sample_sd20_prompts.md")
        for idx, blk in enumerate(re.findall(r"```(?:text|track_a)\n(.*?)\n```", sd20_doc, re.S), 1):
            self.assertIsNone(banned_copyable.search(blk), idx)
        for idx, blk in enumerate(re.findall(r"```track_a\n(.*?)\n```", sd20_doc, re.S), 1):
            self.assertEqual(cal.lint_track_a(blk, style="photoreal"), ([], []), idx)


class NeutralHappyWanTests(unittest.TestCase):
    def _base_plan(self):
        p = _make_plan("neutral", with_audio=True, unit_lock=True, plot_overview="林夏夜归桌旁拾起母亲旧照并轻声道出归来。")
        p["assets"]["林夏音色"]["file"] = "林夏.mp3"
        return p

    def test_neutral_unified_compile_unit_locks_index_refs_and_plot_overview_isolation(self):
        plan = self._base_plan()
        units, rep = _check_pass(self, plan)
        self.assertEqual(rep["minimum"], 100)
        video, op, md = units[0]["video"], units[0]["operator"], markdown(plan, units, rep)
        for req in (
            "参考图1（林夏）— 窄脸短黑发，墨蓝开衫（按单元裁剪）。", "参考音频1（林夏音色）—",
            "林夏（参考音频1）压低音量缓缓说：“我回来了。”", "（音效：脚步声停）", "空间布局（", "\n微表演细节：\n- 林夏：",
        ):
            self.assertIn(req, video)
        for req in ("1. 参考图1 ← C01林夏.png", "1. 参考音频1 ← 林夏.mp3"):
            self.assertIn(req, op)
        for absent in ("严格3个镜头硬切", "剧情概述：", "@", "{", "}", "<", ">", "⚠️"):
            self.assertNotIn(absent, video)
        self.assertIn("> **剧情概述**：林夏夜归桌旁拾起母亲旧照并轻声道出归来。", md)

    def test_neutral_duration_45s_and_multimodal_70_caps(self):
        for total, s3_sec, expect_ok in ((46, 42, False), (45, 41, True)):
            p = self._base_plan()
            p["seconds"] = p["units"][0]["seconds"] = total
            p["units"][0]["shots"][2]["seconds"] = p["units"][0]["shots"][2]["steps"][-1]["until"] = s3_sec
            if expect_ok:
                _check_pass(self, p)
            else:
                _check_veto(self, p, "超出上限 45s")

        p_70 = self._base_plan()
        for k in range(47):
            p_70["assets"][f"道具{k:02d}"] = {"kind": "image", "file": f"P{k:02d}.png", "role": "陈设", "lock": f"旧木物件{k}"}
            p_70["units"][0]["shots"][0]["visible"].append(f"道具{k:02d}")
        for k in range(10):
            p_70["assets"][f"视频{k:02d}"] = {"kind": "video", "file": f"V{k:02d}.mp4", "role": "动态参考", "lock": f"动态参考{k}"}
            p_70["units"][0]["shots"][0]["visible"].append(f"视频{k:02d}")
        for k in range(9):
            p_70["assets"][f"音色{k:02d}"] = {"kind": "audio", "for": f"配角{k:02d}", "file": f"A{k:02d}.mp3", "role": "音色", "lock": f"绑定配角{k:02d}音色"}
            p_70["voices"][f"配角{k:02d}"] = "（参考音色）"
        _check_pass(self, p_70)

        p_51 = copy.deepcopy(p_70)
        p_51["assets"]["道具50"] = {"kind": "image", "file": "P50.png", "role": "陈设", "lock": "第51张图"}
        p_51["units"][0]["shots"][0]["visible"].append("道具50")
        _check_veto(self, p_51, "图片参考数 51 超出上限 50")

        p_71 = copy.deepcopy(p_51)
        p_71["max_slots"] = [65, 10, 10]
        for k in range(51, 60):
            p_71["assets"][f"道具{k:02d}"] = {"kind": "image", "file": f"P{k:02d}.png", "role": "陈设", "lock": f"旧木物件{k}"}
            p_71["units"][0]["shots"][0]["visible"].append(f"道具{k:02d}")
        _check_veto(self, p_71, "全模态参考总数 71 超出上限 70")

    def test_neutral_style_audio_music_pink_elephant_and_ref_syntax_checks(self):
        p_ns = self._base_plan()
        p_ns["units"][0].pop("style")
        _check_veto(self, p_ns, "缺少单元风格与声音声明")

        p_nm = self._base_plan()
        p_nm["units"][0]["style"] = p_nm["units"][0]["style"].split("音乐：")[0].strip()
        rep_nm = _check_veto(self, p_nm)
        self.assertTrue(any("音频与音乐声明" in v or "风格锁字段" in v for v in rep_nm["veto"]))

        p_pk = self._base_plan()
        p_pk["units"][0]["style"] = (
            p_pk["units"][0]["style"]
            .replace("暗部沉实通透。", "暗部沉实通透、无明显白雾。")
            .replace("保留真实毛孔与细微皮纹。", "无油光、保留真实毛孔与细微皮纹，拒绝网红磨皮感。")
        )
        rep_pk = compile_board(p_pk, SOURCE_TEXT)[1]
        self.assertTrue(any("白象式" in r for r in rep_pk["revise"]) and any("同义冗余负向词" in r for r in rep_pk["revise"]))

        p_br = self._base_plan()
        p_br["units"][0]["shots"][0]["composition"] += "，桌面放参考图9"
        _check_veto(self, p_br, "未上传的参考编号 参考图9")

        p_at = self._base_plan()
        p_at["ref_syntax"] = "at"
        u_at, rep_at = _check_pass(self, p_at)
        self.assertIn("@C01林夏 (林夏)", u_at[0]["video"])
        self.assertIn("林夏（参考音色）压低音量缓缓说：“我回来了。”", u_at[0]["video"])
        self.assertEqual(rep_at["revise"], [])

    def test_neutral_text_only_voice_in_header_pairs_and_inline_micro_acting(self):
        plan = self._base_plan()
        plan["assets"].pop("林夏音色")
        plan["voices"]["林夏"] = "44岁沙哑压低中低音，"
        plan["assets"]["旧照比例"] = {"kind": "image", "file": "P99比例.png", "role": "比例锚", "lock": "手掌比例参考"}
        plan["pairs"] = [["旧照", "旧照比例"]]
        plan["units"][0]["shots"][1]["visible"].append("旧照比例")
        units, _ = _check_pass(self, plan)
        video, shot3 = units[0]["video"], units[0]["shots"][2]["video"]
        self.assertIn("参考图1（林夏）— 窄脸短黑发，墨蓝开衫（按单元裁剪）；声线：44岁沙哑压低中低音。", video)
        self.assertNotIn("无音频参考", video)
        self.assertIn("参考图2（旧照外观）与参考图4（比例）同属唯一一件实物：", video)
        self.assertNotIn("44岁沙哑压低中低音", shot3)
        self.assertIn("林夏压低音量缓缓说：“我回来了。”", shot3)

        p_half = copy.deepcopy(plan)
        p_half["units"][0]["shots"][1]["visible"].remove("旧照比例")
        _check_veto(self, p_half, "成对参考不全")

        p_inl = self._base_plan()
        p_inl["micro_acting_mode"] = "inline"
        u_inl, rep_inl = _check_pass(self, p_inl)
        self.assertEqual(rep_inl["revise"], [])
        self.assertNotIn("⚠️", u_inl[0]["video"])
        self.assertNotIn("\n微表演：", u_inl[0]["video"])
        self.assertIn("\n微表演细节：\n- 林夏：", u_inl[0]["video"])

    def test_neutral_option_a_micro_acting_modes_multirole_dedup_and_compat(self):
        p_miss = self._base_plan()
        p_miss["micro_acting_mode"] = "separate"
        p_miss["units"][0]["shots"][2].pop("acting", None)
        _check_veto(self, p_miss, "微表演须逐人覆盖可读面孔")

        p_omit = self._base_plan()
        p_omit["micro_acting_mode"] = "separate"
        s0, s1, s2 = p_omit["units"][0]["shots"]
        s0.update(size="全景", faces=[], looks=[])
        s0.pop("acting", None)
        s1.update(seconds=1.2, angle="桌面侧后背影", composition="背影斜立桌旁，手指捏起桌面旧照磨毛纸角", faces=[], looks=[], no_face_reason="背影构图且无可读面孔")
        s1["steps"][0]["until"], s1["steps"][1]["until"] = 0.6, 1.2
        s1.pop("acting", None)
        s2["seconds"] = s2["steps"][-1]["until"] = 3.8
        u_omit, _ = _check_pass(self, p_omit)
        self.assertNotIn("微表演细节：", u_omit[0]["shots"][0]["video"])
        self.assertNotIn("微表演细节：", u_omit[0]["shots"][1]["video"])
        self.assertIn("\n微表演细节：\n- 林夏：", u_omit[0]["shots"][2]["video"])
        self.assertNotIn("⚠️", u_omit[0]["video"])

        for mode in ("separate", "inline"):
            p_m = self._base_plan()
            p_m["micro_acting_mode"] = mode
            p_m["assets"]["陈伯"] = {"kind": "image", "file": "C02陈伯.png", "role": "面貌", "lock": "花白短发，深灰立领夹克"}
            p_m["voices"]["陈伯"] = "低沉克制老年男声"
            p_m["scenes"]["1-1"]["opening"]["陈伯"] = "立于门边静观"
            for sh in p_m["units"][0]["shots"]:
                if "in" in sh:
                    sh["in"]["陈伯"] = "立于门边静观"
                sh["out"]["陈伯"] = "立于门边静观"
            p_m["units"][0]["shots"][2].update(
                visible=["林夏", "陈伯", "旧照"], screen={"陈伯": "左", "林夏": "右"},
                looks=[["林夏", "陈伯", "左"], ["陈伯", "林夏", "右"]],
                composition="双人中近景，陈伯居画左面向画右林夏，林夏居画右面向画左低语",
                faces=["林夏", "陈伯"],
                acting={
                    "林夏": {"cue": "说出“我回来了”落尾时", "response": "下眼睑微收、肩颈卸力半寸，尾拍缓眨一次"},
                    "陈伯": {"cue": "听见归来低语瞬间", "response": "双唇闭合静听，喉结轻动吞咽半拍、指节在门框上微松"},
                },
            )
            u_m, rep_m = _check_pass(self, p_m)
            self.assertEqual(rep_m["revise"], [])
            s3v = u_m[0]["shots"][2]["video"]
            self.assertEqual(s3v.count("微表演细节："), 1)
            self.assertIn(
                "\n微表演细节：\n- 林夏：说出“我回来了”落尾时，下眼睑微收、肩颈卸力半寸，尾拍缓眨一次。\n- 陈伯：听见归来低语瞬间，双唇闭合静听，喉结轻动吞咽半拍、指节在门框上微松。",
                s3v,
            )
            self.assertNotIn("⚠️", u_m[0]["video"])

        p_dup = self._base_plan()
        p_dup["units"][0]["shots"][2]["acting"]["林夏"] = {"cue": "说完“我回来了。”时", "response": p_dup["units"][0]["shots"][2]["steps"][0]["action"]}
        _check_veto(self, p_dup, "微表演照抄动作栏")
        p_dup["units"][0]["shots"][2]["acting"]["林夏"] = {"cue": "开口瞬间", "response": "低声念出我回来了。"}
        _check_veto(self, p_dup, "微表演不复述整句对白")

        p_sig = self._base_plan()
        sh0, rv, act_str = p_sig["units"][0]["shots"][0], Review(), "- 林夏：触及门把手瞬间，指尖微顿半拍、呼吸轻收。"
        v_def = serialize_shot(p_sig, sh0, 1, 0, 2, "林夏推门进屋", act_str, rv, neutral=True)[0]
        v_sep = serialize_shot(p_sig, sh0, 1, 0, 2, "林夏推门进屋", act_str, rv, neutral=True, micro_acting_mode="separate")[0]
        v_inl = serialize_shot(p_sig, sh0, 1, 0, 2, "林夏推门进屋", act_str, rv, neutral=True, micro_acting_mode="inline")[0]
        v_sd20 = serialize_shot(p_sig, sh0, 1, 0, 2, "林夏推门进屋", act_str, rv, neutral=False, micro_acting_mode="separate")[0]
        self.assertEqual((v_def, v_def), (v_sep, v_inl))
        self.assertIn("\n微表演细节：\n- 林夏：", v_def)
        self.assertNotIn("⚠️", v_def)
        self.assertIn("\n⚠️⚠️⚠️微表演细节：\n- 林夏：", v_sd20)
        with self.assertRaises(ValueError):
            serialize_shot(p_sig, sh0, 1, 0, 2, "林夏推门进屋", act_str, rv, neutral=True, micro_acting_mode="legacy")

    def test_neutral_plot_bleed_sd20_symbol_integer_secs_and_digits(self):
        p_bleed = self._base_plan()
        p_bleed["units"][0]["layout"] = "剧情概述：林夏夜归拾起旧照。" + p_bleed["units"][0]["layout"]
        _check_veto(self, p_bleed, "剧情概述不得写入")

        for mut in (
            lambda p: p["units"][0]["shots"][0].__setitem__("composition", p["units"][0]["shots"][0]["composition"] + "，⚠️注意"),
            lambda p: p["units"][0].__setitem__("layout", "⚠️空间布局：" + p["units"][0]["layout"]),
            lambda p: p["units"][0].__setitem__("layout", "（以主视角面对桌面）：\n⚠️⚠️⚠️微表演细节：\n- 舞台格局：旧木桌居中。"),
        ):
            ps = self._base_plan()
            mut(ps)
            self.assertTrue(any("混入 SD2.0 专用符号" in r for r in compile_board(ps, SOURCE_TEXT)[1]["revise"]))

        p_frac = self._base_plan()
        p_frac["seconds"] = p_frac["units"][0]["seconds"] = 7.5
        p_frac["units"][0]["shots"][2]["seconds"] = p_frac["units"][0]["shots"][2]["steps"][-1]["until"] = 3.5
        _check_veto(self, p_frac, "须为整数秒")

        p_dig = self._base_plan()
        p_dig["beats"][-1].update(quote="低声说：“第90天回来了。”", line="第90天回来了。")
        p_dig["units"][0]["shots"][2]["steps"][1]["speech"][1] = "第90天回来了。"
        u_dig, _ = _check_pass(self, p_dig, SOURCE_TEXT.replace("我回来了。", "第90天回来了。"))
        self.assertIn("“第90天回来了。”", u_dig[0]["video"])

        p_dd = self._base_plan()
        p_dd["units"][0]["shots"][0].update(angle="桌边齐胸侧拍中景", move="固定机位，焦点稳落在桌边伸出的手指", cut_on="手停桌沿，硬切镜头2")
        p_dd["units"][0]["shots"][1].update(size="大特写", angle="桌前斜俯特写")
        u_dd, _ = _check_pass(self, p_dd)
        s1v, s2v = u_dd[0]["shots"][0]["video"], u_dd[0]["shots"][1]["video"]
        self.assertNotIn("中景中景", s1v)
        self.assertNotIn("特写大特写", s2v)
        self.assertIn("桌前斜俯大特写", s2v)
        self.assertEqual((s1v.count("焦点"), s1v.count("硬切镜头2")), (1, 1))

    def test_neutral_official_sample_and_post_nodes_markdown(self):
        plan, src = _load_nhw()
        plan["post_nodes"] = [{"shot": "U-02-S02", "type": "屏显文字与切黑", "spec": "保留桌面净面，封条编号与片尾黑屏交离线后期合成", "handoff": "NLE 精剪与合成层"}]
        units, rep = _check_pass(self, plan, src)
        self.assertEqual(rep["minimum"], 100)
        md_text = markdown(plan, units, rep)
        for req in ("| U-02-S02 续B05 |", "## 后期合成台账（POST_NODES）", "屏显文字与切黑"):
            self.assertIn(req, md_text)
        for u in units:
            self.assertNotIn("POST_NODES", u["video"])
            self.assertNotIn("屏显文字与切黑", u["video"])
        self.assertIn("参考图2（铜怀表外观）与参考图3（比例）同属唯一一件实物：", units[0]["video"])
        self.assertNotIn("C02陈伯.png", units[0]["operator"])
        self.assertIn("画外陈伯（低沉浑厚、克制稳重的老年男中音）", units[0]["video"])
        self.assertNotIn("无音频参考", units[0]["video"])

    def test_neutral_hygiene_check_files_bridge_abuse_and_voice_punctuation(self):
        base_plan, src_txt = _load_nhw()
        units, _ = _check_pass(self, base_plan, src_txt)
        self.assertIn("画外陈伯（低沉浑厚、克制稳重的老年男中音）沉稳笃定地低声应答：“放心，封条已备好。”", units[0]["video"])

        p_leak = copy.deepcopy(base_plan)
        p_leak["units"][0]["layout"] += "\n- 备忘：参考 C01林夏.png 站位。"
        _check_veto(self, p_leak, "文件名泄漏", src_txt)

        p_prev = copy.deepcopy(base_plan)
        p_prev["units"][0]["shots"][0]["steps"][0]["action"] = "承接上镜，林夏推门进屋将沾雨的铜怀表轻放矮柜台面"
        _check_veto(self, p_prev, "单元首镜含跨片段相对指代", src_txt)

        p_side = copy.deepcopy(base_plan)
        p_side["units"][0]["shots"][0]["steps"][1]["action"] = "旧照静置画右桌角，林夏低声立下交代"
        rep_side = compile_board(p_side, src_txt)[1]
        self.assertEqual(rep_side["revise"], [])
        self.assertTrue(any("静态画面方位词" in n for n in rep_side["advisories"]), rep_side["advisories"])

        p_dyn = copy.deepcopy(base_plan)
        p_dyn["units"][0]["shots"][0]["steps"][0]["action"] = "林夏自画左推门快步跨向画右矮柜，将沾雨的铜怀表稳稳轻放台面"
        self.assertFalse(any("静态画面方位词" in n for n in compile_board(p_dyn, src_txt)[1]["advisories"]))

        with _tmp_files() as adir:
            _check_veto(self, base_plan, "本地参考文件缺失", src_txt, assets_dir=adir)
            for asset in base_plan["assets"].values():
                if asset.get("file"):
                    (adir / asset["file"]).write_bytes(b"stub")
            _check_pass(self, base_plan, src_txt, assets_dir=adir)

        p_err = copy.deepcopy(base_plan)
        p_err["units"][0]["shots"][0].update(size="超大广角", lens="标准镜头")
        rep_err = compile_board(p_err, src_txt)[1]
        self.assertTrue(any("超大广角" in v and "合法值" in v for v in rep_err["veto"]))
        self.assertTrue(any("标准镜头" in v and "示例" in v for v in rep_err["veto"]))

        p_br = copy.deepcopy(PHOTO)
        p_br.update(model="neutral", seconds=8)
        u = p_br["units"][0]
        u["seconds"] = 8
        s1, s2 = copy.deepcopy(u["shots"][0]), copy.deepcopy(u["shots"][1])
        s1.update(seconds=2, steps=[dict(s1["steps"][0], until=2)])
        s2.update(seconds=2, steps=[{"action": "林夏低头盯住旧照边角", "until": 2}], owns=[], continues=[s1["owns"][0]], bridge="转切桌角", out=copy.deepcopy(s1["out"]), **{"in": copy.deepcopy(s1["out"])})
        s3 = dict(copy.deepcopy(s2), purpose="确认林夏指尖停顿", size="近景", bridge="转切肩侧")
        s4 = dict(copy.deepcopy(s2), purpose="定格旧照压痕", size="大特写", bridge="转切桌面")
        u["shots"] = [s1, s2, s3, s4]
        rep_br = compile_board(p_br, SOURCE_TEXT)[1]
        self.assertEqual(rep_br["revise"], [])
        self.assertTrue(any("滥用 bridge" in n for n in rep_br["advisories"]))

    def test_character_asset_lint_multi_block_track_a_and_track_b(self):
        good_a = _TRACK_A_PHOTO.replace("单人单幅无字。", "单人单幅。")
        md_a = f"# Role A\n{_fenced(good_a)}\n# Role B\n{_fenced(good_a + ' 8K超高清高级感。')}"
        proc_a = _run_script("character_asset_lint.py", "--mode", "track_a", "--json", "-", input_text=md_a)
        data_a = json.loads(proc_a.stdout)
        self.assertEqual((proc_a.returncode, data_a["blocks"]), (1, 2))
        self.assertTrue(any("[Block 2]" in e for e in data_a["errors"]))

        good_b = _track_b(body="纯色浅灰无缝背景，哑光皮肤质感，皮肤通透。", neg="负面清单：美颜磨皮，格3出现头脸，手持道具，环境溢色，CG，插画，3D渲染")
        proc_b = _run_script("character_asset_lint.py", "--mode", "track_b", "--json", "-", input_text=_fenced(good_b, good_b.replace("空手，", "")))
        data_b = json.loads(proc_b.stdout)
        self.assertEqual((proc_b.returncode, data_b["blocks"]), (1, 2))
        self.assertTrue(any("[Block 2]" in e for e in data_b["errors"]))

    def test_focus_dedup_variants_rack_focus_and_read_point(self):
        p = self._base_plan()
        p["units"][0]["shots"][0].update(move="平稳缓推，焦点稳落在桌边伸出的手指上", focus="桌边伸出的手指与泛黄相纸")
        p["units"][0]["shots"][1].update(
            composition="手从画右进入，左中部保留旧照磨毛纸角与桌面间隙",
            move="固定机位保持凝滞感，焦点先锁前景桌上的旧照，于3.2秒轻柔拉焦掠向林夏紧绷指尖后稳停",
            focus="桌上的旧照与林夏指尖", read_point="旧照",
        )
        p["units"][0]["shots"][2].update(move="缓慢推近并轻缓拉焦", focus="由前景旧照移焦至后景林夏双眼")
        s1v, s2v, s3v = [s["video"] for s in _check_pass(self, p)[0][0]["shots"]]
        self.assertIn("摄影机运动：平稳缓推，焦点稳落在桌边伸出的手指上。", s1v)
        self.assertEqual((s1v.count("焦点"), s2v.count("焦点")), (1, 1))
        self.assertIn("焦点先锁前景桌上的旧照，于3.2秒轻柔拉焦掠向林夏紧绷指尖后稳停。", s2v)
        self.assertIn("摄影机运动：缓慢推近并轻缓拉焦，焦点由前景旧照移焦至后景林夏双眼。", s3v)
        self.assertNotIn("焦点落在由", s3v)

        p2 = self._base_plan()
        p2["units"][0]["shots"][0].update(move="平稳缓推，由前景桌面柔缓拉焦至后景林夏指尖", focus="林夏指尖")
        p2["units"][0]["shots"][1].update(composition="手从画右进入，左中部保留旧照磨毛纸角与桌面间隙", move="跟拍推进，焦点稳落在林夏微颤指尖", focus="桌上的旧照与林夏指尖", read_point="旧照")
        u2, _ = _check_pass(self, p2)
        self.assertIn("摄影机运动：平稳缓推，由前景桌面柔缓拉焦至后景林夏指尖。", u2[0]["shots"][0]["video"])
        self.assertNotIn("焦点落在林夏指尖", u2[0]["shots"][0]["video"])
        self.assertIn("摄影机运动：跟拍推进，焦点稳落在林夏微颤指尖（兼落旧照）。", u2[0]["shots"][1]["video"])

    def test_text_only_offscreen_asset_preserves_voice_without_duplication(self):
        p = copy.deepcopy(PHOTO)
        p["model"] = "neutral"
        p["assets"]["门外长辈"] = {"kind": "image", "lock": "50岁冷峻西装男子", "voice_desc": "50岁沉冷低哑欧美男中音"}
        p["voices"]["门外长辈"] = "（50岁沉冷低哑欧美男中音）"
        p["beats"][2]["speaker"] = "门外长辈"
        p["units"][0]["shots"][2]["offscreen"] = ["门外长辈"]
        p["units"][0]["shots"][2]["steps"][1]["action"] = "林夏双唇闭合静听门外低声开口"
        vid = _check_pass(self, p)[0][0]["video"]
        self.assertNotIn("门外长辈：50岁冷峻西装男子", vid)
        self.assertIn("画外门外长辈（50岁沉冷低哑欧美男中音）", vid)
        self.assertIn("林夏：", vid)
        self.assertEqual(vid.count("（50岁沉冷低哑欧美男中音）"), 1)

    def test_neutral_soft_advisories_stiff_wording_and_sapi_active_margin(self):
        p_stiff = self._base_plan()
        p_stiff["units"][0]["shots"][0]["steps"][0]["action"] = "林夏死死瞪向桌面，红点锁死她眉心，她双唇闭合纹丝不动"
        units_s, rep_s = _check_pass(self, p_stiff)
        self.assertEqual((rep_s["minimum"], rep_s["revise"]), (100, []))
        self.assertIn("林夏死死瞪向桌面", units_s[0]["video"])
        self.assertTrue(any(all(k in n for k in ("过度僵硬措辞", "死死瞪", "红点锁死", "纹丝不动", "软提示")) for n in rep_s["advisories"]))

        p_ok = self._base_plan()
        p_ok["units"][0]["shots"][0]["steps"][0].update(action="林夏双掌死死抓住湿滑木桌边缘稳住摇晃身形", sfx="轮胎锁死尖啸与刹车锁死滑行声")
        p_ok["beats"][2].update(quote=p_ok["beats"][2]["quote"].replace("我回来了。", "我死死瞪着回来了。"), line="我死死瞪着回来了。")
        p_ok["units"][0]["shots"][2]["steps"][1]["speech"][1] = "我死死瞪着回来了。"
        rep_ok = _check_pass(self, p_ok, SOURCE_TEXT.replace("我回来了。", "我死死瞪着回来了。"))[1]
        self.assertFalse(any("过度僵硬措辞" in n for n in rep_ok["advisories"]))

        p_sapi = self._base_plan()
        with mock.patch.object(sl, "say_time", return_value=[{"status": "ok", "raw": 2.35, "active": 1.40}]):
            rep_t = _check_pass(self, p_sapi, use_sapi=True)[1]
        self.assertEqual((rep_t["minimum"], rep_t["revise"]), (100, []))
        self.assertTrue(any("SAPI 净声余量偏紧" in n and "软提示" in n for n in rep_t["advisories"]))

        p_sd = _make_plan("Seedance 2.0", with_audio=True, strict_style=True)
        p_sd["seconds"] = p_sd["units"][0]["seconds"] = 8.0
        p_sd["units"][0]["shots"][2]["seconds"] = 4.0
        p_sd["units"][0]["shots"][2]["steps"][1]["until"], p_sd["units"][0]["shots"][2]["steps"][2]["until"] = 3.0, 4.0
        with mock.patch.object(sl, "say_time", return_value=[{"status": "ok", "raw": 3.00, "active": 2.10}]):
            self.assertTrue(any("SAPI 净声余量偏紧" in n for n in _check_pass(self, p_sd, use_sapi=True)[1]["advisories"]))

        with mock.patch.object(sl, "say_time", return_value=[{"status": "ok", "raw": 2.35, "active": 1.10}]):
            self.assertFalse(any("SAPI 净声余量偏紧" in n for n in _check_pass(self, p_sapi, use_sapi=True)[1]["advisories"]))

        with mock.patch.object(sl, "say_time", return_value=[{"status": "ok", "raw": 2.90, "active": 2.20}]):
            _check_veto(self, p_sapi, "SAPI 净发声超窗", use_sapi=True)

    def test_director_freedom_untying_cinema_cases_and_compiler_fidelity(self):
        p_lens = self._base_plan()
        for sh, ln in zip(p_lens["units"][0]["shots"], ("8mm鱼眼镜头，F2.8深景深", "50mm移轴定焦，F2.0浅景深", "40mm变形宽银幕，T2.0浅景深")):
            sh["lens"] = ln
        _check_pass(self, p_lens)

        p_edge = self._base_plan()
        p_edge["units"][0]["shots"][0]["center"], p_edge["units"][0]["shots"][1]["center"] = [8, 45], [50, 88]
        rep_e = _check_pass(self, p_edge)[1]
        self.assertEqual((rep_e["minimum"], rep_e["revise"]), (100, []))
        self.assertTrue(any("左右偏心边缘构图" in n and "软提示" in n for n in rep_e["advisories"]))
        self.assertTrue(any("落点接近上下边缘" in n and "软提示" in n for n in rep_e["advisories"]))

        p_back = self._base_plan()
        p_back["units"][0]["shots"][0].update(composition="林夏背对镜头立于画左窗前面向画右雨幕，只见剪影背影", looks=[["林夏", "旧照", "右"]], faces=[], acting={})
        _check_pass(self, p_back)

        p_tilt = self._base_plan()
        p_tilt["units"][0]["shots"][0].update(size="近景", heights=[0.05, 1.65], move="由湿鞋底沿裙摆缓慢垂直上摇至苍白面庞", composition="画中自沾泥鞋底顺裙摆向上推摇至胸口以上面庞")
        self.assertEqual(_check_pass(self, p_tilt)[1]["minimum"], 100)

        p_ov = self._base_plan()
        p_ov["units"][0]["shots"][2]["steps"][0]["until"], p_ov["units"][0]["shots"][2]["steps"][1]["from"] = 1.2, 0.4
        rep_ov = _check_pass(self, p_ov)[1]
        self.assertEqual((rep_ov["minimum"], rep_ov["revise"]), (100, []))
        self.assertTrue(any("语音重叠 0.8s" in n and "软提示" in n for n in rep_ov["advisories"]))
        p_ov["units"][0]["shots"][2]["steps"][0]["until"] = 1.8
        _check_veto(self, p_ov)

        p_act = self._base_plan()
        p_act["units"][0]["shots"][2]["acting"]["林夏"]["response"] = "整个人瞬间僵冷下来，气场陡然一沉"
        _check_pass(self, p_act)

        p_cam = self._base_plan()
        p_cam["units"][0]["shots"][0]["move"] = "前半拍缓慢推近，至镜尾转为固定机位稳住"
        p_cam["units"][0]["shots"][1]["move"] = "先推进半步，到位后改为固定机位"
        _check_pass(self, p_cam)

        p_fid = self._base_plan()
        s0f = p_fid["units"][0]["shots"][0]
        s0f.update(move="缓慢前推，焦点稳落在桌沿", focus="先落桌沿再移焦至窗外黑影", looks=[["林夏", "旧照", "左"]], composition="林夏居画右俯身微侧，旧照平放桌心偏左")
        s0f["screen"]["旧照"] = "左"
        s3f = p_fid["units"][0]["shots"][2]
        s3f["steps"][1]["action"] = "{speech}，说完随即猛地合上相册转身背对镜头"
        s3f["steps"][1].pop("delivery")
        u_fid, rep_fid = _check_pass(self, p_fid)
        self.assertIn("缓慢前推，焦点稳落在桌沿；焦点先落桌沿再移焦至窗外黑影。", u_fid[0]["shots"][0]["video"])
        self.assertTrue(any("另有移焦信息" in n and "软提示" in n for n in rep_fid["advisories"]))
        self.assertNotIn("林夏面朝画左", u_fid[0]["shots"][0]["video"])
        self.assertIn("林夏（参考音频1）：“我回来了。”说完随即猛地合上相册转身背对镜头", u_fid[0]["shots"][2]["video"])


class Phase2AdversarialAndFidelityTests(unittest.TestCase):
    def _base(self, model="neutral", with_audio=False):
        return _make_plan(model, with_audio=with_audio, strict_style=(True if model != "neutral" else None))

    def test_advisories_split_from_revise_and_markdown_rendering(self):
        p = self._base()
        p["units"][0]["shots"][0]["center"] = [8, 88]
        units, rep = _check_pass(self, p)
        self.assertEqual((rep["minimum"], rep["revise"]), (100, []))
        self.assertTrue(rep["advisories"])
        md = markdown(p, units, rep)
        self.assertNotIn("## 复核", md)
        self.assertIn("## 导演复核提示（不扣分、不要求清零）", md)

    def test_false_positive_fixes_placeholder_compass_fullbody_vague_asset_and_last_cut(self):
        p = self._base()
        p["units"][0]["shots"][0]["steps"][0]["action"] = "林夏在合同上按住指印，随即连同上衣披上与来人一同上车"
        _check_pass(self, p)
        p["units"][0]["shots"][0]["light"] = "同上"
        _check_veto(self, p)

        p_c = self._base()
        p_c["units"][0]["shots"][0]["composition"] = "林夏居画右面向西式雕花木门，朝西服男子点头，窗外偏北美风格木廊与南法窗台"
        _check_pass(self, p_c)
        p_c["units"][0]["shots"][0]["composition"] += "，靠近东墙百叶窗"
        _check_veto(self, p_c)

        p_fb = self._base()
        p_fb["units"][0]["shots"][1]["composition"] = "手从画右进入，特写她全身湿透后微颤的指尖与左中部磨毛纸角"
        _check_pass(self, p_fb)
        p_fb["units"][0]["shots"][1]["composition"] = "手从画右进入，画面完整拍下林夏全身与磨毛纸角"
        _check_veto(self, p_fb)

        p_v = self._base()
        p_v["units"][0]["shots"][0].update(composition="画右腰以上，外套随意搭在肩头，左下旧照留一掌空隙", reason="营造极其紧张的氛围节奏")
        p_v["units"][0]["shots"][2]["acting"]["林夏"]["cue"] = "听见门外等等两字停住"
        self.assertEqual(compile_board(p_v, SOURCE_TEXT)[1]["revise"], [])

        p_a = self._base()
        p_a["assets"]["手机"] = {"kind": "image", "file": "P02手机.png", "role": "手机", "lock": "黑色直板手机"}
        p_a["units"][0]["shots"][0]["steps"][0]["action"] = "林夏听见隔壁隐约传来手机铃声，走到桌边停住"
        _check_pass(self, p_a)
        p_a["units"][0]["shots"][0]["steps"][0]["action"] = "林夏拿起桌上的手机走到桌边停住"
        _check_veto(self, p_a)

        p_cut = self._base()
        p_cut["units"][0]["shots"][2].pop("cut")
        u_cut, rep_cut = _check_pass(self, p_cut)
        self.assertIn("| — |", markdown(p_cut, u_cut, rep_cut))
        p_cut["units"][0]["shots"][0]["cut"] = ""
        _check_veto(self, p_cut)

    def test_semantic_equivalence_tilt_multiphase_lens_vectors_noface_and_framing(self):
        for model in ("neutral", "Seedance 2.0"):
            for mv in ("自下而上缓慢摇至面庞", "从湿鞋底缓缓抬镜至苍白面容", "摇臂自脚边缓缓升起扫至冷眸", "由湿鞋底缓慢拉远至全景面庞"):
                p = self._base(model=model)
                p["units"][0]["shots"][0].update(size="近景", heights=[0.05, 1.65], move=mv, composition="画中自沾泥鞋底顺裙摆扫至冷眸面容")
                _check_pass(self, p)

        for mv in (
            "起幅固定机位，于1.0秒缓慢推近", "起幅固定机位，门开后缓慢推近", "先固定机位停驻，再急推近",
            "固定机位，不作推近", "固定机位配合镜内急变焦推近", "前半段横移跟拍，人物坐下后收稳成固定机位",
        ):
            p = self._base()
            p["units"][0]["shots"][0]["move"] = mv
            _check_pass(self, p)
        p_bad = self._base()
        p_bad["units"][0]["shots"][0]["move"] = "固定机位同时推近跟拍"
        _check_veto(self, p_bad)

        for ln in (
            "50mm标准定焦，F2.0，浅景深", "变形宽银幕40mm，T2.0浅景深", "手机主摄26mm等效，F1.8深景深",
            "24-70mm f/2.8 纪实变焦镜头，手持急推变焦", "CCTV广角监控镜头（等效24mm，F2.8深景深）", "50mm, f/2.0, shallow depth of field",
        ):
            p = self._base()
            p["units"][0]["shots"][0]["lens"] = ln
            _check_pass(self, p)

        for act in ("林夏向画左退了两步，低头望向旧照", "林夏由画右走入，停在桌边", "林夏抬手指向画左桌面旧照", "林夏朝画右迈出半步"):
            p = self._base()
            p["units"][0]["shots"][0]["steps"][0]["action"] = act
            self.assertEqual(compile_board(p, SOURCE_TEXT)[1]["revise"], [], act)

        for comp in ("林夏背身立于画左面向画右", "林夏侧背立于画左，帽檐压低遮住全脸", "林夏戴全罩头盔立于画左面向画右", "第一人称主观POV，仅见林夏画左伸出的右手探向画右旧照"):
            p = self._base()
            p["units"][0]["shots"][0].update(composition=comp, screen={"林夏": "左", "旧照": "右"}, looks=[["林夏", "旧照", "右"]], faces=[])
            p["units"][0]["shots"][0].pop("acting", None)
            p["units"][0]["shots"][1]["moved"] = ["林夏"]
            _check_pass(self, p)

        p_f = self._base()
        p_f["units"][0]["shots"][0]["composition"] = "林夏立于三分点，逆光剪影与窗格呈对称构图"
        rep_f = compile_board(p_f, SOURCE_TEXT)[1]
        self.assertEqual((rep_f["revise"], rep_f["advisories"]), ([], []))

    def test_looks_8_directions_mirror_cross_scene_reset_and_static_action_steps(self):
        p = self._base()
        p["assets"]["陈默"] = {"kind": "image", "file": "C02陈默.png", "role": "配角", "lock": "深灰风衣男子"}
        p["units"][0]["shots"][0].update(
            visible=["林夏", "旧照", "陈默"], screen={"林夏": "左", "陈默": "右"},
            composition="画左落地镜前林夏面向画左镜面注视镜中画右走近的陈默倒影", looks=[["林夏", "陈默", "左"]],
        )
        p["units"][0]["shots"][1]["moved"] = ["林夏"]
        _check_pass(self, p)

        for d in ("上", "下", "前", "后", "镜头", "镜中"):
            p_d = self._base()
            p_d["units"][0]["shots"][0]["looks"] = [["林夏", "旧照", d]]
            _check_pass(self, p_d)

        p_st = self._base()
        p_st["units"][0]["shots"][2]["steps"] = [
            {"until": 1.0, "action": "林夏端坐桌前静听", "sfx": "远处钟声一响"},
            {"until": 2.2, "action": "林夏端坐桌前静听", "speech": ["C", "我回来了。"], "delivery": "轻声自语"},
            {"until": 3.0, "action": "林夏端坐桌前静听", "sfx": "门锁轻响"},
        ]
        self.assertEqual(_check_pass(self, p_st)[1]["revise"], [])

        p_mc = self._base()
        p_mc["units"][0]["shots"].pop()
        p_mc["units"][0]["seconds"] = 4
        sc2 = copy.deepcopy(p_mc["scenes"]["1-1"])
        sc2["opening"] = copy.deepcopy(p_mc["units"][0]["shots"][-1]["out"])
        p_mc["scenes"]["1-2"] = sc2
        p_mc["beats"][-1]["scene"] = "1-2"
        s_m = copy.deepcopy(p_mc["units"][0]["shots"][1])
        s_m.pop("in", None)
        s_m.update(
            owns=["C"], seconds=3, detail={}, faces=["林夏"],
            acting={"林夏": {"cue": "旧照再次入画时", "response": "拇指轻颤停住"}},
            steps=[{"until": 3, "action": "林夏轻抚旧照", "speech": ["C", "我回来了。"], "delivery": "轻声开口"}],
        )
        p_mc["units"].append(dict(p_mc["units"][0], id="U-02", scene="1-2", transition="跨日匹配剪辑", carry=[], seconds=3, shots=[s_m]))
        rep_mc = _check_pass(self, p_mc)[1]
        self.assertEqual(rep_mc["revise"], [])
        self.assertFalse(any("复用前镜" in a or "同机位同构图" in a for a in rep_mc["advisories"]))

    def test_compiler_fidelity_focus_speech_inline_acting_cut_on_angle_and_gaze(self):
        p = self._base()
        p["units"][0]["shots"][0].update(move="缓缓前推", focus="先落前景旧照，再移焦至后景林夏")
        p["units"][0]["shots"][1].update(move="固定机位", focus="稳落在纸角与拇指接触处")
        p["units"][0]["shots"][2].update(move="缓慢推近", focus="从门缝探进来的那只手")
        u, _ = _check_pass(self, p)
        for idx, exp in (
            (0, "摄影机运动：缓缓前推，焦点先落前景旧照，再移焦至后景林夏。"),
            (1, "摄影机运动：固定机位，焦点稳落在纸角与拇指接触处。"),
            (2, "摄影机运动：缓慢推近，焦点落在从门缝探进来的那只手。"),
        ):
            self.assertIn(exp, u[0]["shots"][idx]["video"])

        for noun_mod in ("停步望向书桌中央的林夏眼神", "转眸深看旧照的林夏", "跟步进门的身影", "贴好封条的铜怀表", "落泪的侧脸"):
            p_nm = self._base()
            p_nm["units"][0]["shots"][0].update(move="固定机位", focus=noun_mod)
            self.assertIn(f"摄影机运动：固定机位，焦点落在{noun_mod}。", compile_board(p_nm, SOURCE_TEXT)[0][0]["shots"][0]["video"])

        p_miss = self._base()
        p_miss["units"][0]["shots"][0].update(move="缓推跟焦至桌边手指", focus="桌边手指")
        p_miss["units"][0]["shots"][2].update(move="缓慢推近，焦点稳落在旧照", focus="旧照与身后缓缓推门而入的林夏")
        u_m, rep_m = compile_board(p_miss, SOURCE_TEXT)
        self.assertIn("摄影机运动：缓推跟焦至桌边手指。", u_m[0]["shots"][0]["video"])
        self.assertTrue(any("未写入 move" in a for a in rep_m["advisories"]))

        p_sp = self._base(with_audio=True)
        p_sp["units"][0]["shots"][2]["steps"][1] = {"until": 2.2, "action": "她边整理袖口边{speech}，话音未落便推门而出", "speech": ["C", "我回来了。"]}
        u_sp, _ = _check_pass(self, p_sp)
        s3_sp = u_sp[0]["shots"][2]["video"]
        self.assertNotIn("边林夏", s3_sp)
        self.assertNotIn("。”，", s3_sp)
        self.assertIn("她边整理袖口边（参考音频1）：“我回来了。”话音未落便推门而出。", s3_sp)
        self.assertIn("（音效：纸边擦过木面）；②", u_sp[0]["shots"][1]["video"])

        p_col = self._base(with_audio=True)
        p_col["units"][0]["shots"][2]["steps"][1] = {"until": 2.2, "action": "林夏低声开口：", "speech": ["C", "我回来了。"], "delivery": "沙哑低语"}
        self.assertIn("林夏低声开口（参考音频1）沙哑低语：“我回来了。”；③", compile_board(p_col, SOURCE_TEXT)[0][0]["shots"][2]["video"])

        p_at = self._base(with_audio=True)
        p_at["ref_syntax"] = "at"
        p_at["beats"] = [
            {"id": "A", "scene": "1-1", "quote": "林夏走到桌边。"},
            {"id": "B", "scene": "1-1", "quote": "妈，", "speaker": "林夏", "line": "妈，"},
            {"id": "C", "scene": "1-1", "quote": "我回来了。", "speaker": "林夏", "line": "我回来了。"},
        ]
        p_at["units"][0]["shots"][1].update(
            detail={}, faces=["林夏"], acting={"林夏": {"cue": "指尖触纸瞬间", "response": "喉结微动轻唤一声"}},
            steps=[{"until": 2, "action": "林夏指尖轻抬旧照", "speech": ["B", "妈，"], "changes": ["旧照"]}],
        )
        p_at["units"][0]["shots"][1].pop("read_point", None)
        self.assertEqual(_check_pass(self, p_at, "林夏走到桌边。\n>`妈，`\n>`我回来了。`\n")[0][0]["video"].count("（参考音色）"), 2)

        p_fold = self._base(with_audio=True)
        p_fold["micro_acting_mode"] = "inline"
        for sh in p_fold["units"][0]["shots"]:
            sh.pop("acting", None)
        self.assertNotIn("微表演", _check_pass(self, p_fold)[0][0]["video"])
        p_fold["units"][0]["shots"][0]["steps"][0]["action"] = "非常激动"
        _check_veto(self, p_fold)

        p_meta = self._base()
        p_meta["units"][0]["shots"][0].update(
            size="全景", angle="旧宅铁门外低机位仰拍宽景", looks=[["林夏", "旧照", "左"]],
            screen={"林夏": "右", "旧照": "左"}, composition="林夏居画右，旧照平放画左木桌", cut_on="语尾轻落，动作柔切手部近景",
        )
        p_meta["units"][0]["shots"][1].update(size="中近景", angle="过肩中景", cut_on="眼神落定，匹配切至镜头3")
        u_mt, _ = _check_pass(self, p_meta)
        self.assertNotIn("宽景全景", u_mt[0]["shots"][0]["video"])
        self.assertNotIn("中景中近景", u_mt[0]["shots"][1]["video"])
        self.assertIn("切点：语尾轻落，动作柔切手部近景（接镜头2）。", u_mt[0]["shots"][0]["video"])
        self.assertIn("切点：眼神落定，匹配切至镜头3。", u_mt[0]["shots"][1]["video"])
        self.assertNotIn("硬切镜头", u_mt[0]["shots"][0]["video"])

        p_gaze = self._base()
        p_gaze["units"][0]["shots"][0].update(looks=[["林夏", "旧照", "左"]], screen={"林夏": "右", "旧照": "左"}, composition="林夏居画右，旧照平放画左木桌")
        self.assertTrue(any("未显式写明视线方向" in a for a in compile_board(p_gaze, SOURCE_TEXT)[1]["advisories"]))

    def test_security_escapes_closed_and_sd20_neutral_parity(self):
        p_at = self._base()
        p_at["ref_syntax"] = "at"
        p_at["units"][0]["shots"][0]["composition"] += "，手握@根本不存在的句柄"
        _check_veto(self, p_at, "未上传的参考句柄 @根本不存在的句柄")

        p_q = self._base()
        p_q["units"][0]["shots"][0]["composition"] += "，桌面贴纸印着“C01_fake.png”与“参考图9”"
        rep_q = _check_veto(self, p_q, ".png")
        self.assertTrue(any("参考图9" in v for v in rep_q["veto"]))

        p_pair = self._base(model="Seedance 2.0")
        p_pair["assets"]["旧照比例"] = {"kind": "image", "file": "P99比例.png", "role": "比例", "lock": "手掌比例"}
        p_pair["pairs"] = [["旧照", "旧照比例"]]
        _check_veto(self, p_pair, "成对参考不全")

        p_sd = self._base(model="Seedance 2.0")
        p_sd["units"][0]["shots"][0].update(lens="40mm变形宽银幕，T2.0椭圆散景", composition="画左前景林夏紧攥旧照，画右后景深处暗窗半掩")
        p_sd["units"][0]["shots"][0]["steps"][0].update(action="林夏双手死死抓住木桌边缘，神色毫无波澜", sfx="窗外轮胎锁死急刹声")
        self.assertEqual(_check_pass(self, p_sd)[1]["revise"], [])

        p_dig = self._base(model="Seedance 2.0")
        p_dig["speech_norm"] = [["第90天", "第九十天"]]
        p_dig["beats"][-1].update(quote="低声说：“第90天我回来了。”", line="第90天我回来了。")
        p_dig["units"][0]["shots"][2]["steps"][1]["speech"][1] = "第九十天我回来了。"
        _check_pass(self, p_dig, SOURCE_TEXT.replace("我回来了。", "第90天我回来了。"))

        p_lite = self._base()
        p_lite["require_style"] = False
        p_lite["units"][0]["style"] = "风格：16mm黑白纪实。音频：中文对白与木室底噪。音乐：无配乐。"
        _check_pass(self, p_lite)

        p_3d = self._base()
        p_3d["medium"] = "stylized3d"
        p_3d["units"][0]["style"] = p_3d["units"][0]["style"].replace("皮肤：", "材质：")
        _check_veto(self, p_3d, "冲突禁词")

        p_mus = self._base(model="Seedance 2.0")
        p_mus["no_music"] = False
        _check_veto(self, p_mus, "配乐策略与音乐字段冲突")

        p_ts = self._base()
        p_ts["units"][0]["shots"][2]["move"] = "固定机位，于1.4秒轻柔拉焦至双眼"
        rep_ts = _check_veto(self, p_ts, "于1.4秒")
        self.assertTrue(any("4–7s" in v for v in rep_ts["veto"]))

    def test_verifier_round2_hardening_fixes(self):
        p_cjk_sd = self._base(model="Seedance 2.0")
        p_cjk_sd["units"][0]["shots"][0]["composition"] = "林夏按hero.png的构图居画左面向画右，穿@img1的外套"
        rep_cjk = _check_veto(self, p_cjk_sd)
        self.assertTrue(any(".png" in v or "@img1" in v for v in rep_cjk["veto"]))

        p_cjk_n = self._base()
        p_cjk_n["units"][0]["shots"][0]["composition"] = "林夏按hero.png的构图居画左"
        _check_veto(self, p_cjk_n)

        for bad_ph in ("此处TBD待补", "这里TODO完成", "填XXX即可"):
            p_ph = self._base()
            p_ph["units"][0]["shots"][0]["light"] = bad_ph
            _check_veto(self, p_ph)

        p_dn = self._base(model="Seedance 2.0")
        p_dn["speech_norm"] = {"第90天": "第九十天"}
        p_dn["beats"][-1].update(quote="低声说：“第90天我回来了。”", line="第90天我回来了。")
        p_dn["units"][0]["shots"][2]["steps"][1]["speech"][1] = "第九十天我回来了。"
        _check_pass(self, p_dn, SOURCE_TEXT.replace("我回来了。", "第90天我回来了。"))

        _, _, md_sn = _sample_unit(action="①0至3.5秒林夏轻声开口，林夏（参考音色）低语：{And the wine she drank in ninety-four…}；②3.5至5.0秒她沉默垂眸。")
        with _tmp_files({"ep.md": md_sn, "sc.md": "> `And the wine she drank in '94…`\n", "prof.json": json.dumps({"speech_norm": {"in '94…": "in ninety-four…"}})}) as d:
            proc_sn = _run_script("sd20_lint.py", d / "ep.md", "--script", d / "sc.md", "--profile", d / "prof.json")
            self.assertEqual(proc_sn.returncode, 0, proc_sn.stdout + proc_sn.stderr)

        for np_focus in (
            "锁住的铁门", "停留的泪珠", "聚合的乌云", "先落地的碎瓷", "紧跟在身后的黑影", "对准眉心的枪口",
            "锁定目标的狙击手", "定焦镜头下的老照片", "落向地面的玻璃碎片", "拉向身前的木椅",
            "切向手腕的刀刃", "移向门边的脚步", "贴于墙面的封条", "始终在门外徘徊的身影", "转向窗外的背影",
        ):
            self.assertEqual(_format_move_line("缓推", np_focus), f"缓推，焦点落在{np_focus}", np_focus)
        for pred in ("先落前景桌上的旧照，再移焦至后景林夏", "稳落在纸角与拇指接触处", "由前景旧照移焦至后景林夏双眼"):
            self.assertEqual(_format_move_line("缓推", pred), f"缓推，焦点{pred}")

        for step_dict, expected, forbidden in (
            ({"until": 2.2, "action": "门缝后冷声回应：{speech}随后陈伯皱眉停步", "speech": ["C", "我回来了。"], "delivery": "克制低沉"}, "门缝后冷声回应，林夏（参考音频1）克制低沉：“我回来了。”随后陈伯皱眉停步", "：："),
            ({"until": 2.2, "action": "林夏走到窗边{speech}陈伯闻声转头", "speech": ["C", "我回来了。"]}, "林夏走到窗边，林夏（参考音频1）：“我回来了。”陈伯闻声转头", None),
            ({"until": 2.2, "action": "林夏冷笑道：{speech}；随后转身", "speech": ["C", "我回来了。"]}, "林夏冷笑道（参考音频1）：“我回来了。”随后转身", "。”；"),
            ({"until": 2.2, "action": "林夏停在原地{speech}", "speech": ["C", "我回来了。"]}, "林夏停在原地，林夏（参考音频1）：“我回来了。”", None),
        ):
            p_s = self._base(with_audio=True)
            p_s["units"][0]["shots"][2]["steps"][1] = step_dict
            out_s = compile_board(p_s, SOURCE_TEXT)[0][0]["shots"][2]["video"]
            self.assertIn(expected, out_s)
            if forbidden:
                self.assertNotIn(forbidden, out_s)

        p_4d = self._base(model="Seedance 2.0", with_audio=False)
        p_4d["voices"]["林夏"] = "沙哑稳重女中音"
        p_4d["units"][0]["shots"][2]["steps"][1] = {"until": 2.2, "action": "林夏冷笑开口：{speech}", "speech": ["C", "我回来了。"]}
        self.assertIn("林夏冷笑开口（沙哑稳重女中音）：{我回来了。}", compile_board(p_4d, SOURCE_TEXT)[0][0]["shots"][2]["video"])

        for act, should_pass in (
            ("林夏很愤怒。{speech}", False), ("林夏非常愤怒{speech}", False), ("林夏情绪崩溃{speech}", False),
            ("她十分悲伤。{speech}", False), ("林夏站在原地{speech}", False), ("林夏站着不动{speech}", False),
            ("林夏端坐桌前静听，指尖微收后{speech}", True), ("林夏保持面无表情与目光平视，零多余表情波动，{speech}", True),
        ):
            p_in = self._base(with_audio=True)
            p_in["micro_acting_mode"] = "inline"
            s2 = p_in["units"][0]["shots"][2]
            s2.pop("acting", None)
            s2["steps"] = [{"until": 3.0, "action": act, "speech": ["C", "我回来了。"]}]
            self.assertEqual(compile_board(p_in, SOURCE_TEXT)[1]["pass_text"], should_pass, act)

        p_abs = self._base()
        p_abs["units"][0]["shots"][2]["acting"]["林夏"]["response"] = "她非常愤怒"
        _check_veto(self, p_abs)

        p_at_ok = self._base()
        p_at_ok["ref_syntax"] = "at"
        p_at_ok["units"][0]["shots"][0]["composition"] += "，林夏（@C01林夏）居画右"
        _check_pass(self, p_at_ok)

        for real_c in ("她背靠着东墙", "推开北门", "阳光斜进南窗", "沿着东墙走", "老旧东墙"):
            self.assertIsNotNone(COMPASS.search(real_c), real_c)
        for safe_c in ("林南墙边", "西式雕花木门", "朝西服男子点头", "偏北美风格", "南法窗台", "东方美学", "西门吹雪"):
            self.assertIsNone(COMPASS.search(safe_c), safe_c)

        p_pnf = self._base(model="Seedance 2.0")
        p_pnf["assets"]["旧照比例"] = {"kind": "image", "lock": "手掌比例"}
        p_pnf["pairs"] = [["旧照", "旧照比例"]]
        _check_veto(self, p_pnf, "成对参考不全")


class CraftSummaryAndHardeningTests(unittest.TestCase):
    def test_single_structured_output_surface_clean(self):
        self.assertFalse(hasattr(sl, "VALID_PROMPT_STYLES"))
        self.assertNotIn("prompt_style", inspect.signature(serialize_shot).parameters)
        plan = _make_plan("neutral")
        units, rep = _check_pass(self, plan)
        self.assertIn("机位：", units[0]["video"])
        self.assertNotIn("prompt_style", rep["craft_summary"]["units"][0])
        self.assertNotIn("prompt_styles", rep["craft_summary"]["episode"])
        md = markdown(plan, units, rep)
        self.assertIn("| 单元 | 镜数 | 字数 | ASL | 景别数 | 焦段数 | 音效占比 | 景深开句 | 高频词（≥6次） | 观察参考 |", md)
        self.assertNotIn("| 风格模式 |", md)

    def test_craft_summary_homogenized_vs_diverse_2d_exemption_and_zero_penalty(self):
        p_hom = _make_plan("neutral")
        p_hom["seconds"] = p_hom["units"][0]["seconds"] = 9
        s0, s1, s2 = p_hom["units"][0]["shots"]
        s0.update(lens="50mm标准定焦，F2.0浅景深", size="中近景", light="浅景深柔化后景，暖灯照亮后视镜与剪断信用卡")
        s0["steps"][0].update(sfx="风铃轻响", action="林夏在桌前扶正后视镜与剪断信用卡，轻轻停在木桌旁")
        s1.update(lens="50mm标准定焦，F2.0浅景深", size="近景", light="极浅景深压暗墙角，暖灯照亮后视镜与剪断信用卡")
        s1["steps"][0].update(sfx="指尖触纸细响", action="手放上磨毛纸角，旁置后视镜与剪断信用卡")
        s2.update(
            lens="50mm标准定焦，F2.0浅景深", size="中近景", seconds=2, cut_on="尾音落定后半拍",
            light="中浅景深分离前后，暖灯擦过林夏侧颊、后视镜与剪断信用卡",
            steps=[
                {"until": 0.6, "action": "目光掠过后视镜与剪断信用卡", "sfx": "呼吸轻响"},
                {"until": 2.0, "action": "林夏稳住纸角，压低音量缓缓说：{speech}", "speech": ["C", "我回来了。"], "sfx": "纸角轻摩"},
            ],
        )
        s3 = dict(
            copy.deepcopy(s1), owns=[], continues=["C"], seconds=3, size="近景", cut="",
            purpose="定格后视镜与剪断信用卡的沉默余韵", composition="后视镜与剪断信用卡压在旧照边缘，磨毛纸角居左中部",
            focus="磨毛纸角与剪断信用卡", light="深景深带出后视镜与剪断信用卡的冷暖层次",
            out=copy.deepcopy(s2["out"]), steps=[{"until": 3.0, "action": "后视镜与剪断信用卡静卧桌心，旧照安静定格", "sfx": "时钟滴答"}],
            **{"in": copy.deepcopy(s2["out"])},
        )
        s3.pop("cut_on", None)
        p_hom["units"][0]["shots"] = [s0, s1, s2, s3]

        u_hom, r_hom = _check_pass(self, p_hom)
        self.assertEqual((r_hom["minimum"], r_hom["veto"], r_hom["revise"], r_hom["advisories"]), (100, [], [], []))
        u0 = r_hom["craft_summary"]["units"][0]
        self.assertEqual((u0["shots"], u0["asl"], u0["unique_sizes"], u0["focals"], u0["unique_focals"], u0["sfx_shots"], u0["sfx_ratio"], u0["dof_opener_shots"]), (4, 2.25, 2, ["50mm"], 1, 4, 1.0, 4))
        terms = [t["term"] for t in u0["top_repeated_terms"]]
        self.assertTrue("剪断信用卡" in terms and "后视镜" in terms and "剪断信用" not in terms and "视镜" not in terms, terms)
        obs_joined = " | ".join(u0["observations"])
        for req in ("光影景深开句占比 4/4", "全单元 4/4 镜均含音效", "单一焦段（50mm）"):
            self.assertIn(req, obs_joined)
        md_hom = markdown(p_hom, u_hom, r_hom)
        self.assertTrue("## 导演视听多样性体检（仅统计参考，不扣分）" in md_hom and "剪断信用卡(" in md_hom)

        _, r_div = _check_pass(self, *_load_nhw())
        self.assertEqual((r_div["craft_summary"]["episode"]["dof_opener_shots"], r_div["craft_summary"]["units"][0]["observations"], r_div["craft_summary"]["units"][1]["observations"], r_div["craft_summary"]["units"][1]["sfx_ratio"]), (0, [], [], 0.5))
        self.assertNotIn("木书", [t["term"] for t in r_div["craft_summary"]["units"][1]["top_repeated_terms"]])

        p_2d = _make_plan("neutral")
        p_2d["units"][0]["style"] = _STYLE_2D
        for sh in p_2d["units"][0]["shots"]:
            sh["lens"] = "标准视角赛璐珞平面构图"
            sh.pop("projection", None)
        u_2d, r_2d = _check_pass(self, p_2d, profile={"model": "neutral", "ratio": "9:16", "medium": "2d"}, ledger="| C01林夏.png |\n| P01旧照.png |\n| S01房间.png |\n")
        self.assertEqual((r_2d["craft_summary"]["units"][0]["focals"], r_2d["craft_summary"]["units"][0]["unique_focals"], r_2d["craft_summary"]["episode"]["non_optical"]), ([], 0, True))
        self.assertFalse(any("焦段" in o for o in r_2d["craft_summary"]["units"][0]["observations"]))
        md_2d = markdown(p_2d, u_2d, r_2d)
        self.assertTrue("| U-01 | 3 |" in md_2d and "| 3 | — |" in md_2d)

    def test_structured_zoom_non_optical_override_cut_punctuation_and_long_clause_speech(self):
        p_zoom = _make_plan("neutral")
        p_zoom["units"][0]["shots"][0].update(lens="24–70mm变焦，F2.8", cut_on="话音落定，")
        p_zoom["units"][0]["shots"][1].update(lens="70—200mm长焦变焦，F2.8", cut_on="门轴轻响，柔切至镜头3！")
        u_zm, r_zm = _check_pass(self, p_zoom)
        focals_zm = r_zm["craft_summary"]["units"][0]["focals"]
        self.assertTrue("24-70mm" in focals_zm and "70-200mm" in focals_zm and "70mm" not in focals_zm)
        self.assertIn("切点：话音落定，硬切镜头2。", u_zm[0]["shots"][0]["video"])
        self.assertNotIn("，，", u_zm[0]["shots"][0]["video"])
        self.assertIn("切点：门轴轻响，柔切至镜头3！", u_zm[0]["shots"][1]["video"])
        self.assertNotIn("！。", u_zm[0]["shots"][1]["video"])

        p_ovr = _make_plan("neutral")
        p_ovr["medium"] = "2d"
        u_ovr, r_ovr = _check_pass(self, p_ovr, profile={"model": "neutral", "ratio": "9:16", "medium": "photoreal"}, ledger="| C01林夏.png |\n| P01旧照.png |\n| S01房间.png |\n")
        self.assertFalse(r_ovr["craft_summary"]["episode"]["non_optical"])
        diag_md = markdown(p_ovr, u_ovr, r_ovr).split("## 导演视听多样性体检", 1)[1]
        self.assertIn("50mm", diag_md)
        self.assertNotIn("| 3 | — |", diag_md)

        p_long = _make_plan("neutral", with_audio=True)
        p_long["units"][0]["shots"][2]["steps"] = [{"until": 3.0, "action": "林夏指腹轻轻摩挲旧照磨毛的纸角与边线，眉心微拢却克制不出哭声，沙哑哽咽道：{speech}话音落下后眼睑微垂", "speech": ["C", "我回来了。"]}]
        sh2_lng = _check_pass(self, p_long)[0][0]["shots"][2]["video"]
        self.assertIn("沙哑哽咽道（参考音频1）：“我回来了。”话音落下后眼睑微垂", sh2_lng)
        self.assertNotIn("沙哑哽咽道，林夏", sh2_lng)

        p_multi = _make_plan("neutral", with_audio=True)
        p_multi["assets"]["陈伯"] = {"kind": "image", "file": "C02陈伯.png", "role": "管家", "lock": "花白短发，深灰中山装"}
        p_multi["voices"]["陈伯"] = "低沉男中音"
        p_multi["units"][0]["shots"][2]["offscreen"] = ["陈伯"]
        p_multi["units"][0]["shots"][2]["steps"] = [{"until": 3.0, "action": "林夏听见门外陈伯脚步声渐近又停在门廊深处，空气陷入长久沉默，沙哑哽咽道：{speech}", "speech": ["C", "我回来了。"]}]
        self.assertIn("沙哑哽咽道，林夏（参考音频1）：“我回来了。”", _check_pass(self, p_multi)[0][0]["shots"][2]["video"])

    def test_blocking_svg_template_and_standalone_svg_lint_cli(self):
        tpl = ROOT / "templates/BLOCKING_SVG_TEMPLATE.svg"
        self.assertTrue(tpl.is_file() and tpl.stat().st_size <= 15 * 1024)
        raw = tpl.read_text(encoding="utf-8-sig")
        self.assertIsNone(re.search(r"""(?:href|src)\s*=\s*["']\s*(?:https?:)?//|url\(\s*['"]?(?:https?:)?//""", raw, re.I))
        errs, warns, info = audit_svg(tpl)
        self.assertEqual((errs, warns, info["leaks"], info["overflows"], info["overlaps"]), ([], [], [], 0, 0))
        self.assertGreater(info["texts"], 5)

        root = ET.fromstring(raw)
        ns = {"s": "http://www.w3.org/2000/svg"}
        defs_el = root.find("s:defs", ns)
        ref_ids = set(re.findall(r"(?:url\(#|href=[\"']#)([A-Za-z0-9_-]+)", raw))
        self.assertEqual([el.attrib["id"] for el in defs_el.iter() if el.attrib.get("id") and el.attrib["id"] not in ref_ids], [])

        cone_half = {}
        for f in (24, 50, 85):
            m = re.search(r"L\s*([+-]?\d+(?:\.\d+)?)\s*([+-]?\d+(?:\.\d+)?)", defs_el.find(f"s:symbol[@id='cam-{f}']/s:path", ns).attrib["d"])
            cone_half[f] = math.degrees(math.atan2(abs(float(m.group(1))), abs(float(m.group(2)))))
            self.assertLessEqual(abs(2 * cone_half[f] - math.degrees(2 * math.atan(20.25 / (2 * f)))), 0.15)

        def _pose(href):
            t = root.find(f".//s:use[@href='{href}']", ns).attrib.get("transform", "")
            mt = re.search(r"translate\(\s*([+-]?[\d.]+)[,\s]+([+-]?[\d.]+)\s*\)", t)
            mr = re.search(r"rotate\(\s*([+-]?[\d.]+)\s*\)", t)
            return float(mt.group(1)), float(mt.group(2)), (float(mr.group(1)) if mr else 0.0)

        def _rel_angle(cx, cy, crot, tx, ty):
            return (math.degrees(math.atan2(tx - cx, -(ty - cy))) - crot + 180.0) % 360.0 - 180.0

        ax, ay, _ = _pose("#actor-a")
        bx, by, _ = _pose("#actor-b")
        c24, c50, c85 = _pose("#cam-24"), _pose("#cam-50"), _pose("#cam-85")
        win = root.find(".//s:rect[@fill='#1E3A5F']", ns)
        wx1, wx2 = float(win.attrib["x"]), float(win.attrib["x"]) + float(win.attrib["width"])

        for sx in (-15.0, 15.0):
            self.assertLess(abs(_rel_angle(*c24, bx + sx, by)), cone_half[24])
            self.assertLess(abs(_rel_angle(*c24, ax + sx, ay)), cone_half[24])
            self.assertLess(abs(_rel_angle(c24[0], c24[1] - 30.0, c24[2], bx + sx, by)), cone_half[24])
            self.assertLess(abs(_rel_angle(c24[0], c24[1] - 30.0, c24[2], ax + sx, ay)), cone_half[24])
        self.assertLess(abs(_rel_angle(*c50, bx, by + 12.0)), cone_half[50])
        self.assertLess(abs(_rel_angle(*c50, ax, ay)), cone_half[50])
        self.assertTrue(1.5 <= math.hypot(bx - c85[0], by - c85[1]) / 50.0 <= 2.6)
        lamp = root.find(".//s:circle[@fill='url(#light-warm)']", ns)
        lx, ly, lr = float(lamp.attrib["cx"]), float(lamp.attrib["cy"]), float(lamp.attrib["r"])
        self.assertLess(math.hypot(ax - lx, ay - ly), lr)
        self.assertGreater(math.hypot(bx - lx, by - ly), lr)
        for delta in (-cone_half[85], 0.0, cone_half[85]):
            rad = math.radians(c85[2] + delta)
            dx, dy = math.sin(rad), -math.cos(rad)
            self.assertTrue(dy < 0.0 and wx1 <= c85[0] + (-c85[1] / dy) * dx <= wx2)
        for tok in ("0–5.5s (5.5s)", "5.5–8.0s (2.5s)", "8.0–12.0s (4.0s)"):
            self.assertIn(tok, raw)

        rc_ok, d_ok, err = _run_lint_cli("--svg", tpl)
        self.assertEqual((rc_ok, d_ok["errors"], d_ok["review"], len(d_ok["svg_checks"])), (0, [], [], 1), err or d_ok)

    def test_svg_css_font_shorthand_comma_selectors_and_standalone_cli_errors(self):
        files = {
            "shorthand_overlap.svg": _svg(
                '<style>.big, .alt { font: 700 22px "Microsoft YaHei UI", sans-serif; }</style>'
                '<text x="20" y="60" class="alt">高危大字标题文本</text>'
                '<text x="120" y="62" style="font: 600 22px sans-serif">相邻大字碰撞</text>',
                vb="0 0 400 200",
            ),
            "leak.svg": _svg('<text x="20" y="40" font-size="14">角色 @C01林夏 hero.png</text>', vb="0 0 300 200"),
            "bad.svg": "<html><body>not svg</body></html>",
        }
        with _tmp_files(files) as d:
            e_sh, w_sh, info_sh = audit_svg(d / "shorthand_overlap.svg")
            self.assertTrue(e_sh == [] and info_sh["overlaps"] >= 1 and any("文字重叠" in w for w in w_sh))
            rc_w, d_w, _ = _run_lint_cli("--svg", d / "shorthand_overlap.svg")
            self.assertTrue(rc_w == 0 and any("文字重叠" in w for w in d_w["review"]))
            rc_l, d_l, _ = _run_lint_cli("--svg", d / "leak.svg")
            self.assertTrue(rc_l == 1 and any("泄漏" in e for e in d_l["errors"]))
            self.assertEqual(_run_lint_cli("--svg", d / "bad.svg")[0], 1)
            self.assertEqual(_run_script("sd20_lint.py").returncode, 2)


class Stage1P0HardeningTests(unittest.TestCase):
    """Regression suite for Stage 1 P0 deterministic fixes, platform limits, and parser hardening."""

    def test_p0_1_projection_landscape_portrait_and_explicit_sensor(self):
        base = {**PHOTO["units"][0]["shots"][0], "lens": "35mm广角定焦，F2.8"}

        def _proj(proj, ratio):
            rv = Review()
            return camera_check({**base, "projection": proj}, rv, ratio), rv.errors

        self.assertEqual(_proj({"gate_mm": 36, "points": [[0.4, 0.5, 2.0]]}, "9:16"), (32.27, []))
        for ratio in ("16:9", "2.39:1"):
            self.assertEqual(_proj({"gate_mm": 36, "points": [[0.9, 0.2, 2.0]]}, ratio), (54.43, []), ratio)
            _, errs = _proj({"gate_mm": 36, "points": [[1.4, 0.0, 2.0]]}, ratio)
            self.assertTrue(any("超出视锥" in e for e in errs), (ratio, errs))
        self.assertEqual(_proj({"sensor_w_mm": 24.89, "sensor_h_mm": 14.0, "points": [[0.5, 0.2, 2.0]]}, "16:9"), (39.15, []))

    def test_p0_2_speech_prose_focus_dedup_and_cut_transition_fixes(self):
        p, src = _load_nhw()
        p["beats"][1].update(quote="谁也别碰这表", line="谁也别碰这表")
        s0, s1 = p["units"][0]["shots"][0], p["units"][0]["shots"][1]
        s0["steps"][1] = {"action": "林夏抬头直视门廊深影反问，{speech}门廊暗影中寂静无声", "until": s0["seconds"], "speech": ["B02", "谁也别碰这表"]}
        s0.update(cut_on="抢话急促切入瞬间", focus="全程跟焦铜怀表与林夏冷定侧脸")
        s1["continues"] = []
        s1["steps"] = [s1["steps"][1]]
        u, _ = _check_pass(self, p, src.replace("天亮前，都说表没进屋。", "谁也别碰这表"))
        s1_vid = u[0]["shots"][0]["video"]
        for expected in (
            "林夏抬头直视门廊深影反问（参考音频1）：“谁也别碰这表”，门廊暗影中寂静无声",
            "切点：抢话急促切入瞬间，硬切镜头2。",
            "平稳缓跟半步至木柜台面落定，全程跟焦铜怀表与林夏冷定侧脸。",
        ):
            self.assertIn(expected, s1_vid)
        self.assertNotIn("反问，林夏", s1_vid)
        self.assertNotIn("焦点全程跟焦", s1_vid)
        self.assertEqual(_format_move_line("稳停", "跟焦紧锁主角背影"), "稳停，跟焦紧锁主角背影")

        p_sd = _make_plan("Seedance 2.0")
        p_sd["voices"]["林夏"] = "发紧微颤、带急促气声的年轻女声"
        p_sd["units"][0]["shots"][2]["steps"][1] = {"until": 2.2, "action": "林夏稳住纸角抬眼开口，{speech}窗外雨声轻落", "speech": ["C", "我回来了。"]}
        u_sd, _ = _check_pass(self, p_sd)
        s3_sd = u_sd[0]["shots"][2]["video"]
        self.assertIn("林夏稳住纸角抬眼开口（发紧微颤、带急促气声的年轻女声）：{我回来了。}窗外雨声轻落", s3_sd)
        self.assertNotIn("林夏发紧微颤", s3_sd)

    def test_p0_3_deepcopy_crosscut_medium_style_tail_and_unknown_key_whitelist(self):
        p_mut = copy.deepcopy(PHOTO)
        p_mut["units"][0]["shots"][2].pop("in")
        self.assertEqual(compile_board(p_mut, SOURCE_TEXT)[1]["repairs"], compile_board(p_mut, SOURCE_TEXT)[1]["repairs"])
        self.assertNotIn("in", p_mut["units"][0]["shots"][2])

        p_cc, src_cc = _load_nhw()
        p_cc["seconds"] = 16
        p_cc["beats"].append({"id": "B06", "scene": "S1", "quote": "门厅里只剩矮柜上静置的铜怀表。"})
        src_cc += "\n门厅里只剩矮柜上静置的铜怀表。\n"
        u3_shot = copy.deepcopy(p_cc["units"][0]["shots"][0])
        u3_shot.update(
            owns=["B06"], seconds=3, visible=["铜怀表", "怀表比例图"], screen={"铜怀表": "中"}, looks=[], faces=[],
            composition="铜怀表静置于画中门边矮柜台面", focus="静置矮柜台面的铜怀表",
            light="门外冷蓝雨光勾亮铜怀表表壳水珠，深处半掩书房门缝透出一线微光",
            steps=[{"action": "门厅矮柜上的铜怀表静置不动，雨珠沿表壳滑落", "until": 3}],
            **{"in": copy.deepcopy(p_cc["units"][0]["shots"][-1]["out"]), "out": copy.deepcopy(p_cc["units"][0]["shots"][-1]["out"])},
        )
        for k in ("acting", "cut_on", "projection"):
            u3_shot.pop(k, None)
        p_cc["units"].append({"id": "U-03", "scene": "S1", "seconds": 3, "transition": "切回门厅", "carry": [], "layout": p_cc["units"][0]["layout"], "style": p_cc["units"][0]["style"], "shots": [u3_shot]})
        _check_pass(self, p_cc, src_cc)

        p_rst = copy.deepcopy(p_cc)
        p_rst["units"][-1]["reset_scene"] = True
        p_rst["units"][-1]["shots"][0]["in"] = copy.deepcopy(p_rst["scenes"]["S1"]["opening"])
        p_rst["units"][-1]["shots"][0]["out"] = copy.deepcopy(p_rst["scenes"]["S1"]["opening"])
        _check_pass(self, p_rst, src_cc)

        for bad_m in ("2D", "photorealistic", "anime"):
            p_m, src_m = _load_nhw()
            p_m["medium"] = bad_m
            with self.assertRaises(ValueError):
                compile_board(p_m, src_m)

        tmpl_2d = _style_tmpl(frontmatter=False, env="")
        rv_2d = Review()
        out_2d = style_tail(tmpl_2d, {"style": {"风格": "2D动画", "灯光": "暖光", "色彩": "棕", "镜头": "分层", "皮肤": "", "表演": "眼神清晰"}, "技术与物理": "24fps动画", "音频": "中文对白"}, 8, "9:16", review=rv_2d, medium="2d")
        self.assertTrue(rv_2d.errors == [] and "皮肤：" not in out_2d)

        rv_mat = Review()
        out_mat = style_tail(tmpl_2d.replace("皮肤：[皮肤]。", "材质：[材质]。"), {"object_only": True, "style": {"风格": "2D空镜", "灯光": "暖光", "色彩": "棕", "镜头": "分层", "材质": "", "表演": ""}, "技术与物理": "24fps动画", "音频": "自然风声"}, 8, "9:16", review=rv_mat, medium="2d")
        self.assertTrue(rv_mat.errors == [] and "材质：" not in out_mat and "表演：" not in out_mat)

        p_typo, src_t = _load_nhw()
        p_typo["require_styles"] = True
        p_typo["units"][0]["objectOnly"] = True
        p_typo["units"][0]["shots"][0]["off_screen"] = ["陈伯"]
        p_typo["units"][0]["shots"][0]["steps"][0]["start"] = 0.0
        jv = " | ".join(_check_veto(self, p_typo, src=src_t)["veto"])
        for bad_k in ("require_styles", "objectOnly", "off_screen", "start"):
            self.assertIn(bad_k, jv)

    def test_p0_4_and_5_frontmatter_ledger_whitespace_paper_rate_and_unmeasured(self):
        p = _make_plan("Seedance 2.0")
        p["frontmatter"] = {k: "x" for k in ("doc_id", "stage", "status", "version", "last_updated", "upstream_sources", "downstream_targets", "canon_locks")}
        p["assets"]["林夏"]["file"] = "1.png"
        p["assets"]["旧照"]["file"] = "hero 02.png"
        p["units"][0].update(
            style={"风格": "实拍", "灯光": "暖光", "色彩": "棕", "镜头": "定焦", "皮肤": "哑光", "表演": "克制呼吸眼神"},
            技术与物理="24fps电影级运动，重力真实", 音频="中文普通话对白；安静底噪",
        )
        r_fl = _check_veto(
            self, p,
            profile={"model": "Seedance 2.0", "ratio": "9:16", "version": "v1", "sapi": False},
            template=_style_tmpl(version="v10", env=""),
            ledger="| 文件 |\n| C01.png |\n| hero 02.png |\n| S01房间.png |\n",
        )
        jv = " | ".join(r_fl["veto"])
        for needle in ("风格锁版本已改变", "文件未见于项目台账 1.png", "文件名不可含 @ 或空白"):
            self.assertIn(needle, jv)

        p_fast = copy.deepcopy(PHOTO)
        long_line = "这是一段长达四十五个字的极速独白台词测试看看在没有启用微软语音测速接口的情况下会不会直接硬阻断。"
        p_fast["beats"][2].update(quote=long_line, line=long_line)
        p_fast["units"][0]["shots"][2]["steps"] = [
            {"until": 2.5, "action": "林夏静立看照片"},
            {"until": 3.0, "action": "林夏稳住纸角", "speech": ["C", long_line], "delivery": "急声说"},
        ]
        _check_veto(self, p_fast, "纸面口播严重超窗", SOURCE_TEXT.replace("低声说：“我回来了。”", long_line), use_sapi=False)

        p_unm, src_unm = _load_nhw()
        with mock.patch.object(sl, "say_time", return_value=[
            {"status": "unmeasured", "raw": 0.0, "active": None, "reason": "non_verbal_punctuation"},
            {"status": "unmeasured", "raw": 0.0, "active": None, "reason": "missing_sapi_voice_zh"},
        ]):
            _, r_unm = _check_pass(self, p_unm, src_unm, use_sapi=True)
        self.assertEqual((r_unm["minimum"], r_unm["revise"]), (100, []))
        self.assertEqual(sum("SAPI 未实测" in a for a in r_unm["advisories"]), 2)

    def test_p0_6_platform_hard_limits_and_object_only_roundtrip(self):
        p_no_st, src_n = _load_nhw()
        p_no_st["require_style"] = False
        p_no_st["units"][0].pop("style")
        _check_veto(self, p_no_st, "缺少单元风格与声音声明", src_n)

        p_short = copy.deepcopy(PHOTO)
        p_short["seconds"] = 1.5
        p_short["units"][0].update(seconds=1.5, shots=[p_short["units"][0]["shots"][0]])
        s0 = p_short["units"][0]["shots"][0]
        s0.update(owns=["A", "B", "C"], seconds=1.5, steps=[{"until": 1.5, "action": "林夏拿起旧照", "speech": ["C", "我回来了。"], "changes": ["林夏", "旧照"]}])
        s0["out"]["旧照"] = "手中"
        _check_veto(self, p_short, "低于下限 2s")

        p_huge, src_h = _load_nhw()
        p_huge["units"][0]["layout"] += "\n- 冗余说明：" + "长" * 24500
        _check_veto(self, p_huge, "超过上限 25000 字符", src_h)

        p_13 = _make_plan("Seedance 2.0", with_audio=True)
        for kind, prefix, ext, n in (("image", "物", "png", 6), ("video", "视", "mp4", 3)):
            for i in range(n):
                nm = f"{prefix}{i}"
                p_13["assets"][nm] = {"kind": kind, "file": f"{kind[0].upper()}{i}.{ext}", "role": prefix, "lock": f"项{i}"}
                p_13["units"][0]["shots"][0]["visible"].append(nm)
        _check_veto(self, p_13, "参考总文件数 13 超出上限 12")

        p_obj = _make_plan("Seedance 2.0")
        p_obj["units"][0].update(object_only=True, style=re.sub(r"皮肤：[^。]+。表演：[^。]+。", "", _BASE_STYLE_LOCK))
        u_obj, r_obj = _check_pass(self, p_obj)
        self.assertIn("（纯器物/无人物单元）", u_obj[0]["operator"])
        self.assertEqual(audit(markdown(p_obj, u_obj, r_obj))["errors"], [])

    def test_p0_7_and_8_multiline_neg_and_svg_use_and_em_fontsize(self):
        multi_neg = _track_b(
            prefix='3:4 竖版 2×2 四视图角色设定卡，角落极小号格标："FACE FRONT / FACE SIDE / BODY FRONT / BACK"。',
            neg="负面清单：\n- 美颜磨皮\n- head\n- 文字",
        )
        joined_mn = " | ".join(cal.lint_track_b(multi_neg, style="photoreal", layout="headless")[0])
        self.assertTrue("bare head/face" in joined_mn and "bans all text" in joined_mn)

        se, sw, sinfo = _audit_svg_str(_svg(
            '<defs><g id="lbl"><text x="10" y="20" font-size="14">@C01泄漏 hero.png</text></g>'
            '<g id="cyc"><use href="#cyc"/></g></defs>'
            '<use href="#lbl" x="10" y="10"/><use href="#cyc" x="0" y="0"/>'
            '<style>.big { font-size: 2em; }</style>'
            '<text x="50" y="100" class="big">大号字重叠测试一</text>'
            '<text x="70" y="102" class="big">大号字重叠测试二</text>',
            vb="0 0 400 200",
        ), "use_em.svg")
        self.assertTrue(any("泄漏" in e for e in se) and "@C01泄漏" in sinfo["leaks"] and ".png" in "".join(sinfo["leaks"]))
        self.assertTrue(sinfo["overlaps"] >= 1 and any("文字重叠" in w for w in sw))


class Stage2P1HardeningTests(unittest.TestCase):
    """Comprehensive regression & edge-case tests for Stage 2 (P1) loosening & downstream parity toolchain."""

    def test_s2_1_no_face_onscreen_talking_and_cue_quote(self):
        for upd in (
            {"size": "大远景", "angle": "远距离平拍", "composition": "空旷木屋深处小小身影立于桌旁"},
            {"composition": "窗前剪影轮廓立于暗框右侧"},
            {"no_face_reason": "低头帽沿遮全脸"},
        ):
            p = copy.deepcopy(PHOTO)
            p["units"][0]["shots"][2].update(upd, faces=[])
            p["units"][0]["shots"][2].pop("acting", None)
            _check_pass(self, p)

        p_bad = copy.deepcopy(PHOTO)
        p_bad["units"][0]["shots"][2]["faces"] = []
        p_bad["units"][0]["shots"][2].pop("acting", None)
        _check_veto(self, p_bad, "主动视线缺微表演")

        p_cue = copy.deepcopy(PHOTO)
        p_cue["units"][0]["shots"][2]["acting"]["林夏"]["cue"] = "念出“我回来了。”落音瞬间"
        _check_pass(self, p_cue)
        p_cue["units"][0]["shots"][2]["acting"]["林夏"]["response"] = "轻声说出我回来了。并垂眼"
        _check_veto(self, p_cue, "不复述整句对白")

    def test_s2_2_camera_check_loosening_and_real_conflict_rejection(self):
        p = copy.deepcopy(PHOTO)
        p["units"][0]["shots"][0]["purpose"] = "揭证物"
        self.assertEqual(_check_pass(self, p)[1]["minimum"], 100)

        for mv in (
            "固定机位，镜内光学变焦急推近",
            "固定机位，急速光学推近变焦",
            "固定机位，急变焦推近至眼部",
            "固定机位，Crash Zoom 推近至眼部",
            "固定机位，镜内变焦瞬间急推进",
            "起幅固定机位等待半拍，见林夏伸手即刻缓慢跟拍至桌沿",
            "固定机位，窗外雨幕中路人黑影自画左横移掠过",
        ):
            p_m = copy.deepcopy(PHOTO)
            p_m["units"][0]["shots"][0]["move"] = mv
            _check_pass(self, p_m)

        p_c = copy.deepcopy(PHOTO)
        p_c["units"][0]["shots"][0]["move"] = "无抖动固定机位同时推近跟拍"
        _check_veto(self, p_c, "冲突")

    def test_s2_3_vertical_tilt_and_dynamic_screen_vector_expansion(self):
        for mv in ("由低到高随林夏起身平滑跟拍", "镜头贴绳索急降跟拍至地面"):
            p = copy.deepcopy(PHOTO)
            p["units"][0]["shots"][2].update(heights=[0.0, 1.65], move=mv)
            _check_pass(self, p)

        e_ok, w_ok, _, _ = audit_unit(*_sample_unit(action="①0至2.5秒林夏左肩撞上画右门框，旧照滚落至画右台阶边缘，目光先瞥向画左沈薇又急转望向画右陆承，林夏（参考音色）开口：{Hello world.}；②2.5至5.0秒林夏稳住呼吸。")[:2], strict_style=True)
        self.assertTrue(e_ok == [] and not any("动作栏含画面方位词" in w for w in w_ok), w_ok)

        _, w_st, _, _ = audit_unit(*_sample_unit(action="①0至2.5秒画右边缘旧照静置桌面，林夏（参考音色）开口：{Hello world.}；②2.5至5.0秒林夏垂眼停顿。")[:2], strict_style=True)
        self.assertTrue(any("动作栏含画面方位词" in w for w in w_st), w_st)

    def test_s2_4_continuity_center_shift_screen_end_looks_and_pic_clean(self):
        p_mid = copy.deepcopy(PHOTO)
        for i in (1, 2):
            p_mid["units"][0]["shots"][i]["screen"]["林夏"] = "中"
        _, r_mid = _check_pass(self, p_mid)
        self.assertEqual(r_mid["minimum"], 100)
        self.assertTrue(any("屏位由「右」移至「中」" in a for a in r_mid["advisories"]), r_mid["advisories"])

        p_flip = copy.deepcopy(PHOTO)
        p_flip["units"][0]["shots"][1]["screen"]["林夏"] = "左"
        _check_veto(self, p_flip, "屏位翻转缺移动依据")

        p_lk = copy.deepcopy(PHOTO)
        p_lk["units"][0]["shots"][0].update(screen={"林夏": "左", "旧照": "中"}, screen_end={"林夏": "右", "旧照": "中"}, moved=["林夏"], looks=[["林夏", "旧照", "左"]])
        p_lk["units"][0]["shots"][1]["screen"]["林夏"] = "右"
        _check_pass(self, p_lk)

        p_pic = copy.deepcopy(PHOTO)
        p_pic["assets"].update(陈伯={"kind": "image", "lock": "白发老人"}, 手机={"kind": "image", "lock": "黑色直板手机"})
        p_pic["units"][0]["shots"][0]["steps"][0]["action"] = "林夏走到桌边停住，望向陈伯方向，指尖轻触陈伯亲笔字迹纸边"
        _check_pass(self, p_pic)
        p_pic["units"][0]["shots"][0]["steps"][0]["action"] = "林夏走到桌边停住，左手拿起桌上的手机按亮屏幕"
        _check_veto(self, p_pic, "未登记可见或画外资产 手机")

    def test_s2_5_poetic_2d_email_oneshot_extra_scenes_craft_and_cross_scene(self):
        p = copy.deepcopy(PHOTO)
        for k in ("conflict", "turn"):
            p["scenes"]["1-1"].pop(k)
        p["scenes"]["1-1"].update(mood="潮湿寂静的深夜归乡余韵", sensory_contrast="暖黄台灯与窗外冷蓝夜雨对照")
        u_p, r_p = _check_pass(self, p)
        self.assertIn("潮湿寂静的深夜归乡余韵", markdown(p, u_p, r_p))
        p_empty = copy.deepcopy(p)
        p_empty["scenes"]["1-1"]["where"] = ""
        _check_veto(self, p_empty, "where")

        p_2d = copy.deepcopy(PHOTO)
        p_2d["medium"] = "2d"
        for sh in p_2d["units"][0]["shots"]:
            sh["lens"] = ""
        self.assertNotIn("机位：，", _check_pass(self, p_2d)[0][0]["video"])

        p_em = copy.deepcopy(PHOTO)
        p_em["units"][0]["shots"][0]["angle"] = "桌前平视直面"
        p_em["units"][0]["shots"][0]["steps"][0]["action"] = "林夏走到桌边停住，低头看旧照背面手写邮箱 info@studio.cn 并伸手触碰"
        self.assertIn("info@studio.cn", _check_pass(self, p_em)[0][0]["video"])

        p_one = copy.deepcopy(PHOTO)
        p_one["seconds"] = 9
        p_one["assets"]["外廊"] = {"kind": "image", "lock": "夜色窄木廊道"}
        p_one["scenes"]["1-2"] = {"where": "夜内，外廊", "look": "冷蓝廊灯", "asset": "外廊", "opening": {"林夏": "廊口"}}
        p_one["beats"] = [{"id": "A", "scene": "1-1", "quote": "林夏走到桌边"}]
        sh0 = {**copy.deepcopy(p_one["units"][0]["shots"][0]), "seconds": 9, "cut": ""}
        sh0["steps"][0]["until"] = 9
        p_one["units"][0].update(seconds=9, shots=[sh0], extra_scenes=["1-2"])
        u_one = _check_pass(self, p_one)[0][0]["video"]
        self.assertTrue("单镜头连续拍摄（one-shot，全程无剪辑）。" in u_one and "外廊" in u_one)
        p_one["units"][0]["one_shot"] = False
        self.assertNotIn("one-shot", _check_pass(self, p_one)[0][0]["video"])

        p_verb = copy.deepcopy(PHOTO)
        p_verb["units"][0]["shots"][2]["steps"][1].update(action="林夏声音响彻空屋", delivery="轻声说")
        self.assertIn("林夏声音响彻空屋，林夏轻声说：“我回来了。”", _check_pass(self, p_verb)[0][0]["video"])

        p_cs = copy.deepcopy(PHOTO)
        p_cs["seconds"] = 10
        p_cs["assets"]["客厅"] = {"kind": "image", "lock": "夜色客厅"}
        p_cs["scenes"]["1-2"] = {"where": "夜内，客厅", "look": "冷蓝夜光", "asset": "客厅", "opening": {"林夏": "门廊内", "旧照": "完好平放茶几"}}
        p_cs["beats"].append({"id": "D", "scene": "1-2", "quote": "她站在桌边"})
        p_cs["units"].append({
            "id": "U-02", "scene": "1-2", "seconds": 3, "transition": "夜深切至客厅",
            "layout": "（以主视角面对夜内客厅为统一舞台）：\n- 布局与人物：客厅茶几居中，林夏立于画右。\n- 动作与构图边界：林夏停立茶几旁望向桌面。",
            "shots": [{
                "owns": ["D"], "seconds": 3, "visible": ["林夏", "旧照"], "axis": "茶几朝门", "screen": {"林夏": "右"},
                "size": "中景", "angle": "茶几侧平拍", "lens": "50mm标准定焦，F2.8浅景深",
                "composition": "林夏居画右面朝茶几，旧照平放左下茶几面", "center": [55, 50], "heights": [0.8, 1.65],
                "move": "固定机位", "focus": "林夏侧脸", "reason": "展现换场后新空间", "purpose": "交代旧照重现茶几",
                "light": "窗外冷月光斜照桌面", "in": {"林夏": "门廊内", "旧照": "完好平放茶几"},
                "out": {"林夏": "茶几旁", "旧照": "完好平放茶几"},
                "steps": [{"until": 3, "action": "林夏走到茶几旁停住低头端详旧照", "changes": ["林夏"]}],
                "cut": "", "faces": ["林夏"], "acting": {"林夏": {"cue": "看见茶几旧照瞬间", "response": "呼吸微滞，右肩一沉"}},
            }],
        })
        _, r_cs = _check_pass(self, p_cs, SOURCE_TEXT + "\n她站在桌边\n")
        self.assertTrue(r_cs["minimum"] == 100 and any("跨场同名状态键" in a and "旧照" in a for a in r_cs["advisories"]))

        p_obs = copy.deepcopy(PHOTO)
        p_obs["seconds"] = 8
        p_obs["beats"] = [{"id": f"B{i}", "scene": "1-1", "quote": "林夏走到桌边"} for i in range(1, 5)]
        sh_tpl = copy.deepcopy(p_obs["units"][0]["shots"][0])
        sh_tpl.update(
            seconds=2, size="中景", lens="50mm标准定焦，F2.0浅景深", light="浅景深虚化背景，台灯从左侧照亮纸边",
            steps=[{"until": 2, "action": "林夏走到桌边停住望向旧照", "changes": ["林夏"], "sfx": "脚步声停"}],
            **{"in": {"林夏": "桌外一步", "旧照": "桌面平放"}, "out": {"林夏": "桌外一步", "旧照": "桌面平放"}},
        )
        p_obs["units"][0].update(
            seconds=8,
            shots=[{**copy.deepcopy(sh_tpl), "owns": [f"B{i}"], "cut": "" if i == 4 else "接下镜"} for i in range(1, 5)],
            layout=p_obs["units"][0]["layout"] + "\n- 详述：" + "木桌与旧照静静相映。" * 360,
        )
        _, r_obs = compile_board(p_obs, "林夏走到桌边\n")
        self.assertGreaterEqual(len(r_obs["craft_summary"]["units"][0]["observations"]), 4)

    def test_s2_6_fast_pace_sapi_and_unsupported_language_probe(self):
        en_line = "Do not pretend you forgot what happened at the board meeting last month!"
        zh_line = "你别以为我不知道你上个月在董事会上干了什么好事！"
        if sys.platform != "win32":
            with self.assertRaisesRegex(RuntimeError, "仅支持 Windows"):
                run_speech_probe([en_line])
            return
        res_probe = run_speech_probe([en_line, {"text": en_line, "pace": "fast"}, "こんにちは、今日はいい天気ですね。", "안녕하세요, 반갑습니다.", "Voilà où était passé l'été dernier.", zh_line, {"text": zh_line, "pace": "fast"}])
        self.assertTrue(res_probe[0]["status"] == "ok" and res_probe[1]["status"] == "ok" and res_probe[1]["active"] < res_probe[0]["active"] * 0.88, res_probe[:2])
        for idx in (2, 3, 4):
            self.assertEqual((res_probe[idx]["status"], res_probe[idx]["reason"]), ("unmeasured", "unsupported_lang"))
        if res_probe[5]["status"] == "ok":
            self.assertTrue(res_probe[6]["status"] == "ok" and res_probe[6]["active"] < res_probe[5]["active"] * 0.88, res_probe[5:7])
        else:
            self.assertEqual((res_probe[5]["status"], res_probe[5]["reason"]), ("unmeasured", "missing_sapi_voice_zh"))

        win = round(res_probe[1]["active"] + (res_probe[0]["active"] - res_probe[1]["active"]) * 0.55, 1)
        p_norm = copy.deepcopy(PHOTO)
        p_norm["seconds"] = round(4.0 + win, 1)
        p_norm["beats"][2].update(quote=en_line, line=en_line)
        p_norm["units"][0]["seconds"] = round(4.0 + win, 1)
        p_norm["units"][0]["shots"][2].update(seconds=win, steps=[{"until": win, "action": "林夏抬头连珠炮质问", "speech": ["C", en_line], "delivery": "语速飞快质问"}])
        src_fast = SOURCE_TEXT.replace("低声说：“我回来了。”", en_line)
        _check_veto(self, p_norm, "SAPI 净发声超窗", src_fast, use_sapi=True)

        p_norm["units"][0]["shots"][2]["steps"][0]["pace"] = "fast"
        _, r_fast = _check_pass(self, p_norm, src_fast, use_sapi=True)
        self.assertTrue(any("启用 fast 快语速" in a for a in r_fast["advisories"]), r_fast["advisories"])

    def test_s2_7_sd20_lint_soft_downgrades_and_perf_len_advisory(self):
        e_bp, w_bp, _, _ = audit_unit(*_sample_unit(action="①0至2.5秒林夏站在门前仿佛故意摆拍片刻，林夏（参考音色）开口：{Hello world.}；②2.5至5.0秒林夏收手。")[:2], strict_style=True)
        self.assertTrue(e_bp == [] and not any("元语言" in w for w in w_bp), w_bp)

        e_k, w_k, _, _ = audit_unit(*_sample_unit(light="后景书架柔和虚焦；5800K冷白窗光掠过桌面")[:2], strict_style=True)
        self.assertTrue(e_k == [] and any("单镜背景与光影含色温刻度" in w and "软提示" in w for w in w_k), w_k)

        long_perf = "本集林夏从惊惶走向冷冽决绝，先在第一镜死死捂嘴压住呼吸，接着在第二镜发现秘密后嘴角微颤，最后在第三镜彻底爆发眼神如刀般逼退对手，全程张力拉满。"
        p_sd = _make_plan("Seedance 2.0", dialogue_rule="仅林夏开口")
        p_sd["units"][0]["style"] = p_sd["units"][0]["style"].replace("克制眼神停顿与自然呼吸微变，情绪不外放。", long_perf)
        p_nhw, src_nhw = _load_nhw()
        p_nhw["units"][0]["style"] = p_nhw["units"][0]["style"].replace("以精准视线停顿、克制呼吸与细微肩颌受力承载内在警觉，收放真实。", long_perf)
        for plan, src in ((p_sd, SOURCE_TEXT), (p_nhw, src_nhw)):
            _, rep = _check_pass(self, plan, src)
            self.assertTrue(rep["minimum"] == 100 and any("尾段表演字段偏长" in a for a in rep["advisories"]), rep["advisories"])

    def test_s2_8_character_asset_lint_calibrations(self):
        base_a = (
            "3:4 竖版单人定妆艺术照，平视近正面，取景从完整发顶到上胸，肩背挺直，双眼自然睁开，目光沉静。"
            "28岁女性，椭圆脸，黑色齐肩直发偏左分，深灰西装外套配白衬衫。中浅灰无缝棚，宽柔侧前光，"
            "无夸张戏剧光与无电影感打光，哑光皮肤质感，无油光，皮肤通透。单人单幅无字。"
        )
        self.assertEqual(cal.lint_track_a(base_a), ([], []))
        e_pos, w_pos = cal.lint_track_a(base_a.replace("无夸张戏剧光与无电影感打光", "电影感质感"))
        self.assertTrue(e_pos == [] and any("电影感" in w for w in w_pos), w_pos)

        sty_a = _TRACK_A_2D.replace("发丝分组清晰", "避免真实毛孔刻画")
        self.assertEqual(cal.lint_track_a(sty_a, style="stylized")[0], [])

        s3d_b = (
            "2×2 四视图，3:4 竖版。\n- 格 1（左上）：正面。\n- 格 2（右上）：放松自然正侧面。\n"
            "- 格 3（左下）：下巴下方裁切，头部移出画面之外，空手，保持真实身材比例，留白自然。\n"
            "- 格 4（右下）：全身背面，各自独立缩放。\n3D 动画角色设定质感，光滑材质。\n避免：廉价3D渲染，美颜磨皮"
        )
        e_s3d, w_s3d = cal.lint_track_b(s3d_b, style="stylized3d", layout="headless")
        self.assertTrue(e_s3d == [] and any("conflicting non-photoreal terms" in w and "廉价3d渲染" in w for w in w_s3d), (e_s3d, w_s3d))
        self.assertEqual(cal.lint_track_b(s3d_b.replace("移出画面之外", "移出画外"), style="stylized3d", layout="headless")[0], [])

        en_a = "3:4 vertical portrait studio photo, eye-level near-front framing from crown to upper chest, 28-year-old man in charcoal wool jacket, neutral gray seamless backdrop, soft key light, matte skin texture, natural subtle pores, no gloss, single person, no text."
        e_ea, w_ea = cal.lint_track_a(en_a, style="photoreal")
        self.assertTrue(e_ea == [] and any("hair structure" in w for w in w_ea), w_ea)

        en_b = "3:4 vertical 2x2 character turnaround sheet.\n- Panel 1 (top-left): front face.\n- Panel 2 (top-right): relaxed true side profile.\n- Panel 3 (bottom-left): cut below the chin, head outside the frame, empty hands, preserve true proportions, natural margins.\n- Panel 4 (bottom-right): full body back view, independent scale.\nMatte skin texture with subtle pores on neutral gray backdrop."
        e_eb, w_eb = cal.lint_track_b(en_b, style="photoreal", layout="headless")
        self.assertTrue(e_eb == [] and any("specular rolloff" in w for w in w_eb), w_eb)

    def test_s2_9_html_parity_and_cli_verify_html(self):
        p, src = _load_nhw()
        prompts = [u["video"] for u in _check_pass(self, p, src)[0]]
        good_html = "<!doctype html><html><body>" + "".join(f'<pre class="prompt-block">{html.escape(pr)}</pre>' for pr in prompts) + "</body></html>"
        tampered = good_html.replace("铜怀表", "银怀表", 1)

        self.assertEqual(html_parity_check(prompts, good_html)[0], [])
        self.assertTrue(any("首处差异" in e for e in html_parity_check(prompts, tampered)[0]))
        for bad_tag in (
            '<img srcset="https://cdn.example.com/a.png 2x">',
            '<object data="https://cdn.example.com/x.svg"></object>',
            '<embed src="//cdn.example.com/x.swf">',
            '<style>.a{background:url( https://cdn.example.com/bg.png )}</style>',
        ):
            self.assertTrue(any("外网资源" in e for e in html_parity_check(prompts, good_html.replace("</body>", bad_tag + "</body>"))[0]), bad_tag)
        self.assertTrue(any("未替换模板占位符" in e for e in html_parity_check(prompts, good_html.replace("</body>", "<h1>{PROJECT_TITLE}</h1></body>"))[0]))

        with _tmp_files({"ok.html": good_html, "bad.html": tampered}) as d:
            nhw_args = ("shotlist.py", ROOT / "evals/neutral_happywan_sample.json", "--source", ROOT / "evals/neutral_happywan_sample.txt")
            self.assertEqual(_run_script(*nhw_args, "--verify-html", d / "ok.html").returncode, 0)
            r_bad = _run_script(*nhw_args, "--verify-html", d / "bad.html")
            self.assertTrue(r_bad.returncode == 1 and "HTML 复制区与 Markdown 正文不一致" in r_bad.stdout)

    def test_s2_10_sd26_omni_reference_linter_and_rejections(self):
        sample_26 = ROOT / "evals/sample_sd26_prompts.md"
        sd26_md = read(sample_26)
        res_26 = audit_sd26(sd26_md, is_html=False)
        self.assertEqual((res_26["errors"], res_26["review"], res_26["units"]), ([], [], 2), res_26)

        blks_26 = re.findall(r"```text\n(.*?)\n```", sd26_md, re.S)
        wrapped = "<!DOCTYPE html><html><body>" + "".join(f'<pre class="prompt-block">{html.escape(b, quote=False)}</pre>' for b in blks_26) + "</body></html>"
        res_26_h = audit_sd26(wrapped, is_html=True)
        self.assertEqual((res_26_h["errors"], res_26_h["review"], res_26_h["units"]), ([], [], 2), res_26_h)
        self.assertEqual(_run_lint_cli("--mode", "sd26", sample_26)[0], 0)

        one_blk = (
            "[参考主权声明]\n@Image1 为主角外貌与服饰唯一参考；@Audio1 为主角音色参考。\n\n"
            "[视觉锁定]\n35mm写实胶片电影质感，暖黄台灯自然照亮木桌，24fps实拍。\n\n"
            "[单镜时间轴]\n[0-10s] 35mm固定中景，主角走到木桌前轻声开口：{我回来了。}（脚步轻响）\n\n"
            "[全局声场与防脏字]\n中文普通话对白清晰；安静室内底噪。无背景配乐。无字幕无水印。\n10秒。16:9。"
        )
        res_one = audit_sd26(_fenced(one_blk), script=">`我回来了。`\n", page=f'<div class="prompt-block">{html.escape(one_blk)}</div>', variant="flash")
        self.assertEqual((res_one["errors"], res_one["shots"], res_one["seconds"]), ([], 1, 10.0), res_one)

        for bad_tok in ("first_frame", "首尾帧", "视频编辑", "前向延长", "Seedance 2.5", "@img1", "@audio1"):
            self.assertTrue(any("全模态参考范围" in e for e in audit_sd26(_fenced(f"{one_blk}\n{bad_tok}"))["errors"]), bad_tok)
        self.assertTrue(any("Seedance 2.0 专用语法" in e for e in audit_sd26(_fenced(one_blk.replace("[视觉锁定]", "[视觉锁定]\n⚠️空间布局\n机位：50mm")))["errors"]))
        self.assertTrue(any("[下单元继承末态]" in e for e in audit_sd26(_fenced(f"{one_blk}\n[下单元继承末态]\n主角站桌旁"))["errors"]))
        many_imgs = " ".join(f"@图片{i}" for i in range(1, 12))
        self.assertTrue(any("超出 flash 上限 10" in e for e in audit_sd26(_fenced(one_blk.replace("@Image1", many_imgs)), variant="flash")["errors"]))
        self.assertTrue(any("4–30s 整数规范" in e for e in audit_sd26(_fenced(one_blk.replace("[0-10s]", "[0-35s]").replace("10秒。", "35秒。")))["errors"]))

    def test_s2_11_svg_plan_and_md_cross_check(self):
        p, _ = _load_nhw()
        files = {
            "plan.json": json.dumps(p, ensure_ascii=False),
            "ok.svg": _svg('<text x="20" y="30" font-size="16">U-01 空间调度 · 9s·2镜</text><text x="20" y="80" font-size="14">S01 主机位</text><text x="20" y="120" font-size="14">S02 收尾近景</text>'),
            "bad_u.svg": _svg('<text x="20" y="30" font-size="16">U-99 调度</text>'),
            "bad_s.svg": _svg('<text x="20" y="30" font-size="16">U-01 · 15s·5镜</text><text x="20" y="80" font-size="14">S09 越界镜</text>'),
        }
        with _tmp_files(files) as d:
            se, _, sinfo = audit_svg(d / "ok.svg")
            self.assertTrue(se == [] and cross_check_svg(sinfo, plan=p) == [])
            self.assertTrue(any("U-99" in e for e in cross_check_svg(audit_svg(d / "bad_u.svg")[2], plan=p)))
            ce_s = cross_check_svg(audit_svg(d / "bad_s.svg")[2], plan=p)
            self.assertTrue(any("S09" in e for e in ce_s) and any("15s·5镜" in e for e in ce_s), ce_s)
            self.assertEqual(_run_lint_cli("--svg", d / "bad_s.svg", "--plan", d / "plan.json")[0], 1)

    def test_s2_12_markdown_appendices_isolated_and_sd20_audit_clean(self):
        p_n, src_n = _load_nhw()
        u_n, r_n = _check_pass(self, p_n, src_n)
        md_n = markdown(p_n, u_n, r_n)
        self.assertTrue("## 资产-镜头反向依赖表" in md_n and "## 跨集末态交接单" in md_n and "U-01-S01" in md_n.split("## 资产-镜头反向依赖表", 1)[1])
        for u in u_n:
            self.assertTrue("资产-镜头反向依赖表" not in u["video"] and "跨集末态交接单" not in u["video"])

        p_s = _make_plan("Seedance 2.0", dialogue_rule="仅林夏开口")
        u_s, r_s = _check_pass(self, p_s)
        md_s = markdown(p_s, u_s, r_s)
        self.assertTrue("## 资产-镜头反向依赖表" in md_s and "## 跨集末态交接单" in md_s)
        aud = audit(md_s)
        self.assertEqual((aud["errors"], aud["review"]), ([], []), aud)

    def test_wave3_golden_samples_sd20_dof_sd26_char_examples_and_evals(self):
        self.assertTrue((ROOT / "references/ACTING_CRAFT.md").is_file() and (ROOT / "references/ACTING_LEXICON.md").is_file())
        for removed in ("SCENE_ACTING_CRAFT.md", "MICRO_BEATS.md", "ACTING_QUICK_REFERENCE.md"):
            self.assertFalse((ROOT / "references" / removed).exists())

        _, tpl_css, tpl_js = _template_css_js()
        nhw_args = ("shotlist.py", ROOT / "evals/neutral_happywan_sample.json", "--source", ROOT / "evals/neutral_happywan_sample.txt")
        with _tmp_files() as td:
            nhw_html_path = td / "nhw.html"
            self.assertEqual(_run_script(*nhw_args, "--html-out", nhw_html_path).returncode, 0)
            nhw_html = read(nhw_html_path)
            self.assertEqual(re.search(r"<style>\s*(.*?)\s*</style>", nhw_html, re.S).group(1).strip().replace("\r\n", "\n"), tpl_css)
            self.assertEqual(re.search(r"<script>\s*(.*?)\s*</script>", nhw_html, re.S).group(1).strip().replace("\r\n", "\n"), tpl_js)
            h_errs, nhw_prompts = html_parity_check(None, nhw_html)
            self.assertTrue(h_errs == [] and len(nhw_prompts) >= 2 and all("POST_NODES" not in pr for pr in nhw_prompts))

            cli_nhw = _run_script(*nhw_args, "--verify-html", nhw_html_path)
            self.assertEqual(cli_nhw.returncode, 0, cli_nhw.stdout + cli_nhw.stderr)
            nhw_rep = json.loads(cli_nhw.stdout)
            self.assertEqual((nhw_rep["pass_text"], nhw_rep["minimum"], nhw_rep["veto"], nhw_rep["revise"]), (True, 100, [], []))

        sd20_prompts = [b for b in re.findall(r"```text\n(.*?)\n```", read(ROOT / "evals/sample_sd20_prompts.md"), re.S) if not b.startswith("【Unit ")]
        self.assertEqual(len(sd20_prompts), 2)
        light_lines = [ln.split("背景与光影：", 1)[1].strip() for pr in sd20_prompts for ln in pr.splitlines() if ln.startswith("背景与光影：")]
        self.assertTrue(len(light_lines) == 5 and not [ln for ln in light_lines if DOF_OPENER_RE.match(ln)])
        for pr in sd20_prompts:
            self.assertEqual(audit_unit("", pr, strict_style=True, medium="photoreal")[:2], ([], []))

        rc26, d26, _ = _run_lint_cli("--mode", "sd26", ROOT / "evals/sample_sd26_prompts.md")
        self.assertEqual((rc26, d26["errors"], d26["review"]), (0, [], []), d26)

        evals_raw = read(ROOT / "evals/evals.json")
        items = json.loads(evals_raw)["evals"]
        ids = {it["id"] for it in items}
        self.assertTrue(len(items) == 17 and len(ids) == 17, (len(items), sorted(ids)))
        self.assertTrue({22, 23, 24, 25}.issubset(ids))
        for bid in (22, 23, 24, 25):
            ev = next(it for it in items if it["id"] == bid)
            self.assertTrue(ev["prompt"].strip() and ev["expected_output"].strip() and len(ev["expectations"]) >= 3)
        self.assertIn("## 协作节奏与确认边界", read(ROOT / "SKILL.md"))
        self.assertIn("独立单资产请求", read(ROOT / "references/PROMPT_TEMPLATE_ASSET_EXPANSION.md"))
        self.assertNotIn("平台提问", json.dumps(next(it for it in items if it["id"] == 2), ensure_ascii=False))
        self.assertIn("Omni Reference", next(it for it in items if it["id"] == 14)["expected_output"])
        for bad_ref in ("CAMERA_EMOTION", "MICRO_BEATS", "SCENE_ACTING_CRAFT", "ACTING_QUICK_REFERENCE", "SEEDANCE_25"):
            self.assertNotIn(bad_ref, evals_raw)


class RefactorEquivalenceTests(unittest.TestCase):
    """Targeted boundary and adversarial tests for shared primitives unified during deep refactoring."""

    def test_shared_classify_sapi_margin_boundaries(self):
        for win, act, pace, expected in (
            ("2.0", "2.001", "normal", "overrun"), ("2.0", "2.0", "normal", "tight_02"),
            ("2.0", "1.801", "normal", "tight_02"), ("2.5", "2.001", "normal", "tight_soft"),
            ("2.5", "2.0", "normal", "ok"), ("2.0", "1.66", "normal", "tight_soft"),
            ("2.0", "1.65", "normal", "ok"), ("2.5", "2.1", "fast", "fast"),
            ("2.0", "2.1", "fast", "overrun"),
        ):
            self.assertEqual(classify_sapi_margin(Decimal(win), Decimal(act), pace=pace)[0], expected)

    def test_shared_check_ref_caps_across_three_platforms(self):
        self.assertEqual(check_ref_caps([9, 3, 0], (9, 3, 3), 12, compact_slot_msg=True), [])
        self.assertIn("音频参考缺少图像或视频输入", check_ref_caps([0, 0, 1], (9, 3, 3), 12, compact_slot_msg=True))
        sd20_over = check_ref_caps([10, 3, 0], (9, 3, 3), 12, compact_slot_msg=True)
        self.assertTrue(any("参考槽超限" in e for e in sd20_over) and any("参考总文件数 13 超出上限 12" in e for e in sd20_over))
        self.assertEqual(check_ref_caps([51, 0, 0], (50, 10, 10), 70), ["图片参考数 51 超出上限 50"])
        sd26_flash = check_ref_caps([11, 5, 5], (10, 5, 5), 20, prefix="U-01 ", variant="flash", require_visual_for_audio=False)
        self.assertTrue("U-01 图片参考数 11 超出 flash 上限 10" in sd26_flash and "U-01 全模态参考总数 21 超出 flash 上限 20" in sd26_flash)

    def test_shared_check_style_policy_sd20_vs_neutral(self):
        good_tail = "风格：真人实拍电影质感。灯光：晨光柔和衰减。色彩：暖灰作底。镜头：定焦光学。皮肤：自然哑光真实肤质。表演：克制眼神停顿。技术与物理：24fps电影级实拍运动。\n音频：清晰中文对白；室内底噪。音乐：无配乐。"
        self.assertEqual(check_style_policy(good_tail, mode="sd20", fps="24fps", no_music=True), ([], []))
        self.assertEqual(check_style_policy(good_tail, mode="neutral", fps="24fps", no_music=True), ([], []))
        self.assertTrue(any("配乐策略与音乐字段冲突" in e for e in check_style_policy(good_tail, mode="neutral", fps="24fps", no_music=False)[0]))
        self.assertTrue(any("冲突禁词" in e for e in check_style_policy(good_tail.replace("质感。", "质感；禁3D渲染。"), medium="stylized3d", mode="neutral", fps="24fps", no_music=True)[0]))

    def test_shared_scan_shot_common_sd20_and_neutral_parity(self):
        nhw_hits = scan_shot_common("清晨冷光，无明显白雾", ["林夏立于画左桌旁"], "承接上镜，于6秒死死盯着门外", Decimal("0"), Decimal("4"), is_first=True, neutral=True)
        self.assertEqual([k for k, _, _ in nhw_hits], ["pink_light", "screen_side", "shot1_prev", "stiff", "time_pt"])
        self.assertEqual(scan_shot_common("清晨冷光自然衰减", ["林夏自画左大步迈入"], "承接上镜，停2秒后呼吸放缓", Decimal("2"), Decimal("5"), is_first=False, neutral=False), [])

    def test_cross_audit_bug_regressions(self):
        self.assertEqual(cal.extract_prompt_blocks("```c++\r\nint x = 1;\r\n```\r\n普通说明正文\r\n```text\r\n3:4 竖版单人定妆照正文\r\n```\r\n"), ["3:4 竖版单人定妆照正文"])

        tb_3d = "3:4 2×2\nPANEL 1: front\nPANEL 2: natural relaxed side profile\nPANEL 3: empty hands, cropped at the neck, out of frame, uniformly scaled, margins\nPANEL 4: back, independent display scale\n  AVOID: cheap 3D render, subtle pores\n"
        e3d, w3d = cal.lint_track_b(tb_3d, style="stylized3d", layout="headless")
        self.assertTrue(e3d == [] and any("3d render" in w.lower() for w in w3d) and not any("photoreal skin/pore" in w for w in w3d), (e3d, w3d))

        p_rp = _make_plan("neutral")
        s0 = p_rp["units"][0]["shots"][0]
        s0["composition"] += "，高级感纹饰"
        s0["focus"] += "，高级感纹饰"
        s0["read_point"] = "  高级感纹饰  "
        _, r_rp = compile_board(p_rp, SOURCE_TEXT)
        self.assertEqual((sum("高级感纹饰" in x for x in r_rp["repairs"]), sum(x.endswith("行为 高级感纹饰（−3）") for x in r_rp["revise"])), (1, 1))

        op_dup, vid_dup, _ = _sample_unit()
        e_dup, _, _, _ = audit_unit(op_dup, vid_dup.replace("机位：", "机位：\n机位：", 1), strict_style=True)
        self.assertTrue(any("四字段缺失、重复或乱序" in e for e in e_dup), e_dup)
        self.assertEqual(_run_script("character_asset_lint.py", "--mode", "batch", "--json", "-", input_text="   \n").returncode, 1)

    def test_parse_speech_norm_strict_validation(self):
        self.assertEqual(parse_speech_norm({"90": "九十"}), [("90", "九十")])
        self.assertEqual(parse_speech_norm(["90=九十", "18秒=十八秒"], strict=True), [("90", "九十"), ("18秒", "十八秒")])
        for bad in (["bad_no_equals"], ["=empty_src"]):
            with self.assertRaises(ValueError):
                parse_speech_norm(bad, strict=True)

    def test_character_asset_lint_neg_tokens_and_fence_edges(self):
        sample = "负面清单：多余文字，夸张滤镜\n正文继续说明不应被吸收。\n避免：\n- 塑料高光\n  油腻皮肤\n核心视觉设定：不应吸收\n"
        self.assertEqual(cal._extract_negative_tokens(sample)[1], ["多余文字", "夸张滤镜", "塑料高光", "油腻皮肤"])
        md = "```powershell\npython -X utf8 -B scripts/character_asset_lint.py\n```\n```text\nTRACK_A_HANDOVER\nignored metadata\n```\n```text\n3:4 竖版单人定妆照正文\n```\n"
        self.assertEqual(cal.extract_prompt_blocks(md), ["3:4 竖版单人定妆照正文"])

    def test_references_directory_migration(self):
        self.assertTrue((ROOT / "references").is_dir() and not (ROOT / "reference").exists() and len(list((ROOT / "references").glob("*.md"))) == 21)
        legacy_pat = re.compile(r"(?<![A-Za-z])(?:\.\./)?reference/(?!handover\b)")
        checked = [ROOT / "SKILL.md", ROOT / "README.md", *sorted((ROOT / "templates").glob("*.md")), *sorted((ROOT / "evals").glob("*.json")), *sorted((ROOT / "scripts").glob("*.py"))]
        leaks = [f"{fp.relative_to(ROOT)}:{i}: {ln.strip()}" for fp in checked if fp.name != "shotlist_tests.py" for i, ln in enumerate(read(fp).splitlines(), 1) if legacy_pat.search(ln)]
        self.assertEqual(leaks, [], f"Legacy reference/ directory paths remaining: {leaks}")

    def test_gap8_svg_leak_catches_at_a_handles_and_bare_acting_blocked(self):
        errs, _, info = _audit_svg_str(_svg('<text x="20" y="40" font-size="12">参考音轨 @A1</text><text x="20" y="90" font-size="12">联系 ops@studio.com</text>', vb="0 0 400 200"), "leak_a1.svg")
        self.assertTrue(info["leaks"] == ["@A1"] and any("@A1" in e for e in errs), errs)

        p_bad = _make_plan("neutral")
        p_bad["units"][0]["shots"][2].pop("faces", None)
        p_bad["units"][0]["shots"][2]["acting"] = "非常激动"
        _check_veto(self, p_bad, "逐人覆盖")

    def test_html_out_neutral_single_source_and_overwrite_guard(self):
        _, tpl_css, tpl_js = _template_css_js()
        nhw_args = ("shotlist.py", ROOT / "evals/neutral_happywan_sample.json", "--source", ROOT / "evals/neutral_happywan_sample.txt")
        with _tmp_files() as d:
            md_out, html_out, photo_html = d / "nhw.md", d / "nhw.html", d / "photo.html"
            self.assertEqual(_run_script(*nhw_args, "--out", md_out, "--html-out", html_out).returncode, 0)
            self.assertTrue(md_out.is_file() and html_out.is_file())
            h_txt = read(html_out)
            self.assertEqual(re.search(r"<style>\s*(.*?)\s*</style>", h_txt, re.S).group(1).strip().replace("\r\n", "\n"), tpl_css)
            self.assertEqual(re.search(r"<script>\s*(.*?)\s*</script>", h_txt, re.S).group(1).strip().replace("\r\n", "\n"), tpl_js)
            for token in (
                'class="mode-neutral"', 'id="panel-assets"', 'id="panel-state"', 'id="panel-qa"',
                'id="scrollRail"', 'id="scrollGauge"', 'data-plan="CU"', 'data-jump-dock="U-01"',
                'data-focus-unit="U-01"', 'data-theme-toggle="1"', "参考图1", '<input type="checkbox">',
            ):
                self.assertIn(token, h_txt)
            self.assertNotIn("checked>", h_txt)
            self.assertEqual(_run_script(*nhw_args, "--verify-html", html_out).returncode, 0)
            self.assertEqual(_run_script(*nhw_args, "--html-out", html_out).returncode, 2)
            self.assertEqual(_run_script(*nhw_args, "--html-out", html_out, "--force").returncode, 0)

            self.assertEqual(_run_script("shotlist.py", ROOT / "evals/photo.json", "--source", SOURCE, "--html-out", photo_html).returncode, 0)
            pt_html = read(photo_html)
            self.assertTrue('<div class="upload-empty">' in pt_html and 'id="postLedger"' not in pt_html)
            self.assertEqual(_run_script("shotlist.py", ROOT / "evals/photo.json", "--source", SOURCE, "--verify-html", photo_html).returncode, 0)

    def test_html_out_sd20_cross_tool_parity_with_sd20_lint(self):
        p_sd = _make_plan("Seedance 2.0", with_audio=True)
        with _tmp_files({"sd20.json": json.dumps(p_sd, ensure_ascii=False, indent=2), "script.md": "> `我回来了。`\n"}) as d:
            plan_p, md_p, html_p = d / "sd20.json", d / "sd20.md", d / "sd20.html"
            self.assertEqual(_run_script("shotlist.py", plan_p, "--source", SOURCE, "--out", md_p, "--html-out", html_p).returncode, 0)
            h_txt = read(html_p)
            self.assertTrue('class="mode-sd20"' in h_txt and "&lt;脚步声停&gt;" in h_txt)
            self.assertEqual(_run_script("shotlist.py", plan_p, "--source", SOURCE, "--verify-html", html_p).returncode, 0)
            rc, lint_data, _ = _run_lint_cli(md_p, "--script", d / "script.md", "--html", html_p)
            self.assertEqual((rc, lint_data["errors"], lint_data["review"]), (0, [], []), lint_data)

    def test_provenance_and_attribution_consistency(self):
        author, version, lic, source = "AuteurKit", "1.3.0", "MIT", "https://github.com/AuteurKit/mise-director"
        canonical = f"mise-director v{version} | Author: {author} | License: {lic} | Source: {source}"
        md_comment = f"<!-- provenance: {canonical} -->"
        code_prov = f"# Provenance: mise-director v{version} | Author: {author} | Source: {source}"

        lic_txt = read(ROOT / "LICENSE")
        self.assertIn("MIT License", lic_txt)
        self.assertIn(f"Copyright (c) 2026 {author}", lic_txt)

        skill_txt = read(ROOT / "SKILL.md")
        fm = re.match(r"^---\r?\n(.*?)\r?\n---", skill_txt, re.S)
        self.assertIsNotNone(fm)
        for token in (f"license: {lic}", f"author: {author}", f'version: "{version}"', f"source: {source}"):
            self.assertIn(token, fm.group(1))

        readme_txt = read(ROOT / "README.md")
        for token in (md_comment, f"MISE-v{version}", author, source):
            self.assertIn(token, readme_txt)

        for mod in (sl, sd20_lint, cal):
            self.assertEqual((mod.__author__, mod.__version__, mod.__license__, mod.__source__), (author, version, lic, source))
        for script_rel in ("scripts/shotlist.py", "scripts/sd20_lint.py", "scripts/character_asset_lint.py", "scripts/speech_probe.ps1", "scripts/shotlist_tests.py"):
            stxt = read(ROOT / script_rel)
            self.assertIn(f"# SPDX-License-Identifier: {lic}", stxt, script_rel)
            self.assertIn(code_prov, stxt, script_rel)

        ci_txt = read(ROOT / ".github/workflows/ci.yml")
        self.assertIn(code_prov, ci_txt)
        for ci_req in ("--strict-svg", "sample_sd20_prompts.md", "sample_sd26_prompts.md", "daylight_2d_comedy_sample", "character_asset_lint.py", "vm.Script"):
            self.assertIn(ci_req, ci_txt)

        md_targets = (
            "templates/SHOTLIST.md",
            "templates/HTML_TEMPLATE.md",
            "references/DRAMATURGY_MONTAGE_LAW.md",
            "references/SPATIAL_BLOCKING.md",
            "references/ACTING_CRAFT.md",
            "references/STYLE_BLOCK.md",
            "references/SEEDANCE_26_PRODUCTION_SPEC.md",
            "references/PROMPT_TEMPLATE_ASSET_EXPANSION.md",
            "references/FINAL_QUALITY_GATE.md",
        )
        for rel in md_targets:
            self.assertIn(md_comment, read(ROOT / rel), rel)

        tpl_html = read(ROOT / "templates/HTML_TEMPLATE.md")
        meta_tags = (
            f'<meta name="author" content="{author}">',
            f'<meta name="generator" content="mise-director v{version} ({author})">',
            f'<meta name="source" content="{source}">',
        )
        for tag in meta_tags:
            self.assertIn(tag, tpl_html)

        svg_path = ROOT / "templates/BLOCKING_SVG_TEMPLATE.svg"
        self.assertLessEqual(svg_path.stat().st_size, 15 * 1024)
        svg_root = ET.fromstring(read(svg_path))
        svg_meta = svg_root.find("{http://www.w3.org/2000/svg}metadata")
        self.assertIsNotNone(svg_meta)
        self.assertEqual((svg_meta.text or "").strip(), canonical)

        ev_data = json.loads(read(ROOT / "evals/evals.json"))
        self.assertEqual(ev_data.get("provenance"), {"author": author, "version": version, "license": lic, "source": source})

        results, report = compile_board(copy.deepcopy(PHOTO), SOURCE_TEXT)
        self.assertTrue(report["pass_text"])
        rendered = sl.render_html(copy.deepcopy(PHOTO), results, report)
        for tag in meta_tags:
            self.assertIn(tag, rendered)
        h_errs, prompts = html_parity_check([r["video"] for r in results], rendered)
        self.assertEqual(h_errs, [])
        for pr in prompts:
            for leak in (author, "SPDX", "github.com", "provenance"):
                self.assertNotIn(leak, pr)

    def test_extract_top_repeated_terms_excludes_multichar_name_substrings(self):
        sample = ("理查德冷笑抬腕，蒂芙尼惊退半步，黑纹王后棋斜映冷光。" * 10) + ("理查德盯住蒂芙尼，黑纹王后棋稳落掌心。" * 8)
        terms = [t["term"] for t in sl._extract_top_repeated_terms(sample, exclude_names=("理查德", "蒂芙尼"))]
        self.assertTrue("黑纹王后棋" in terms and not ({"理查德", "理查", "查德", "蒂芙尼", "蒂芙", "芙尼"} & set(terms)), terms)

        p = _make_plan("neutral")
        p["assets"].update(
            理查德={"kind": "image", "file": "C37理查德.png", "role": "配角", "lock": "深灰西装"},
            蒂芙尼={"kind": "image", "file": "C29蒂芙尼.png", "role": "配角", "lock": "暗黑薄纱裙"},
        )
        p["voices"].update(理查德="低沉英伦男中音", 蒂芙尼="微颤年轻女声")
        p["units"][0]["layout"] += "\n- 详述：理查德与蒂芙尼隔桌对峙，黑纹王后棋静立桌心。" * 6
        for sh in p["units"][0]["shots"]:
            sh["composition"] += "，理查德与蒂芙尼视线锁住黑纹王后棋"
            sh["light"] += "，暖灯擦亮黑纹王后棋棱面"
            sh["visible"] = list(dict.fromkeys([*sh["visible"], "理查德", "蒂芙尼"]))
        unit_terms = [t["term"] for t in _check_pass(self, p)[1]["craft_summary"]["units"][0]["top_repeated_terms"]]
        self.assertTrue("黑纹王后棋" in unit_terms and not ({"查德", "理查", "芙尼", "蒂芙"} & set(unit_terms)), unit_terms)

    def test_same_axis_single_short_siding_boundaries_and_adversarial_vetoes(self):
        def _two_plan(s0_scr, s1_scr, s1_lk, s2_scr=None, s2_lk=None, *, s0_lk=(), s1_extra=None, s2_comp=None):
            p = copy.deepcopy(PHOTO)
            p["assets"]["陈默"] = {"kind": "image", "lock": "深灰风衣男子"}
            p["scenes"]["1-1"]["opening"]["陈默"] = "桌旁站立"
            for sh in p["units"][0]["shots"]:
                sh["in"]["陈默"] = sh["out"]["陈默"] = "桌旁站立"
                sh["visible"] = list(dict.fromkeys([*sh["visible"], "陈默"]))
            s0, s1, s2 = p["units"][0]["shots"]
            s0.update(screen=s0_scr, looks=list(s0_lk), composition="画左林夏面朝画右，画右陈默立于桌旁，左下旧照留一掌空隙")
            s1.update(
                screen=s1_scr, looks=s1_lk, faces=["林夏"],
                composition="林夏居画右面朝画右，左侧留大片暗部负空间，左下露旧照纸角",
                focus="旧照纸角与林夏眉眼",
                acting={"林夏": {"cue": "指尖落定旧照纸角瞬间", "response": "眼尾微收保持望向画右"}},
            )
            s1.pop("detail", None)
            if any(w == "陈默" for w, _, _ in s1_lk):
                s1["faces"].append("陈默")
                s1["acting"]["陈默"] = {"cue": "林夏抬眼瞬间", "response": "喉结轻滚定视画左"}
            if s1_extra:
                s1.update(s1_extra)
            if s2_scr is not None:
                s2["screen"] = s2_scr
            if s2_lk is not None:
                s2["looks"] = s2_lk
                s2["composition"] = s2_comp or "林夏居画左面朝画右注视陈默，画右留白对应桌面旧照"
            return p

        for b_side in ("右", "中"):
            _, rep = _check_pass(self, _two_plan({"林夏": "左", "陈默": b_side}, {"林夏": "右"}, [["林夏", "陈默", "右"]], {"林夏": "左", "陈默": b_side}, [["林夏", "陈默", "右"]]))
            self.assertEqual((rep["minimum"], rep["revise"]), (100, []))
            self.assertTrue(any("同轴单人短边构图" in a and "林夏 居右望右" in a and "软提示" in a for a in rep["advisories"]), rep["advisories"])

        for args, kw, needle in (
            (({"林夏": "左", "陈默": "右"}, {"林夏": "右"}, [["林夏", "陈默", "左"]]), {}, "屏位翻转缺移动依据 林夏"),
            (({"林夏": "左", "陈默": "右"}, {"林夏": "右"}, []), {}, "屏位翻转缺移动依据 林夏"),
            (({"林夏": "左", "陈默": "右"}, {"林夏": "右", "陈默": "左"}, [["林夏", "陈默", "右"], ["陈默", "林夏", "左"]]), {}, "屏位翻转缺移动依据"),
            (({"林夏": "左", "陈默": "右"}, {"林夏": "右"}, [["林夏", "旧照", "右"]]), {}, "屏位翻转缺移动依据 林夏"),
            (({"林夏": "左"}, {"林夏": "左"}, [["林夏", "陈默", "左"]], {"林夏": "左"}, []), {"s0_lk": [["林夏", "陈默", "右"]]}, "林夏 看向错误方向 陈默"),
            (({"林夏": "左", "陈默": "右"}, {"林夏": "中"}, [["林夏", "陈默", "右"]], {"林夏": "右"}, [["林夏", "陈默", "左"]]), {"s0_lk": [["林夏", "陈默", "右"]]}, "林夏 看向错误方向 陈默"),
        ):
            _check_veto(self, _two_plan(*args, **kw), needle)

        for args, kw in (
            (({"林夏": "左", "陈默": "中"}, {"林夏": "右"}, [["林夏", "陈默", "左"]], {"林夏": "右", "陈默": "中"}, [["林夏", "陈默", "左"]]), {"s0_lk": [["林夏", "陈默", "右"]], "s1_extra": {"moved": ["林夏"]}}),
            (({"林夏": "左", "陈默": "右"}, {"陈默": "右"}, [], {"林夏": "中", "陈默": "左"}, [["林夏", "陈默", "左"]]), {"s0_lk": [["林夏", "陈默", "右"]], "s1_extra": {"screen_end": {"陈默": "左"}}, "s2_comp": "林夏居中面朝画左望向陈默，旧照平放左下桌沿"}),
            (({"林夏": "左"}, {"林夏": "左"}, [], {"林夏": "右"}, [["林夏", "暗门", "左"]]), {"s0_lk": [["林夏", "暗门", "右"]], "s1_extra": {"screen_end": {"林夏": "右"}}, "s2_comp": "林夏居画右面朝画左望向暗门，旧照平放桌沿"}),
        ):
            self.assertEqual(_check_pass(self, _two_plan(*args, **kw))[1]["minimum"], 100)

        p_l = _two_plan({"林夏": "左", "陈默": "右"}, {"林夏": "右"}, [["林夏", "陈默", "右"]], {"林夏": "左", "陈默": "右"}, [["林夏", "陈默", "右"]])
        s_mid = copy.deepcopy(p_l["units"][0]["shots"][1])
        s_mid.pop("in", None)
        s_mid.update(
            owns=[], continues=["B"], seconds=2, screen={"林夏": "中"}, out=copy.deepcopy(p_l["units"][0]["shots"][1]["out"]),
            steps=[{"until": 2, "action": "林夏手握旧照静立望向陈默方向"}],
            purpose="居中停顿承接情绪", composition="林夏居中面朝画右，左下露旧照纸角",
        )
        s_ss2 = {**copy.deepcopy(s_mid), "screen": {"林夏": "右"}, "purpose": "再落短边强化孤立", "composition": "林夏居画右面朝画右，画左留大片暗木负空间，左下露旧照纸角"}
        p_l["seconds"] = p_l["units"][0]["seconds"] = 11
        p_l["units"][0]["shots"] = [p_l["units"][0]["shots"][0], p_l["units"][0]["shots"][1], s_mid, s_ss2, p_l["units"][0]["shots"][2]]
        _, r_l = _check_pass(self, p_l)
        self.assertEqual((r_l["minimum"], r_l["revise"], sum("同轴单人短边构图" in a for a in r_l["advisories"])), (100, [], 2))

    def test_explicit_focus_in_move_allows_empty_focus_and_read_point(self):
        p_ok = copy.deepcopy(PHOTO)
        p_ok["units"][0]["shots"][1].update(move="固定机位，由桌面平滑移焦至旧照纸角与拇指接触处", focus="")
        u_ok, r_ok = _check_pass(self, p_ok)
        self.assertEqual((r_ok["minimum"], r_ok["advisories"]), (100, []))
        self.assertTrue("摄影机运动：固定机位，由桌面平滑移焦至旧照纸角与拇指接触处。" in u_ok[0]["shots"][1]["video"] and "焦点落在" not in u_ok[0]["shots"][1]["video"])

        p_omit = copy.deepcopy(p_ok)
        p_omit["units"][0]["shots"][1].pop("focus")
        self.assertEqual(_check_pass(self, p_omit)[1]["minimum"], 100)

        p_no_exp = copy.deepcopy(PHOTO)
        p_no_exp["units"][0]["shots"][1].update(move="固定机位", focus="")
        _check_veto(self, p_no_exp, "focus 空字段")

        p_ok["units"][0]["shots"][1]["move"] = "固定机位，由桌面平滑移焦至林夏手背"
        _check_veto(self, p_ok, "必读部位未同时进入构图和落焦 纸角")

    def test_html_out_blocking_svg_in_unit_context_slot_and_badge_fixes(self):
        base = json.loads(read(ROOT / "evals/neutral_happywan_sample.json"))
        src = ROOT / "evals/neutral_happywan_sample.txt"
        base_res, base_rep = compile_board(copy.deepcopy(base), read(src))
        self.assertTrue(base_rep["pass_text"])

        svg_src = read(ROOT / "templates/BLOCKING_SVG_TEMPLATE.svg")
        p_svg = copy.deepcopy(base)
        p_svg["units"][0]["blocking_svg"] = {"file": "u01_plot.svg", "caption": "U-01 书房调度蓝图（测试）"}
        for aobj in p_svg["assets"].values():
            if aobj.get("file") and aobj.get("kind") == "image":
                aobj["role"] = "主角（操作员注意：单裁正视图）"
                break
        with _tmp_files({"plan.json": json.dumps(p_svg, ensure_ascii=False), "svgs/u01_plot.svg": svg_src}) as d:
            html_out = d / "workorder.html"
            proc = _run_script("shotlist.py", d / "plan.json", "--source", src, "--svg-dir", d / "svgs", "--html-out", html_out)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            h_txt = read(html_out)
            self.assertEqual(_run_script("shotlist.py", d / "plan.json", "--source", src, "--verify-html", html_out).returncode, 0)
            m_u1 = re.search(r'<section class="unit-block" id="unit-U-01".*?</header>(.*?)<div class="stack shots-stack"', h_txt, re.S)
            self.assertIsNotNone(m_u1)
            self.assertIn('class="unit-context unit-blocking" data-blocking-unit="U-01" open>', m_u1.group(1))
            self.assertIn("data:image/svg+xml;base64,", m_u1.group(1))
            self.assertIn("U-01 书房调度蓝图（测试）", m_u1.group(1))
            self.assertIn('data-open-blocking="U-01"', m_u1.group(1))
            self.assertNotIn("首尾态与轴线", m_u1.group(1))
            m_u2 = re.search(r'<section class="unit-block" id="unit-U-02".*?</header>(.*?)<div class="stack shots-stack"', h_txt, re.S)
            self.assertIsNotNone(m_u2)
            self.assertIn("<summary>首尾态与轴线", m_u2.group(1))
            self.assertNotIn("unit-blocking", m_u2.group(1))
            h_errs, prompts = html_parity_check([r["video"] for r in base_res], h_txt)
            self.assertEqual(h_errs, [])
            self.assertNotIn("u01_plot.svg", "\n".join(prompts))
            self.assertNotIn("注意：操作员注意：", h_txt)
            self.assertIn('<span class="up-caution">操作员注意：单裁正视图</span>', h_txt)

        p_str = copy.deepcopy(PHOTO)
        p_str["units"][0]["blocking_svg"] = "plot.svg"
        p_str["assets"]["陈默"] = {"kind": "image", "lock": "深灰风衣男子"}
        p_str["scenes"]["1-1"]["opening"]["陈默"] = "门边静候"
        for sh in p_str["units"][0]["shots"]:
            sh["in"]["陈默"] = sh["out"]["陈默"] = "门边静候"
        p_str["units"][0]["shots"][2]["offscreen"] = ["陈默"]
        res_str, rep_str = compile_board(copy.deepcopy(p_str), SOURCE_TEXT)
        self.assertTrue(rep_str["pass_text"], rep_str)
        with _tmp_files({"plot.svg": svg_src}) as d:
            h_str = sl.render_html(copy.deepcopy(p_str), res_str, rep_str, svg_dirs=[d])
            self.assertIn('data-blocking-unit="U-01" open>', h_str)
            self.assertNotIn("画外发声：陈默", h_str)
            self.assertNotIn(">画外声<", h_str)

        p_off = copy.deepcopy(p_str)
        p_off["voices"]["陈默"] = "低沉克制男声"
        p_off["beats"][2]["speaker"] = "陈默"
        p_off["units"][0]["shots"][2]["steps"][0]["action"] = "林夏抿唇静听，画外陈默低声说"
        res_off, rep_off = compile_board(copy.deepcopy(p_off), SOURCE_TEXT)
        self.assertTrue(rep_off["pass_text"], rep_off)
        h_off = sl.render_html(copy.deepcopy(p_off), res_off, rep_off)
        self.assertIn('title="画外发声：陈默">画外声</span>', h_off)

        p_bad = copy.deepcopy(PHOTO)
        p_bad["units"][0]["blocking_svg"] = "bad.png"
        _check_veto(self, p_bad, "blocking_svg")
        p_bad2 = copy.deepcopy(PHOTO)
        p_bad2["units"][0]["blocking_svg"] = {"file": "ok.svg", "bogus": 1}
        _check_veto(self, p_bad2, "未知字段")



_SD26_PURE_TEXT_MD = (
    "# 雾海晨茶 · 单镜纯文字测试\n\n"
    "## U-01（12s · 16:9 · 单镜）\n\n"
    "```text\n"
    "[视觉锁定]\n"
    "现代数字电影实拍质感，清晨海岸乳白晨雾柔光漫射，木屋窗框冷灰木纹与温热瓷杯微弱雾气层次清晰。\n\n"
    "[单镜时间轴]\n"
    "[0-12s] 50mm 中景平拍，缓慢横移推近窗前木桌。独居老人双手端稳粗陶茶杯轻轻呷茶，远海晨雾在窗外缓缓散开。<远海低缓潮声与瓷杯轻落木桌轻响>。\n\n"
    "[全局声场与防脏字]\n"
    "无对白，持续远海微潮与清晨微风，无背景配乐；画面纯净，无字幕、水印与乱码。\n"
    "12秒。16:9。\n"
    "```\n"
)


class TestShotlistCompilerV13(unittest.TestCase):
    def test_require_style_tristate_and_profile_html_propagation(self):
        p_lean = copy.deepcopy(PHOTO)
        for a in p_lean["assets"].values():
            a["text_only_reason"] = "纯文字提案测试"
        p_lean["require_style"] = False
        p_lean["units"][0]["style"] = "风格：真人实拍克制自然光。音频：中文原声对白清晰，室内静谧底噪。音乐：无配乐。禁字幕水印。"
        _, rep_ok = _check_pass(self, p_lean, SOURCE_TEXT, profile={"model": "neutral", "ratio": "9:16"})
        self.assertEqual((rep_ok["minimum"], rep_ok["veto"]), (100, []))

        p_strict = copy.deepcopy(p_lean)
        p_strict.pop("require_style", None)
        p_strict["units"][0]["style"] = "风格：真人实拍克制自然光。音频：中文原声对白清晰。音乐：无配乐。"
        _check_veto(self, p_strict, "10字段", SOURCE_TEXT, profile={"model": "neutral", "ratio": "9:16"})

        p_ov = _make_plan("neutral")
        p_ov.update(fps=24, no_music=True, ref_syntax="index")
        p_ov["units"][0]["style"] = p_ov["units"][0]["style"].replace("24fps", "30fps").replace("音乐：无配乐。", "音乐：低沉大提琴稀疏单音铺底。")
        p_ov["assets"]["林夏"]["lock"] = "  重复句。重复句。  "
        prof = {"model": "neutral", "ratio": "9:16", "fps": 30, "no_music": False, "ref_syntax": "at"}
        u, r = _check_pass(self, p_ov, profile=prof, ledger="| C01林夏.png |\n| P01旧照.png |\n| S01房间.png |\n")
        html_txt = sl.render_html(p_ov, u, r)
        self.assertIn("30fps 含配乐", html_txt)
        self.assertIn("模型句柄", html_txt)
        self.assertNotIn("重复句。重复句。", html_txt)
        self.assertNotIn("重复句。重复句。", markdown(p_ov, u, r))

    def test_non_916_2d_geometry_bounds_and_239_ratio(self):
        for ratio, medium in (("16:9", "photoreal"), ("9:16", "2d")):
            p = copy.deepcopy(PHOTO)
            p.update(ratio=ratio, medium=medium)
            if medium == "2d":
                p["units"][0]["style"] = "风格：2D 手绘赛璐璐动画质感。音频：中文原声对白清晰，室内轻柔底噪。音乐：无配乐。禁字幕水印。"
            for sh in p["units"][0]["shots"]:
                sh.pop("center", None)
                sh.pop("heights", None)
                if medium == "2d":
                    sh.pop("lens", None)
            u, r = _check_pass(self, p, SOURCE_TEXT)
            self.assertNotIn("视觉重心（画幅百分比）", markdown(p, u, r))

        for mut, needle in (
            (lambda d: (d.__setitem__("ratio", "16:9"), d["units"][0]["shots"][0].__setitem__("center", [120, 50])), "视觉中心出框"),
            (lambda d: (d.__setitem__("ratio", "16:9"), d["units"][0]["shots"][0].__setitem__("heights", [2.0, 0.5])), "高差上下界倒置"),
            (lambda d: d["units"][0]["shots"][0].pop("center", None), "9:16 光学镜须标明视觉中心"),
            (lambda d: (d.__setitem__("ratio", "16:9"), d["units"][0]["shots"][2].update(size="特写", heights=[0.1, 1.65])), "高差"),
            (lambda d: (d.__setitem__("ratio", "16:9"), d["units"][0]["shots"][2].update(size="特写", heights=[1.4, 1.65], composition="画中特写林夏眼眸与脚边地面鞋跟同框")), "脸和地面冲突"),
        ):
            p_bad = _make_plan("neutral")
            mut(p_bad)
            _check_veto(self, p_bad, needle, SOURCE_TEXT)

        p_sd169 = _make_plan("Seedance 2.0")
        p_sd169["ratio"] = "16:9"
        u_sd, _ = _check_pass(self, p_sd169)
        bad_vid = u_sd[0]["video"].replace("机位：", "机位：特写，林夏眼眸与脚边地面鞋跟同框，", 1)
        self.assertTrue(any("近景同时要求读脸与地面" in e for e in audit_unit(u_sd[0]["operator"], bad_vid, ratio="16:9")[0]))

        p_sd239 = _make_plan("Seedance 2.0")
        p_sd239["ratio"] = "2.39:1"
        with self.assertRaises(ValueError) as ctx:
            compile_board(p_sd239, SOURCE_TEXT)
        self.assertIn("21:9", str(ctx.exception))

        p_n239 = _make_plan("neutral")
        p_n239["ratio"] = "2.39:1"
        u239, r239 = _check_pass(self, p_n239)
        self.assertIn("API 投放映 21:9", markdown(p_n239, u239, r239))
        self.assertIn("API 投放映 21:9", sl.render_html(p_n239, u239, r239))

    def test_acting_inline_exemptions_and_combat_ms_calibration(self):
        # Medium-full silent exempt; talking still requires face
        p_mf = copy.deepcopy(PHOTO)
        p_mf["units"][0]["shots"][0].update(size="中全景", faces=[], looks=[])
        p_mf["units"][0]["shots"][0].pop("acting", None)
        p_mf["units"][0]["shots"][0].pop("no_face_reason", None)
        _check_pass(self, p_mf, SOURCE_TEXT)

        p_mft = copy.deepcopy(PHOTO)
        p_mft["units"][0]["shots"][2].update(size="中全景", faces=[], looks=[])
        p_mft["units"][0]["shots"][2].pop("acting", None)
        _check_veto(self, p_mft, "画内发声者或主动视线缺微表演", SOURCE_TEXT)

        # Inline default advisory on >=3.0s CU dialogue, exempted under fast pace & 2d; SD2.0 remains separate
        p_cu = copy.deepcopy(PHOTO)
        p_cu.pop("micro_acting_mode", None)
        s2 = p_cu["units"][0]["shots"][2]
        s2.pop("acting", None)
        s2["seconds"] = 3.2
        s2["steps"] = [{"until": 3.2, "action": "林夏指尖微顿轻按桌沿缓缓抬眼低声说：{speech}", "speech": ["C", "我回来了。"]}]
        p_cu["seconds"] = p_cu["units"][0]["seconds"] = round(sum(float(sh["seconds"]) for sh in p_cu["units"][0]["shots"]), 2)
        _, rep_cu = _check_pass(self, p_cu, SOURCE_TEXT)
        self.assertTrue(any("长近景/特写画内对白省略独立 acting" in a for a in rep_cu["advisories"]), rep_cu["advisories"])
        for overrides in ({"pace": "fast"}, {"medium": "2d", "pace": "normal"}):
            p_ex = copy.deepcopy(p_cu)
            p_ex.update(overrides)
            _, rep_ex = _check_pass(self, p_ex, SOURCE_TEXT)
            self.assertFalse(any("长近景/特写画内对白省略独立 acting" in a for a in rep_ex["advisories"]), rep_ex["advisories"])

        p_sd20_sep = _make_plan("Seedance 2.0", dialogue_rule="仅林夏开口")
        p_sd20_sep.pop("micro_acting_mode", None)
        p_sd20_sep["units"][0]["shots"][2].pop("acting", None)
        _check_veto(self, p_sd20_sep, "逐人覆盖", SOURCE_TEXT)

        for bad_act in ("林夏站着说话：{speech}", "林夏抬头开口：{speech}"):
            p_st = copy.deepcopy(PHOTO)
            p_st.pop("micro_acting_mode", None)
            p_st["units"][0]["shots"][2].pop("acting", None)
            p_st["units"][0]["shots"][2]["steps"] = [{"until": 3.0, "action": bad_act, "speech": ["C", "我回来了。"]}]
            _check_veto(self, p_st, "inline 融演模式下动作栏缺在场角色可见表演行为", SOURCE_TEXT)

        # Silent combat MS faces=[] -> cost=0 advisory; calm or talking combat MS -> hard veto
        p_cb = _make_plan("neutral")
        p_cb["units"][0]["shots"][0].update(
            size="中景", faces=[], acting=None, looks=[["林夏", "旧照", "右"]],
            steps=[{"until": 2.0, "action": "林夏猛然扑向桌边翻滚闪避劈砍，抓起护身物稳住重心", "changes": ["林夏"]}],
        )
        p_cb["units"][0]["shots"][0].pop("no_face_reason", None)
        _, rep_cb = _check_pass(self, p_cb)
        self.assertTrue(any("无对白动作中景设 faces=[]" in a for a in rep_cb["advisories"]), rep_cb["advisories"])

        p_calm = copy.deepcopy(p_cb)
        p_calm["units"][0]["shots"][0]["steps"] = [{"until": 2.0, "action": "林夏安静走到桌边停顿半拍望向前方", "changes": ["林夏"]}]
        _check_veto(self, p_calm, "画内发声者或主动视线缺微表演")

        p_dlg = _make_plan("neutral")
        p_dlg["units"][0]["shots"][2].update(
            size="中景", faces=[], acting=None,
            steps=[
                {"until": 1.0, "action": "林夏翻滚闪避劈砍后站稳"},
                {"until": 2.2, "action": "她急喘开口", "speech": ["C", "我回来了。"], "delivery": "短促"},
                {"until": 3.0, "action": "她退后一步格挡"},
            ],
        )
        _check_veto(self, p_dlg, "画内发声者或主动视线缺微表演")

        # Multi-face inline: dialogue warns, silent combat suppresses redundant advisory
        p_2p = _make_plan("neutral")
        p_2p["micro_acting_mode"] = "inline"
        p_2p["assets"]["陈伯"] = {"kind": "image", "lock": "花白短发，深灰夹克", "file": "chen.png", "role": "配角"}
        p_2p["voices"]["陈伯"] = "沉冷男声"
        sc_id = p_2p["units"][0]["scene"]
        p_2p["scenes"][sc_id]["opening"]["陈伯"] = "立于桌旁"
        for sh in p_2p["units"][0]["shots"]:
            sh["in"]["陈伯"] = sh["out"]["陈伯"] = "立于桌旁"
        p_2p["units"][0]["shots"][2].update(
            acting=None, visible=["林夏", "陈伯", "旧照"], screen={"陈伯": "左", "林夏": "右"},
            looks=[["林夏", "陈伯", "左"], ["陈伯", "林夏", "右"]], faces=["林夏", "陈伯"],
            steps=[{"until": 3.0, "action": "林夏缓缓抬头看着陈伯开口说：{speech}", "speech": ["C", "我回来了。"]}],
        )
        _, rep_2p = _check_pass(self, p_2p)
        self.assertTrue(any("多人可读面孔镜省略独立 acting" in a for a in rep_2p["advisories"]), rep_2p["advisories"])

        p_2p["units"][0]["shots"][0].update(
            acting=None, visible=["林夏", "陈伯", "旧照"], faces=["林夏", "陈伯"], screen={"林夏": "右", "陈伯": "左"},
            steps=[{"until": 2.0, "action": "陈伯挥拳猛扑，林夏闪避格挡后翻滚退到桌前", "changes": ["林夏"]}],
        )
        p_2p["units"][0]["shots"][2]["acting"] = {
            "林夏": {"cue": "开口前", "response": "指节收紧"}, "陈伯": {"cue": "闻言", "response": "眉心微压"},
        }
        _, rep_cb2 = _check_pass(self, p_2p)
        self.assertFalse(any("多人可读面孔镜省略独立 acting" in a for a in rep_cb2["advisories"]), rep_cb2["advisories"])

    def test_short_siding_mirror_reflection_and_rule_b(self):
        # Dual-person same-side short-siding + in-frame look still catches axis flip
        p = copy.deepcopy(PHOTO)
        p["assets"]["陈默"] = {"kind": "image", "lock": "深灰风衣男子"}
        p["assets"]["苏敏"] = {"kind": "image", "lock": "浅灰大衣女子"}
        p["scenes"]["1-1"]["opening"].update(陈默="桌旁站立", 苏敏="门旁站立")
        for sh in p["units"][0]["shots"]:
            sh["in"].update(陈默="桌旁站立", 苏敏="门旁站立")
            sh["out"].update(陈默="桌旁站立", 苏敏="门旁站立")
            sh["visible"] = list(dict.fromkeys([*sh["visible"], "陈默", "苏敏"]))
        s0, s1, s2 = p["units"][0]["shots"]
        s0.update(screen={"林夏": "左", "陈默": "右"}, faces=["林夏", "陈默"], looks=[["林夏", "苏敏", "右"], ["陈默", "苏敏", "右"]],
                  composition="画左林夏与画右陈默面向画右苏敏方向，左下旧照留一掌空隙")
        s0["acting"]["陈默"] = {"cue": "门轴轻响时", "response": "肩线微沉目光盯住门侧"}
        s1.update(
            screen={"林夏": "右", "陈默": "右"}, faces=["林夏", "陈默"], looks=[["林夏", "苏敏", "右"], ["陈默", "苏敏", "右"]],
            composition="过画左苏敏虚焦肩缘，林夏与陈默同收画右短边齐望画右苏敏方向，画左留大片空廊负空间，左下露旧照纸角",
            focus="旧照纸角与林夏陈默侧脸",
            acting={"林夏": {"cue": "指尖落定纸角时", "response": "眼尾微收望向画右"}, "陈默": {"cue": "林夏抬眼时", "response": "下颌微紧同望画右"}},
        )
        s1.pop("detail", None)
        s2.update(screen={"林夏": "左", "陈默": "右"}, faces=["林夏", "陈默"], looks=[["林夏", "苏敏", "右"], ["陈默", "苏敏", "右"]],
                  composition="画左林夏与画右陈默稳立望向画右，桌面旧照静卧左下")
        s2["acting"]["陈默"] = {"cue": "林夏低声开口时", "response": "嘴角收平目光保持凝视"}
        _, rep = _check_pass(self, p, SOURCE_TEXT)
        self.assertTrue(any("同轴同侧多人短边构图" in a for a in rep["advisories"]), rep["advisories"])

        p_inframe = copy.deepcopy(p)
        p_inframe["units"][0]["shots"][1]["looks"] = [["林夏", "陈默", "右"], ["陈默", "苏敏", "右"]]
        _check_veto(self, p_inframe, "屏位翻转缺移动依据", SOURCE_TEXT)

        # Mirror/storefront reflection vs background rearview mirror prop
        p_glass = _make_plan("neutral")
        p_glass["assets"]["陈默"] = {"kind": "image", "file": "C02陈默.png", "role": "C02 路人", "lock": "深灰风衣男子"}
        p_glass["units"][0]["shots"][0].update(
            visible=["林夏", "旧照", "陈默"], screen={"林夏": "左", "陈默": "右"},
            composition="林夏居画左站在街边，玻璃橱窗反光映出画右的陈默，林夏看向橱窗反光里的陈默",
            looks=[["林夏", "陈默", "左"]],
        )
        p_glass["units"][0]["shots"][1]["moved"] = ["林夏"]
        _check_pass(self, p_glass)

        p_bg = copy.deepcopy(p_glass)
        p_bg["units"][0]["shots"][0]["composition"] = "车内前排中景，林夏居画左、车窗旁的陈默居画右，前方后视镜挂着平安符装饰"
        _check_veto(self, p_bg, "林夏 看向错误方向 陈默")

        # Rule B "左右镜像" vetoed in both shotlist and sd20_lint
        p_rb = _make_plan("neutral")
        p_rb["units"][0]["shots"][0]["angle"] = "反向平拍左右镜像"
        _check_veto(self, p_rb, "左右镜像")
        op, vid, _ = _sample_unit()
        self.assertTrue(any("左右镜像" in e for e in audit_unit(op, vid.replace("齐眼中近景", "反向平拍左右镜像齐眼中近景"), strict_style=True)[0]))

    def test_oner_phases_zoom_projection_and_character_filter(self):
        p_oner = _make_plan("neutral")
        p_oner["units"][0]["shots"][0]["move"] = "起幅固定机位两秒，门开即平稳横移跟拍，至窗前缓慢推近至特写"
        _check_pass(self, p_oner)

        for bad_mv in ("固定机位环绕人物跟拍", "固定机位急速甩镜", "固定机位，前后摇摄", "固定机位，同时向后拉远", "固定机位，同时顺便推近"):
            p_bad = _make_plan("neutral")
            p_bad["units"][0]["shots"][0]["move"] = bad_mv
            _check_veto(self, p_bad, "机位固定和机械运动冲突")

        p_z = _make_plan("neutral")
        p_z["ratio"] = "16:9"
        p_z["units"][0]["shots"][0].update(lens="24-70mm变焦镜头，F2.8", projection={"gate_mm": 36.0, "points": [[0.65, 0.0, 2.0]]})
        _check_veto(self, p_z, "超出视锥")

        p_half = _make_plan("neutral")
        p_half["units"][0]["shots"][0]["projection"] = {"sensor_w_mm": 20.25, "points": [[0.0, 0.0, 2.0]]}
        _check_veto(self, p_half, "sensor_w_mm 与 sensor_h_mm 须成对填写")

        # Single person + prop in profile mode skips multi-person projection; two characters omitting one from screen still veto
        prof, ledger = {"model": "neutral", "ratio": "9:16"}, "| C01林夏.png |\n| P01旧照.png |\n| S01房间.png |\n"
        p_prop = _make_plan("neutral")
        p_prop["units"][0]["shots"][0].pop("projection", None)
        p_prop["units"][0]["shots"][0].update(visible=["林夏", "旧照"], screen={"林夏": "中", "旧照": "右"}, screen_end={"林夏": "中", "旧照": "右"})
        _check_pass(self, p_prop, profile=prof, ledger=ledger)

        p_two = _make_plan("neutral")
        p_two["assets"]["陈伯"] = {"kind": "image", "file": "C02陈伯.png", "role": "C02 管家", "lock": "花白短发，深灰中山装"}
        sc_k = p_two["units"][0]["scene"]
        p_two["scenes"][sc_k]["opening"]["陈伯"] = "立于门边"
        for sh in p_two["units"][0]["shots"]:
            sh["in"]["陈伯"] = sh["out"]["陈伯"] = "立于门边"
        p_two["units"][0]["shots"][0].pop("projection", None)
        p_two["units"][0]["shots"][0].update(visible=["林夏", "陈伯"], screen={"林夏": "中"})
        _check_veto(self, p_two, "多人镜缺视锥边界点", profile=prof, ledger=ledger + "| C02陈伯.png |\n")

    def test_visual_insert_montage_order_and_true_jcut(self):
        # 1) visual_insert pure shot + null owns/continues + speech/binding veto
        p_vi = copy.deepcopy(PHOTO)
        ins = copy.deepcopy(p_vi["units"][0]["shots"][1])
        ins.pop("owns", None)
        ins.pop("continues", None)
        ins.pop("in", None)
        ins.update(
            visual_insert=True, seconds=1.5, faces=[], looks=[], visible=["旧照"], screen={},
            out=copy.deepcopy(p_vi["units"][0]["shots"][0]["out"]),
            purpose="以静物空镜放大归家前的沉寂气口", reason="特写静物停留制造情绪悬停",
            steps=[{"until": 1.5, "action": "台灯微暖光晕静落泛黄旧照与暗木桌面尘埃"}],
            cut="静物停顿后切入拾起旧照",
        )
        p_vi["units"][0]["shots"].insert(1, ins)
        p_vi["seconds"] = p_vi["units"][0]["seconds"] = round(sum(float(sh["seconds"]) for sh in p_vi["units"][0]["shots"]), 2)
        u_vi, r_vi = _check_pass(self, p_vi, SOURCE_TEXT)
        self.assertIn("视觉插镜（无对应原文节拍）", markdown(p_vi, u_vi, r_vi))
        html_vi = sl.render_html(p_vi, u_vi, r_vi)
        self.assertIn("视觉插镜", html_vi)
        self.assertEqual(html_parity_check([x["video"] for x in u_vi], html_vi)[0], [])

        p_null_ok = copy.deepcopy(p_vi)
        p_null_ok["units"][0]["shots"][1].update(owns=None, continues=None)
        _check_pass(self, p_null_ok, SOURCE_TEXT)

        for mut, needle in (
            (lambda d: d["units"][0]["shots"][1].__setitem__("steps", [{"until": 1.5, "action": "画外声响起：{speech}", "speech": ["C", "我回来了。"]}]), "visual_insert 纯视觉插镜不可夹带对白"),
            (lambda d: d["units"][0]["shots"][1].__setitem__("owns", ["B"]), "visual_insert 纯视觉插镜不可同时绑定"),
            (lambda d: d["units"][0]["shots"][1].__setitem__("j_cut", ["C"]), "visual_insert 纯视觉插镜不可同时绑定"),
        ):
            bad = copy.deepcopy(p_vi)
            mut(bad)
            _check_veto(self, bad, needle, SOURCE_TEXT)
        p_null_bad = copy.deepcopy(PHOTO)
        p_null_bad["units"][0]["shots"][0]["owns"] = None
        _check_veto(self, p_null_bad, "缺新增信息或重复主体", SOURCE_TEXT)

        # 2) Parallel cross-cutting montage_order (neutral + SD2.6 --montage-order)
        src_m = "场 S1 书房\n林夏拆开封条。\n>`钥匙在我手里。`\n林夏合上抽屉。\n\n场 S2 走廊\n陈伯推开铁门。\n>`门已经锁死了。`\n"
        p_m = _make_plan("neutral")
        p_m.update(montage_order=True, seconds=8)
        p_m["assets"]["陈伯"] = {"kind": "image", "file": "C02陈伯.png", "role": "C02 管家", "lock": "花白短发，深灰中山装"}
        p_m["assets"]["走廊"] = {"kind": "image", "file": "S02走廊.png", "role": "S02 走廊场景", "lock": "窄长石砖走廊"}
        p_m["voices"]["陈伯"] = "低沉老年男中音"
        p_m["scenes"] = {
            "S1": {"where": "深夜书房", "conflict": "林夏拆封取证", "turn": "复原抽屉", "look": "书房暖黄台灯照亮深木桌面", "asset": "房间", "opening": {"林夏": "立于书桌前"}},
            "S2": {"where": "昏暗石砖走廊", "conflict": "陈伯封锁走廊", "turn": "铁门反锁", "look": "走廊冷绿吊灯照亮石砖墙面", "asset": "走廊", "opening": {"陈伯": "手握门把"}},
        }
        p_m["beats"] = [
            {"id": "B1", "scene": "S1", "quote": "林夏拆开封条。\n>`钥匙在我手里。`", "speaker": "林夏", "line": "钥匙在我手里。"},
            {"id": "B2", "scene": "S1", "quote": "林夏合上抽屉。"},
            {"id": "B3", "scene": "S2", "quote": "陈伯推开铁门。\n>`门已经锁死了。`", "speaker": "陈伯", "line": "门已经锁死了。"},
        ]
        p_m["units"][0].update(scene="S1", extra_scenes=["S2"], seconds=8, layout="书房与走廊平行交叉剪辑：书房暖灯木桌在前，石砖走廊冷灯铁门在后。")
        s1 = copy.deepcopy(p_m["units"][0]["shots"][0])
        s1.update(
            owns=["B1"], seconds=3, visible=["林夏"], faces=["林夏"], screen={"林夏": "左"}, screen_end={"林夏": "左"},
            looks=[["林夏", "抽屉", "前"]], axis="书桌前侧", composition="林夏居画左俯身拆封条", focus="林夏手部与封条",
            steps=[{"until": 3.0, "action": "林夏拆开封条低声道：{speech}", "speech": ["B1", "钥匙在我手里。"], "changes": ["林夏"]}],
            acting={"林夏": {"cue": "拆开封条瞬间", "response": "指尖微顿，眉梢轻压"}}, cut="拆封完成硬切走廊",
            **{"in": {"林夏": "立于书桌前"}, "out": {"林夏": "已拆开封条"}},
        )
        s1.pop("read_point", None)
        s1.pop("projection", None)
        s2 = copy.deepcopy(s1)
        s2.update(
            owns=["B3"], seconds=3, visible=["陈伯"], faces=["陈伯"], screen={"陈伯": "右"}, screen_end={"陈伯": "右"},
            looks=[["陈伯", "铁门", "左"]], axis="走廊砖墙侧", bridge="平行剪辑跨空间切至走廊",
            size="中景", lens="35mm广角定焦，F2.8", angle="平拍铁门", composition="陈伯居画右推门",
            move="固定机位", focus="陈伯与铁门门锁", reason="建立双线平行压迫", purpose="揭示外部封锁已落锁",
            light="走廊冷绿顶灯斜照铁门", cut="落锁声桥切回书房",
            steps=[{"until": 3.0, "action": "陈伯推开铁门沉声道：{speech}", "speech": ["B3", "门已经锁死了。"]}],
            acting={"陈伯": {"cue": "铁门合拢瞬间", "response": "下颌微收，目光投向门锁"}},
            **{"in": {"林夏": "已拆开封条"}, "out": {"林夏": "已拆开封条"}},
        )
        s3 = copy.deepcopy(s1)
        s3.update(
            owns=["B2"], seconds=2, visible=["林夏"], faces=["林夏"], screen={"林夏": "左"}, screen_end={"林夏": "左"},
            looks=[["林夏", "抽屉", "下"]], axis="书桌前侧", bridge="平行剪辑切回书房",
            size="近景", lens="85mm定焦，F2.0", angle="俯角平拍", composition="林夏双手居画中偏左合上抽屉",
            move="固定机位", focus="合拢的抽屉缝", reason="收束书房动作闭环", purpose="确认抽屉已复原隐藏证据",
            light="暖黄台灯勾亮手背轮廓", cut="",
            steps=[{"until": 2.0, "action": "林夏缓缓合上木桌抽屉", "sfx": "木屉轻合声", "changes": ["林夏"]}],
            **{"in": {"林夏": "已拆开封条"}, "out": {"林夏": "抽屉已合上"}},
        )
        s3.pop("acting", None)
        p_m["units"][0]["shots"] = [s1, s2, s3]
        self.assertEqual(_check_pass(self, p_m, src_m)[1]["minimum"], 100)

        p_no = copy.deepcopy(p_m)
        p_no.pop("montage_order")
        _check_veto(self, p_no, "节拍未按序唯一归属", src_m)

        p_miss = copy.deepcopy(p_m)
        p_miss["units"][0]["shots"][2].update(owns=[], continues=["B1"])
        _check_veto(self, p_miss, "节拍未按序唯一归属", src_m)

        p_alt = copy.deepcopy(p_m)
        p_alt["units"][0]["shots"][1]["steps"][0]["speech"] = ["B3", "门已经打开了。"]
        _check_veto(self, p_alt, "对白未逐字复原", src_m)

        src_split = "场 S1\n>`钥匙在我手里，你别想带走。`\n场 S2\n>`门已经锁死了。`\n"
        sd26_m = (
            "## U-01（12s · 16:9）\n\n```text\n[视觉锁定]\n写实实拍质感，24fps。\n\n[多镜头时间轴]\n"
            "[0-4s] 镜头1（中景）：陈伯沉声道：{门已经锁死了。}\n"
            "[4-8s] 镜头2（近景）：林夏低声道：{钥匙在我手里，}\n"
            "[8-12s] 镜头3（特写）：林夏抬眸冷道：{你别想带走。}\n\n"
            "[全局声场与防脏字]\n中文普通话对白清晰，无背景配乐，无字幕无水印。\n12秒。16:9。\n```\n"
        )
        self.assertEqual(audit_sd26(sd26_m, script=src_split, montage_order=True)["errors"], [])
        self.assertTrue(any("定稿原文不符" in e for e in audit_sd26(sd26_m, script=src_split, montage_order=False)["errors"]))
        self.assertTrue(any("定稿原文不符" in e for e in audit_sd26(sd26_m.replace("锁死了", "打开了"), script=src_split, montage_order=True)["errors"]))

        # 3) True J-cut pre-lap vs invalid J-cut targets
        p_jc = _make_plan("neutral")
        src_jc = SOURCE_TEXT.replace("我回来了。", "我回来了，妈。")
        p_jc["beats"][2].update(quote="低声说：“我回来了，妈。”", line="我回来了，妈。")
        p_jc["units"][0]["shots"][1].update(
            j_cut=["C"], offscreen=["林夏"],
            steps=[
                {"until": 1.0, "action": "指尖落上磨毛纸角", "sfx": "纸边轻擦木面", "changes": ["旧照"]},
                {"until": 2.0, "action": "指尖停在纸角，画外先声响起", "speech": ["C", "我回来了，"]},
            ],
        )
        p_jc["units"][0]["shots"][2]["steps"][1] = {"until": 2.2, "action": "林夏抬眼看向桌前", "speech": ["C", "妈。"], "delivery": "轻声接完"}
        u_jc, rep_jc = _check_pass(self, p_jc, src_jc)
        self.assertEqual(rep_jc["minimum"], 100, rep_jc)
        self.assertIn("前声C", markdown(p_jc, u_jc, rep_jc))
        self.assertIn("前声C", sl.render_html(p_jc, u_jc, rep_jc))

        p_bad_jc = copy.deepcopy(p_jc)
        p_bad_jc["units"][0]["shots"][2]["j_cut"] = ["C"]
        _check_veto(self, p_bad_jc, "已被当前或前镜归属", src_jc)

        p_nd = _make_plan("neutral")
        p_nd["units"][0]["shots"][0]["j_cut"] = ["B"]
        _check_veto(self, p_nd, "无对白，仅对白先声可使用 j_cut")

    def test_plan_b_off_prompt_and_same_cmd_html_out_verify(self):
        p = _make_plan("neutral")
        p["units"][0]["plan_b"] = "若单镜动作漂移，拆分为 2 镜 <先定景再切近景> & 保留末态。"
        p["units"][0]["shots"][0]["plan_b"] = "改为固定机位推近，避免手持抖动 <Plan-B>。"
        units, rep = _check_pass(self, p)
        md, page = markdown(p, units, rep), sl.render_html(p, units, rep)
        self.assertIn("> **Plan B 拆镜预案**：若单镜动作漂移", md)
        self.assertIn("Plan B 拆镜预案　改为固定机位推近", md)
        self.assertIn("&lt;先定景再切近景&gt; &amp; 保留末态", page)
        self.assertIn("&lt;Plan-B&gt;", page)
        self.assertNotIn("Plan B", units[0]["video"])
        self.assertEqual(html_parity_check([u["video"] for u in units], page)[0], [])

        nhw_args = ("shotlist.py", ROOT / "evals/neutral_happywan_sample.json", "--source", ROOT / "evals/neutral_happywan_sample.txt")
        with _tmp_files({"plan.json": json.dumps(p, ensure_ascii=False), "src.txt": SOURCE_TEXT}) as d:
            out_md, out_h = d / "nested/md/board.md", d / "nested/html/same.html"
            cp = _run_script(*nhw_args, "--html-out", out_h, "--verify-html", out_h)
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
            self.assertTrue(out_h.is_file() and json.loads(cp.stdout)["veto"] == [])

            bad_h, blocked_h = d / "bad.html", d / "blocked.html"
            bad_h.write_text(read(out_h).replace("空间布局（", "篡改布局（", 1), encoding="utf-8")
            self.assertEqual(_run_script(*nhw_args, "--html-out", blocked_h, "--verify-html", bad_h).returncode, 1)
            self.assertFalse(blocked_h.exists())

            cp_mk = _run_script("shotlist.py", d / "plan.json", "--source", d / "src.txt", "--out", out_md, "--html-out", d / "nested/h2/b.html")
            self.assertEqual(cp_mk.returncode, 0, cp_mk.stdout + cp_mk.stderr)
            self.assertTrue(out_md.is_file() and (d / "nested/h2/b.html").is_file())

    def test_malformed_json_graceful_veto_and_no_pillow_fallback(self):
        p = _make_plan("neutral")
        p["assets"]["林夏"]["prompt"] = "3:4 竖版单人定妆照，平视正面，深蓝旧棉衣。"
        u, r = _check_pass(self, p)
        self.assertIn("3:4 竖版单人定妆照", sl.render_html(p, u, r))

        with _tmp_files({"C01林夏.png": "fake-png"}) as d:
            orig_img = sl.Image
            try:
                sl.Image = None
                thumbs = sl._build_html_thumbs(p, asset_dirs=[d])
                self.assertEqual(thumbs["林夏"]["status"], "no_pillow")
                self.assertIn("未安装 Pillow", thumbs["林夏"]["note"])
            finally:
                sl.Image = orig_img

        mutations = [
            lambda d: d["units"][0]["shots"][0].__setitem__("center", [50]),
            lambda d: d["units"][0]["shots"][0].__setitem__("heights", "bad"),
            lambda d: d["units"][0]["shots"][0].__setitem__("looks", [["林夏", "旧照"]]),
            lambda d: d["units"][0]["shots"][2]["acting"]["林夏"].pop("response"),
            lambda d: d["units"][0]["shots"][2]["steps"][1].__setitem__("speech", ["UNKNOWN_BEAT", "词"]),
            lambda d: d["units"][0].__setitem__("scene", "MISSING_SCENE"),
            lambda d: d["units"][0]["shots"][0].__setitem__("detail", {"林夏": "不存在变体"}),
            lambda d: d["units"][0]["shots"][0].__setitem__("steps", "bad"),
            lambda d: d["units"][0]["shots"][0].__setitem__("steps", [{"until": 2.0}]),
            lambda d: d["units"][0]["shots"][0]["steps"][0].__setitem__("until", "abc"),
            lambda d: d["units"][0]["shots"][0].__setitem__("visible", None),
            lambda d: d["units"][0]["shots"][0].__setitem__("detail", ["bad"]),
            lambda d: d["beats"][0].pop("quote"),
            lambda d: d["units"][0]["shots"][0]["steps"][0].__setitem__("changes", 123),
            lambda d: d["units"][0]["shots"][0].__setitem__("projection", {"gate_mm": "bad", "points": [[0, 0, 2]]}),
        ]
        for idx, mut in enumerate(mutations):
            bad = _make_plan("neutral")
            mut(bad)
            _, rep_m = compile_board(bad, SOURCE_TEXT)
            self.assertFalse(rep_m["pass_text"], (idx, rep_m))
            self.assertTrue(rep_m["veto"], (idx, rep_m))

    def test_regex_serialization_craft_summary_and_multilingual_speech(self):
        # Craft summary >3500 chars emits zero Goodhart warning
        p_big = copy.deepcopy(PHOTO)
        p_big["units"][0]["layout"] += "\n" + ("旧木桌与台灯映出暖色阴影与纸边肌理。" * 180)
        u_cs = _check_pass(self, p_big, SOURCE_TEXT)[1]["craft_summary"]["units"][0]
        self.assertGreater(u_cs["chars"], 3500)
        self.assertFalse(any("偏高" in o for o in u_cs["observations"]), u_cs["observations"])

        # PLACEHOLDER / Review.clean / _format_move_line / serialize_shot / pic_clean / OTS label
        p = _make_plan("neutral")
        p["units"][0]["shots"][0]["steps"][0]["action"] = "林夏与来人同上台阶后再同上山路，停步望向桌面"
        p["units"][0]["shots"][0].update(angle="对镜", size="中景")
        p["units"][0]["shots"][2].update(angle="过肩平拍", size="中近景")
        p["beats"][2]["quote"] = "我回来了。"
        u_p, r_p = _check_pass(self, p)
        self.assertIn("对镜中景", u_p[0]["shots"][0]["video"])
        html_p = sl.render_html(p, u_p, r_p)
        self.assertIn("（同上对白）", html_p)
        self.assertNotIn("同上英文对白", html_p)
        self.assertIn('data-plan="OTS"', html_p)

        p_bad = _make_plan("neutral")
        p_bad["units"][0]["shots"][0]["light"] = "同上"
        _check_veto(self, p_bad, "占位内容")

        rev = Review()
        rev.at("T")
        self.assertEqual(rev.clean("笃。笃。笃。", check_vague=False), "笃。笃。笃。")
        self.assertEqual(rev.clean("别走。别走。", check_vague=False), "别走。别走。")
        self.assertEqual(rev.clean("重复句。重复句。", check_vague=False), "重复句。")
        self.assertEqual(_format_move_line("固定机位", "画面清晰保持双人动作同清"), "固定机位，画面清晰保持双人动作同清")
        self.assertEqual(_format_move_line("固定机位", "清晰定格小满挑眉"), "固定机位，清晰定格小满挑眉")

        p_sd = _make_plan("Seedance 2.0")
        p_sd["units"][0]["shots"][0].update(angle="双人镜", size="中景", composition="林夏与旧照置于木桌前", looks=[["林夏", "旧照", "右"], ["林夏", "窗框", "右"]])
        u_sd, _ = _check_pass(self, p_sd)
        self.assertIn("双人中景", u_sd[0]["shots"][0]["video"])
        self.assertNotIn("双人镜中景", u_sd[0]["shots"][0]["video"])
        self.assertEqual(u_sd[0]["shots"][0]["video"].count("林夏面朝画右"), 1)

        p_gz = _make_plan("neutral")
        p_gz["assets"]["周远"] = {"kind": "image", "lock": "周远三十岁灰大衣", "file": "zhou.png", "role": "配角"}
        p_gz["units"][0]["shots"][0]["steps"][0]["action"] = "林夏视线钉向周远，停顿半拍等周远表态后再回望周远"
        _check_pass(self, p_gz)
        self.assertIsNotNone(re.search(sd20_lint.REL_DUR_PREFIX + r"$", "林夏停步陷入"))

        # Multilingual non-SAPI speech overrun & accented Latin preservation & cursor isolation
        for sample_line in ("안녕하세요 지금 바로 출발해야 합니다", "これはとても長いテスト台詞です確認してください", "1234567890"):
            p_ml = _make_plan("neutral")
            src_ml = SOURCE_TEXT.replace("我回来了。", sample_line)
            p_ml["beats"][2].update(quote=f"低声说：“{sample_line}”", line=sample_line)
            p_ml["units"][0]["shots"][2]["steps"][1] = {"until": 1.1, "action": "林夏抬头开口", "speech": ["C", sample_line], "delivery": "急促"}
            p_ml["units"][0]["shots"][2]["steps"][2] = {"until": 3.0, "action": "她定住看向前方"}
            _, rep_ml = compile_board(p_ml, src_ml)
            self.assertTrue(any("纸面口播严重超窗" in v for v in rep_ml["veto"]) and any("非中英或纯数字" in a for a in rep_ml["advisories"]), rep_ml)

        for accent_line in ("C'est déjà réglé.", "¿Cómo estás?", "naïve résumé"):
            p_ac = _make_plan("neutral")
            src_ac = SOURCE_TEXT.replace("我回来了。", accent_line)
            p_ac["beats"][2].update(quote=f"低声说：“{accent_line}”", line=accent_line)
            p_ac["units"][0]["shots"][2]["steps"][1] = {"until": 1.6, "action": "林夏抬头开口", "speech": ["C", accent_line], "delivery": "平静"}
            p_ac["units"][0]["shots"][2]["steps"][2] = {"until": 3.0, "action": "她定住看向前方"}
            _, rep_ac = _check_pass(self, p_ac, src_ac)
            self.assertFalse(any("非中英或纯数字" in a for a in rep_ac["advisories"]), rep_ac["advisories"])

        p_cur = _make_plan("neutral")
        p_cur["beats"][1]["quote"] = "这里有一处不存在的错字原文。"
        _, rep_cur = compile_board(p_cur, SOURCE_TEXT)
        self.assertTrue(any("B 原文缺失" in v for v in rep_cur["veto"]) and not any("C 原文缺失" in v for v in rep_cur["veto"]))

    def test_independent_audio_only_and_unified_pink_light(self):
        p = _make_plan("neutral", with_audio=True)
        for nm in ("林夏", "旧照", "房间"):
            p["assets"][nm].pop("file", None)
        u, r = _check_pass(self, p)
        self.assertEqual((r["veto"], u[0]["ref_meta"]["counts"]), ([], {"image": 0, "video": 0, "audio": 1}))
        self.assertTrue(any("音频参考缺少图像或视频输入" in e for e in check_ref_caps([0, 0, 1], (9, 3, 3), 12)))

        p_pl = _make_plan("Seedance 2.0")
        p_pl["units"][0]["shots"][0]["light"] = "午后明亮日光，空气洁净通透无雾"
        _, r_pl = compile_board(p_pl, SOURCE_TEXT)
        self.assertTrue(any("−4" in n and "负向排雾或排补光词" in n for n in r_pl["revise"]), r_pl["revise"])


class TestSd26AndSvgContracts(unittest.TestCase):
    def test_sd26_html_out_parity_overwrite_pure_text_and_svg_gate(self):
        sample_md = ROOT / "evals/sample_sd26_prompts.md"
        with _tmp_files() as td:
            out_html = td / "workorder_sd26.html"
            rc, res, err = _run_lint_cli("--mode", "sd26", sample_md, "--html-out", out_html)
            self.assertEqual((rc, res["errors"], res["units"], res["shots"], res["seconds"]), (0, [], 2, 6, 29.0), err)
            page = read(out_html)
            for needle in ('class="mode-sd26" data-platform="sd26"', "@图片1", "handoff-note", "待绑定本地素材", "视觉锁定与全局声场", '<span class="speech-spk">林穗</span>', '<span class="speech-spk">周叙</span>'):
                self.assertIn(needle, page)
            for ban in ('data-copy-text="@图片1', 'id="panel-state"', "first_frame", 'class="shot-audit"'):
                self.assertNotIn(ban, page)
            ad_keys = list(json.loads(re.search(r'<script type="application/json" id="assetDetailData">(.*?)</script>', page, re.S).group(1)).keys())
            self.assertEqual(sum(1 for k in ad_keys if "林穗" in k), 1, ad_keys)

            bound_md = read(sample_md).replace("## U-01", "## U-01\n\n1. @图片1 ← C01_周叙.png\n", 1)
            bound_page = sd20_lint.render_sd26_html(bound_md)
            self.assertIn('data-copy-text="C01_周叙.png"', bound_page)
            self.assertEqual(audit_sd26(bound_md, page=bound_page)["errors"], [])

            # Overwrite guard, --force, --html parity, standalone HTML audit
            rc_no, res_no, _ = _run_lint_cli("--mode", "sd26", sample_md, "--html-out", out_html)
            self.assertNotEqual(rc_no, 0)
            self.assertTrue(any("拒绝覆盖" in e for e in res_no["errors"]))
            self.assertEqual(_run_lint_cli("--mode", "sd26", sample_md, "--html-out", out_html, "--force")[0], 0)
            rc_v, res_v, _ = _run_lint_cli("--mode", "sd26", sample_md, "--html", out_html)
            rc_h, res_h, _ = _run_lint_cli("--mode", "sd26", out_html)
            self.assertEqual((rc_v, res_v["errors"], rc_h, res_h["errors"]), (0, [], 0, []))

        # SVG failure blocks --html-out write; relative single-unit SVG embeds; U-010 never matches U-01; honest checked list
        bad_svg = _svg('<text x="20" y="30" font-size="16">U-01 @图片1 leak.png</text>', vb="0 0 600 300")
        ok_svg = _svg('<text x="20" y="30" font-size="16">U-01 雾海木屋 · 12s·1镜</text>', vb="0 0 600 300")
        u010_svg = _svg('<text x="20" y="30" font-size="16">U-010 其他单元</text>', vb="0 0 600 300")
        with _tmp_files({"U-01_bad.svg": bad_svg, "pure.md": _SD26_PURE_TEXT_MD, "sub/location.svg": ok_svg, "U-010_other.svg": u010_svg}) as d:
            blocked = d / "blocked.html"
            rc_b, res_b, _ = _run_lint_cli("--mode", "sd26", sample_md, "--svg", d / "U-01_bad.svg", "--html-out", blocked)
            self.assertEqual((rc_b, "html_out" in res_b, blocked.exists()), (1, False, False))

            pure_h = d / "pure.html"
            rc_p, _, err_p = _run_lint_cli("--mode", "sd26", "pure.md", "--svg", "sub/location.svg", "--html-out", pure_h, cwd=d)
            self.assertEqual(rc_p, 0, err_p)
            page_p = read(pure_h)
            self.assertIn("纯文字提案，未绑定参考文件", page_p)
            self.assertIn("data:image/svg+xml;base64,", page_p)
            self.assertEqual(audit_sd26(_SD26_PURE_TEXT_MD, page=page_p)["errors"], [])

            two_md = _SD26_PURE_TEXT_MD + "\n## U-02（8s · 16:9）\n\n```text\n[视觉锁定]\n写实实拍质感。\n\n[单镜时间轴]\n[0-8s] 50mm近景固定机位，角色停步。<风声>。\n\n[全局声场与防脏字]\n无对白，无背景配乐。\n8秒。16:9。\n```\n"
            self.assertNotIn("data:image/svg+xml;base64,", sd20_lint.render_sd26_html(two_md, svg_paths=[d / "U-010_other.svg"]))

        rc_ign, res_ign, _ = _run_lint_cli("--mode", "sd26", sample_md, "--sapi", "--check-files", "--ratio", "9:16")
        self.assertEqual(rc_ign, 0)
        for bad_k in ("sapi", "check_files", "first", "ratio"):
            self.assertNotIn(bad_k, res_ign["checked"])
        self.assertTrue(any("--sapi" in w and "--check-files" in w for w in res_ign["review"]), res_ign)

    def test_sd26_linter_blind_spots_multiphase_and_cancelled_scope(self):
        # Dialogue & ordinary prose mentioning "视频编辑台" must not false-veto; out-of-scope keywords in prompt body veto
        dlg_blk = (
            "[参考主权声明]\n@图片1 — 主角外貌锁定。\n\n"
            "[视觉锁定]\n写实电影实拍质感，暖黄台灯自然照亮木桌，24fps实拍。\n\n"
            "[单镜时间轴]\n[0-10s] 50mm中景固定机位，@图片1 主角坐在视频编辑台前轻声道：{这两份证据完全互斥，绝非视频编辑能拼出来的。}\n\n"
            "[全局声场与防脏字]\n中文普通话对白清晰；安静室内底噪。无背景配乐。无字幕无水印。\n10秒。16:9。"
        )
        dlg_md = f"# 互斥证据 · 视频编辑室\n\n## U-01（10s · 16:9）\n\n```text\n{dlg_blk}\n```\n"
        self.assertEqual(audit_sd26(dlg_md)["errors"], [])
        dlg_page = sd20_lint.render_sd26_html(dlg_md)
        self.assertEqual((audit_sd26(dlg_page, is_html=True)["errors"], audit_sd26(dlg_md, page=dlg_page)["errors"]), ([], []))
        self.assertTrue(any("全模态参考范围" in e for e in audit_sd26(dlg_md.replace("24fps实拍。", "24fps实拍，首尾帧互斥。"))["errors"]))

        # Multi-phase single shot + spaced shot number + blind spots + technical parens exemption
        base = (
            "[参考主权声明]\n@图片1 — 锁定主角外貌。\n\n[视觉锁定]\n写实电影实拍质感，台灯暖光柔和自然。\n\n"
            "[单镜时间轴]\n[0-5s] 35mm中景，@图片1 主角推门步入。<木门轻响>。\n"
            "[5-16s] 摄影机缓推近至桌面，主角落座静默。<钟表轻响>。\n\n"
            "[全局声场与防脏字]\n无对白，安静室内底噪，无背景配乐；无字幕无水印。\n16秒。adaptive。"
        )
        ok = audit_sd26(_fenced(base))
        self.assertEqual((ok["errors"], ok["shots"], ok["seconds"]), ([], 1, 16.0), ok)
        p_plan, p_res, p_rep = sd20_lint._parse_sd26_units(_fenced(base))
        self.assertEqual((p_plan["ratio"], p_rep["shots"], float(p_rep["seconds"]), len(p_res[0]["shots"]), p_res[0]["shots"][0]["shot"]["angle"]), ("adaptive", 1, 16.0, 1, ""))

        spaced = base.replace("[单镜时间轴]", "[多镜头时间轴]").replace("[0-5s]", "[0-5s] 镜头 1（中景）：").replace("[5-16s]", "[5-16s] 镜头 2（近景）：")
        self.assertEqual((audit_sd26(_fenced(spaced))["errors"], len(sd20_lint._parse_sd26_units(_fenced(spaced))[1][0]["shots"])), ([], 2))
        self.assertEqual(audit_sd26(_fenced(base.replace("静默。", "静默。(35mm, F4) (L-cut)")))["errors"], [])

        for old, new, needle in (
            ("adaptive。", "2.39:1。", "不在 Seedance 2.6 枚举内"),
            ("16秒。adaptive。", "20秒。adaptive。", "末行时长尾注"),
            ("[5-16s]", "[7-16s]", "时间断裂"),
            ("主角落座", "@图片2 桌上怀表反光", "未在 [参考主权声明] 登记"),
            ("@图片1 — 锁定主角外貌。", "", "未在 [参考主权声明] 登记"),
            ("[单镜时间轴]", "[多镜头时间轴]", "多镜头时间轴"),
            ("静默。", "静默。(交响乐渐起)", "配乐圆括号"),
            ("无字幕无水印。", "无字幕无水印。(交响乐渐起)", "配乐圆括号"),
            ("推门步入", "承接上单元推门步入", "跨单元相对指代"),
            ("桌面", "北窗下桌面", "罗盘方位词"),
        ):
            self.assertTrue(any(needle in e for e in audit_sd26(_fenced(base.replace(old, new)))["errors"]), (needle, new))

    def test_dynamic_screen_vector_and_medium_shot_two_path(self):
        # 1) Scheme C dynamic screen vectors pass; static/bare gaze emit non-coercive cost=0 soft advisory
        for ok_act in (
            "①0至2.5秒利奥急刹盯向画右，拳头自画左击向画右刀手，林夏（参考音色）开口：{Hello world.}；②2.5至5.0秒她稳住呼吸。",
            "①0至2.5秒林夏视线切向画左文件，余光瞟向画右门缝，林夏（参考音色）开口：{Hello world.}；②2.5至5.0秒眼珠微滑向画左后她斜睨画左半拍。",
            "①0至2.5秒林夏转过头望向画左门缝，偏过头看向画右窗台，林夏（参考音色）开口：{Hello world.}；②2.5至5.0秒她慢慢抬起头望向画左，再转头朝画左望去。",
            "①0至2.5秒林夏伸手够向画左茶杯，探身抓起画左桌上的钥匙，陈默朝画右击出，林夏（参考音色）开口：{Hello world.}；②2.5至5.0秒她稳住呼吸。",
            "①0至2.5秒画左门外传来急促脚步声，画右窗外骤然闪过一道冷白车灯，林夏（参考音色）开口：{Hello world.}；②2.5至5.0秒她目光未移，嘴角平收。",
        ):
            e_d, w_d, _, _ = audit_unit(*_sample_unit(action=ok_act)[:2], strict_style=True)
            self.assertEqual((e_d, [x for x in w_d if "画面方位词" in x]), ([], []), ok_act)

        for static_act in (
            "①0至2.5秒林夏望向画左桌角，林夏（参考音色）开口：{Hello world.}；②2.5至5.0秒她稳住呼吸。",
            "①0至2.5秒利奥盯向画右门口，林夏（参考音色）开口：{Hello world.}；②2.5至5.0秒她稳住呼吸。",
            "①0至2.5秒林夏朝画左望去，林夏（参考音色）开口：{Hello world.}；②2.5至5.0秒她稳住呼吸。",
            "①0至2.5秒林夏立于画左桌旁，林夏（参考音色）开口：{Hello world.}；②2.5至5.0秒她稳住呼吸。",
            "①0至2.5秒她双目凝视画右窗外，一动不动，林夏（参考音色）开口：{Hello world.}；②2.5至5.0秒林夏保持望向画右不动。",
        ):
            e_s, w_s, _, _ = audit_unit(*_sample_unit(action=static_act)[:2], strict_style=True)
            self.assertEqual(e_s, [], static_act)
            self.assertTrue(any("动作栏含画面方位词" in x and "目光未移" in x and "软提示" in x for x in w_s), (static_act, w_s))
        self.assertIsNone(sd20_lint.DYNAMIC_SCREEN_VECTOR.search("林夏眸光定望画左不偏"))

        # End-to-end SD2.0 & neutral parity incl. independent acting block
        p_sd20 = _make_plan("Seedance 2.0", dialogue_rule="仅林夏开口")
        p_sd20["units"][0]["shots"][0]["steps"][0]["action"] = "林夏望向画左桌角，旧照静置画右桌角"
        p_sd20["units"][0]["shots"][0]["acting"]["林夏"]["response"] = "眼皮轻抬，余光瞟向画右门缝，下颌保持不动"
        p_sd20["units"][0]["shots"][2]["acting"]["林夏"]["response"] = "眸光定望画左不偏，唇线平收"
        _, rep_sd20 = _check_pass(self, p_sd20, SOURCE_TEXT)
        self.assertTrue(any("动作栏含画面方位词" in a and "目光未移" in a for a in rep_sd20["advisories"]))
        self.assertFalse(any("S1 微表演含画面方位词" in a for a in rep_sd20["advisories"]))
        self.assertTrue(any("S3 微表演含画面方位词" in a and "目光未移" in a for a in rep_sd20["advisories"]))

        p_nhw, src_nhw = _load_nhw()
        p_nhw["units"][0]["shots"][0]["steps"][1]["action"] = "林夏望向画左门框，低声立下交代"
        p_nhw["units"][0]["shots"][0]["acting"] = {"林夏": {"cue": "放稳怀表抬头瞬间", "response": "余光瞟向画右门缝，指节轻收"}}
        p_nhw["units"][0]["shots"][1]["acting"]["林夏"]["response"] = "眸光定望画左不偏，胸腔缓沉"
        _, rep_nhw = _check_pass(self, p_nhw, src_nhw)
        self.assertTrue(any("U-01-S01 动作步含静态画面方位词" in a and "目光未移" in a for a in rep_nhw["advisories"]))
        self.assertFalse(any("U-01-S01 微表演含静态画面方位词" in a for a in rep_nhw["advisories"]))
        self.assertTrue(any("U-01-S02 微表演含静态画面方位词" in a and "目光未移" in a for a in rep_nhw["advisories"]))

        # 2) Two-path medium-shot dialogue & wide-shot exemption on PROMPT_PATTERNS §4 live example
        pp = read(ROOT / "references/PROMPT_PATTERNS.md")
        m_ex = re.search(r"## 4\. Per-Shot Blocks & Field Responsibilities.*?```text\n(.*?)\n```", pp, re.S)
        self.assertIsNotNone(m_ex)
        ex_op = "【Unit U-01 操作员上传清单】\n文字提案，未绑定参考文件"
        ex_unit = (
            "多机位剪辑（multi-shot）。\n⚠️空间布局：\n- 场景与光照：书房长桌冷暗窗光配暖黄台灯。\n"
            "- 站位与静物：角色甲居画左面向画右，角色乙居画右面向画左。\n- 动线与构图边界：桌面居中摊开文件夹，镜头保持克制构图。\n"
            "⚠️本视频严格只有2个镜头，镜间清晰硬切。\n\n" + m_ex.group(1) + "\n\n"
            "风格：现代数字电影实拍质感。灯光：正午清亮窗光配走廊负补光。色彩：浅灰白墙与深蓝工牌点缀。镜头：电影定焦光学族。皮肤：自然真实肤质。表演：克制松弛。技术与物理：24fps，重力惯性自然，人物外观跨镜一致。\n"
            "环境活动：走廊深处偶有虚焦脚步掠过。音频：中文普通话对白清晰自然，医院走廊清亮短混响。音乐：无配乐。画面纯净，无字幕、水印与乱码。\n10秒。16:9。"
        )
        self.assertEqual(audit_unit(ex_op, ex_unit, ratio="16:9", acting_shots={2})[:2], ([], []))
        e_s, w_s, _, _ = audit_unit(ex_op, ex_unit, ratio="16:9", acting_shots=None)
        self.assertEqual(e_s, [])
        self.assertTrue(any("S1" in w and "中景顺时融演可留存" in w for w in w_s) and not any("S2" in w and "对白镜缺微表演" in w for w in w_s))
        self.assertEqual(audit_unit(ex_op, ex_unit.replace("双人中景", "双人全景", 1), ratio="16:9", acting_shots=None)[:2], ([], []))

        op, vid, _ = _sample_unit()
        vid_no_act = re.sub(r"\n⚠️⚠️⚠️微表演细节：\n- [^\n]+", "", vid)
        self.assertEqual(audit_unit(op, vid_no_act.replace("齐眼中近景", "齐眼全景"), strict_style=True)[:2], ([], []))
        self.assertTrue(any("对白镜缺微表演" in w for w in audit_unit(op, vid_no_act.replace("齐眼中近景", "齐眼中全景"), strict_style=True)[1]))

    def test_svg_cross_check_strict_svg_and_missing_blocking_svg(self):
        p2, src_nhw = _load_nhw()
        note_bad = _svg('<text x="20" y="30" font-size="16">U-01 空间调度 · 99s·9镜</text><text x="20" y="80" font-size="14">S09 越界镜 · 尾镜衔接 U-02</text>', vb="0 0 600 300")
        multi_ok = _svg('<text x="20" y="30" font-size="16">U-01 &amp; U-02 镜号与调度 13s·4镜</text><text x="20" y="80" font-size="14">U-01 · 9s·2镜 · 0–4.5s·1镜 · U-01-S01</text><text x="20" y="120" font-size="14">U-02 · 4s·2镜 · U-02-S02</text>', vb="0 0 800 300")
        multi_bad = _svg('<text x="20" y="30" font-size="16">U-01 &amp; U-02 合图 = 13s·4镜</text><text x="20" y="80" font-size="14">U-02-S09 越界</text>', vb="0 0 800 300")
        tricky = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 200">'
            '<defs><linearGradient id="unused-grad"><stop offset="0" stop-color="#fff"/></linearGradient></defs>'
            '<g transform="rotate(0)"><text x="275" y="40" font-size="16">超界零度旋转文字</text>'
            '<text x="20" y="90" font-size="14">重叠甲文本</text><text x="22" y="91" font-size="14">重叠乙文本</text></g>'
            '<text x="20" y="150" font-size="12">前文<tspan>中间<tspan>嵌套</tspan></tspan>尾随文本</text></svg>'
        )
        with _tmp_files({"note_bad.svg": note_bad, "multi_ok.svg": multi_ok, "multi_bad.svg": multi_bad, "tricky.svg": tricky}) as d:
            ce_note = cross_check_svg(audit_svg(d / "note_bad.svg")[2], plan=p2)
            self.assertTrue(any("S09" in e for e in ce_note) and any("99s·9镜" in e for e in ce_note), ce_note)
            w_multi = []
            self.assertEqual(cross_check_svg(audit_svg(d / "multi_ok.svg")[2], plan=p2, warnings_out=w_multi), [])
            self.assertTrue(any("多个主单元" in w for w in w_multi))
            self.assertTrue(any("U-02-S09" in e for e in cross_check_svg(audit_svg(d / "multi_bad.svg")[2], plan=p2)))

            # SD2.6 --svg CLI cross-check catches wrong duration & shot number
            rc_26, res_26, _ = _run_lint_cli("--mode", "sd26", ROOT / "evals/sample_sd26_prompts.md", "--svg", d / "note_bad.svg")
            self.assertEqual(rc_26, 1)
            self.assertTrue(any("99s·9镜" in e for e in res_26["errors"]) and any("S09" in e for e in res_26["errors"]))

            # rotate(0), tspan.tail, unused <defs>, --strict-svg escalation
            e_soft, w_soft, info_soft = audit_svg(d / "tricky.svg", strict=False)
            self.assertEqual((e_soft, info_soft["unused_defs"]), ([], ["unused-grad"]))
            self.assertTrue(info_soft["overflows"] >= 1 and info_soft["overlaps"] >= 1 and "前文中间嵌套尾随文本" in info_soft["joined_text"])
            self.assertTrue(any("未引用的 <defs>" in w for w in w_soft))
            rc_st, res_st, _ = _run_lint_cli("--svg", d / "tricky.svg", "--strict-svg")
            self.assertEqual(rc_st, 1)
            self.assertTrue(any("超出画布" in e for e in res_st["errors"]) and any("未引用的 <defs>" in e for e in res_st["errors"]))

        # Official SVG template passes --strict-svg cleanly; missing unit/shot warnings fire
        rc_tpl, res_tpl, _ = _run_lint_cli("--svg", ROOT / "templates/BLOCKING_SVG_TEMPLATE.svg", "--strict-svg")
        self.assertEqual((rc_tpl, res_tpl["errors"], res_tpl["review"], res_tpl["svg_checks"][0]["unused_defs"]), (0, [], [], []), res_tpl)

        w_no_u, w_miss_s = [], []
        cross_check_svg(_audit_svg_str(_svg('<text x="20" y="30" font-size="14">无单元编号</text>'))[2], plan=p2, warnings_out=w_no_u)
        cross_check_svg(_audit_svg_str(_svg('<text x="20" y="30" font-size="14">U-01 空间图 · 9s·2镜</text><text x="20" y="70" font-size="14">S01 主机位</text>'))[2], plan=p2, warnings_out=w_miss_s)
        self.assertTrue(any("未标注单元编号" in w for w in w_no_u) and any("S02" in w for w in w_miss_s))

        # Duplicate blocking_svg advisory + missing blocking_svg advisory vs --check-files hard veto
        p_dup = copy.deepcopy(p2)
        p_dup["units"][0]["blocking_svg"] = "shared_room.svg"
        p_dup["units"][1]["blocking_svg"] = {"file": "sub/shared_room.svg", "caption": "合图"}
        self.assertTrue(any("多个单元复用同一俯视调度图" in a for a in _check_pass(self, p_dup, src_nhw)[1]["advisories"]))

        p_msvg = _make_plan("neutral")
        p_msvg["units"][0]["blocking_svg"] = "nonexistent_map.svg"
        with _tmp_files({"plan.json": json.dumps(p_msvg, ensure_ascii=False), "src.txt": SOURCE_TEXT}) as d:
            cp_adv = _run_script("shotlist.py", d / "plan.json", "--source", d / "src.txt")
            self.assertEqual(cp_adv.returncode, 0)
            self.assertTrue(any("nonexistent_map.svg" in a for a in json.loads(cp_adv.stdout)["advisories"]))
            cp_err = _run_script("shotlist.py", d / "plan.json", "--source", d / "src.txt", "--check-files")
            self.assertEqual(cp_err.returncode, 1)
            self.assertTrue(any("俯视调度图文件缺失" in v for v in json.loads(cp_err.stdout)["veto"]))

    def test_sapi_pace_fast_and_eu_lang_detection(self):
        p = _make_plan("Seedance 2.0")
        p["pace"] = "fast"
        u, _ = _check_pass(self, p)
        seen_inputs = []

        def fake_probe(items):
            seen_inputs.extend(items)
            return [{"text": x["text"] if isinstance(x, dict) else x, "raw": 1.6, "active": 1.40, "status": "ok"} for x in items]

        with mock.patch.object(sd20_lint, "run_speech_probe", side_effect=fake_probe):
            errs_f, warns_f, meta_f = audit_sapi([u[0]["video"]], pace="fast")
            self.assertEqual((errs_f, meta_f["pace"]), ([], "fast"))
            self.assertTrue(all(isinstance(x, dict) and x.get("pace") == "fast" for x in seen_inputs))
            self.assertTrue(any("fast 快语速" in w for w in warns_f) and not any("净声余量偏紧" in w for w in warns_f))

            seen_inputs.clear()
            errs_n, warns_n, meta_n = audit_sapi([u[0]["video"]], pace="normal")
            self.assertEqual((errs_n, meta_n["pace"]), ([], "normal"))
            self.assertTrue(all(isinstance(x, str) for x in seen_inputs) and any("净声余量偏紧" in w for w in warns_n))

        if sys.platform == "win32":
            probe_in = json.dumps(["Bonjour, où est la gare ?", "Guten Tag, wie geht es dir?", "Hola amigo, muchas gracias.", "Please pour the tea at the café.", "Hello world."], ensure_ascii=False)
            cp_sp = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "scripts/speech_probe.ps1")],
                input=probe_in, capture_output=True, text=True, encoding="utf-8", check=True,
            )
            rows = json.loads(cp_sp.stdout)
            self.assertEqual([(r["status"], r.get("reason")) for r in rows[:3]], [("unmeasured", "unsupported_lang")] * 3, rows)
            for r_en in rows[3:]:
                self.assertTrue(r_en["status"] == "ok" and r_en["active"] > 0.2, r_en)

    def test_html_template_js_dom_runtime_and_xss(self):
        # Server-side render_html escapes malicious asset text
        p = _make_plan("neutral")
        p["assets"]["旧照"]["lock"] = "距镜 <15cm 的微距旧照，<img src=x onerror=alert(1)> 边缘微卷"
        p["assets"]["旧照"]["role"] = "P01 旧照参考（注意：<script>bad</script> 单格裁切）"
        u, r = _check_pass(self, p)
        html_out = sl.render_html(p, u, r)
        self.assertEqual(html_parity_check([x["video"] for x in u], html_out)[0], [])
        self.assertNotIn("<img src=x onerror=alert(1)>", html_out.split('<script type="application/json" id="assetDetailData">', 1)[0])

        node_bin = shutil.which("node")
        if not node_bin:
            return
        _, tpl_js = sl._load_html_assets()
        harness = r"""
const vm = require("vm");
const jsCode = process.env.MISE_TPL_JS;
function makeClassList(init = []) {
  const s = new Set(init);
  return {
    add: (...xs) => xs.forEach((x) => s.add(x)), remove: (...xs) => xs.forEach((x) => s.delete(x)),
    contains: (x) => s.has(x),
    toggle: (x, force) => { const on = force === undefined ? !s.has(x) : Boolean(force); on ? s.add(x) : s.delete(x); return on; },
  };
}
function makeEl(id, { cls = [], dataset = {}, textContent = "", value = "", selectorMap = {} } = {}) {
  const listeners = {};
  return {
    id, dataset: { ...dataset }, textContent, value, innerHTML: "", hidden: false, open: false, disabled: false,
    style: {}, classList: makeClassList(cls), _attrs: {}, _selectorMap: selectorMap,
    setAttribute(k, v) { this._attrs[k] = String(v); }, getAttribute(k) { return this._attrs[k] ?? null; },
    removeAttribute(k) { delete this._attrs[k]; },
    addEventListener(ev, fn) { (listeners[ev] ||= []).push(fn); },
    dispatch(ev, obj = {}) { (listeners[ev] || []).forEach((fn) => fn(obj)); },
    scrollIntoView() {}, showModal() { this.open = true; }, close() { this.open = false; },
    querySelector(sel) { return this._selectorMap[sel] || null; },
    querySelectorAll(sel) { return this._selectorMap[sel] || []; },
  };
}
const modalTitle = makeEl("modalTitle"), modalImgWrap = makeEl("modalImgWrap"), modalKv = makeEl("modalKv"), assetModal = makeEl("assetModal");
const searchInput = makeEl("searchInput"), filterStatus = makeEl("filterStatus"), filterCount = makeEl("filterCount");
const emptyState = makeEl("emptyState", { textContent: "无匹配镜头" });
const focusLabel = makeEl("focusLabel"), focusPrevBtn = makeEl("focusPrevBtn"), focusNextBtn = makeEl("focusNextBtn");
const panelAssets = makeEl("panel-assets", { cls: ["ledger-panel"] }), btnAssets = makeEl("btnAssets", { dataset: { ledgerTarget: "panel-assets" } });
const shot1 = makeEl("shot-U-01-S01", { cls: ["shot-entry"], dataset: { unit: "U-01", assets: "林夏" }, textContent: "雨夜放表" });
const shot2 = makeEl("shot-U-02-S01", { cls: ["shot-entry"], dataset: { unit: "U-02", assets: "铜怀表" }, textContent: "书房封条特写" });
const u1 = makeEl("unit-U-01", { cls: ["unit-block"], dataset: { unitId: "U-01" }, selectorMap: { ".shot-entry": [shot1] } });
const u2 = makeEl("unit-U-02", { cls: ["unit-block"], dataset: { unitId: "U-02" }, selectorMap: { ".shot-entry": [shot2] } });
const blkImg = makeEl("blkImg"); blkImg.src = 'data:image/svg+xml," onerror="x()'; blkImg.alt = '<img src=x onerror=alert(1)>';
const blkStage = makeEl("blkStage", { dataset: { openBlocking: "U-01", blockingTitle: "U-01 调度", blockingCaption: "景深 <15cm & <script>x</script>" }, selectorMap: { img: blkImg } });
const thumbScript = makeEl("assetThumbData", { textContent: JSON.stringify({ 'A"x': 'data:image/png;base64,AA" onerror="boom()' }) });
const detailScript = makeEl("assetDetailData", {
  textContent: JSON.stringify({
    'A"x': { code: "C01", file: 'a" onclick="x().png', thumbNote: "<15cm", caution: "<script>alert(1)</script>", role: "主角 & 证人", lock: "焦点 <20cm", units: ["U-01", "<b>U-02</b>"], prompt: "3:4 <img src=x onerror=1>" },
  }),
});
const byId = Object.fromEntries([modalTitle, modalImgWrap, modalKv, assetModal, searchInput, filterStatus, filterCount, emptyState, focusLabel, focusPrevBtn, focusNextBtn, panelAssets, u1, u2, thumbScript, detailScript].map((e) => [e.id, e]));
const docListeners = {}, root = makeEl("html"), body = makeEl("body", { dataset: { storageKey: "test-key" } }), store = {};
root.scrollHeight = 1000;
const document = {
  documentElement: root, body, getElementById: (id) => byId[id] || null,
  querySelector: (sel) => (sel.startsWith("#") ? byId[sel.slice(1)] || null : sel === '.blocking-stage[data-open-blocking="U-01"]' ? blkStage : null),
  querySelectorAll: (sel) => (sel === ".unit-block" ? [u1, u2] : sel === ".ledger-panel" ? [panelAssets] : sel === "[data-ledger-target]" ? [btnAssets] : []),
  addEventListener: (ev, fn) => { (docListeners[ev] ||= []).push(fn); }, createElement: () => makeEl("tmp"), execCommand: () => true,
};
vm.runInNewContext(jsCode, {
  document, window: { innerHeight: 800, scrollY: 0, addEventListener() {}, scrollTo() {} },
  localStorage: { getItem: (k) => store[k] ?? null, setItem: (k, v) => { store[k] = String(v); } },
  navigator: {}, console, setTimeout: () => {}, parseFloat, JSON, Object, Array, String, Boolean, Math, Date,
});
const fireClick = (m) => (docListeners.click || []).forEach((fn) => fn({ target: { closest: (s) => m[s] || null }, preventDefault() {}, stopPropagation() {} }));

fireClick({ "[data-open-asset]": { dataset: { openAsset: 'A"x' } } });
if (!assetModal.open || modalImgWrap.innerHTML.includes('onerror="boom()') || !modalImgWrap.innerHTML.includes("&quot;")) throw new Error("asset img XSS");
if (/<script|<img\s+src=x|<b>U-02<\/b>|data-copy-text="a"\s*onclick=/.test(modalKv.innerHTML)) throw new Error("asset kv XSS");
if (!modalKv.innerHTML.includes('data-copy-text="a&quot; onclick=&quot;x().png"') || !modalKv.innerHTML.includes('data-filter-asset="A&quot;x"') || !modalKv.innerHTML.includes("&lt;15cm")) throw new Error("asset attr escape");

fireClick({ "[data-open-blocking]": { dataset: { openBlocking: "U-01" } } });
if (/<script|src="data:image\/svg\+xml,"\s*onerror=|<img\s+src=x/.test(modalKv.innerHTML + modalImgWrap.innerHTML)) throw new Error("blocking XSS");
if (!modalImgWrap.innerHTML.includes('src="data:image/svg+xml,&quot; onerror=&quot;x()"') || !modalImgWrap.innerHTML.includes('alt="&lt;img src=x onerror=alert(1)&gt;"') || !modalKv.innerHTML.includes("&lt;15cm")) throw new Error("blocking attr escape");

fireClick({ "[data-ledger-target]": { dataset: { ledgerTarget: "panel-assets" } } });
if (!panelAssets.classList.contains("is-open")) throw new Error("ledger open");
fireClick({ "[data-filter-asset]": { dataset: { filterAsset: "铜怀表" } } });
if (panelAssets.classList.contains("is-open")) throw new Error("toggleLedger(false) close");
fireClick({ "[data-filter-asset]": { dataset: { filterAsset: "铜怀表" } } });
if (panelAssets.classList.contains("is-open")) throw new Error("toggleLedger(false) idempotent");

fireClick({ "[data-focus-unit]": { dataset: { focusUnit: "U-01" } } });
searchInput.value = "封条";
searchInput.dispatch("input");
if (filterCount.textContent !== "本单元命中 0 镜（全集 1 / 2）" || emptyState.hidden || !emptyState.textContent.includes("其他单元共命中 1 镜")) throw new Error("focus search sync");
console.log("JS_DOM_RUNTIME_OK");
"""
        cp_js = subprocess.run([node_bin, "-e", harness], capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, MISE_TPL_JS=tpl_js))
        self.assertEqual(cp_js.returncode, 0, cp_js.stdout + cp_js.stderr)
        self.assertIn("JS_DOM_RUNTIME_OK", cp_js.stdout)


class TestCharacterAssetLintV13(unittest.TestCase):
    def test_negative_block_isolation_panel3_scope_and_bare_head(self):
        self.assertEqual(cal.lint_track_b(_track_b(neg="负面清单：8K，masterpiece，高级感，美颜磨皮，格3出现头脸，CG，3D渲染。"), style="photoreal", layout="headless"), ([], []))
        self.assertTrue(any("8K" in e or "Buzzword" in e for e in cal.lint_track_a(_TRACK_A_PHOTO.replace("无字。", "8K 高级感。"), style="photoreal")[0]))
        self.assertTrue(any("bare head/face" in e for e in cal.lint_track_b(_track_b(neg="负面清单：美颜磨皮，禁止头脸，CG，3D渲染。"), style="photoreal", layout="headless")[0]))

        cheat_b = (
            "3:4竖版2x2角色四视图。\n- 格 1（左上）：正面脸部，颈部裁切，完全出框，空手，等比缩放，灵活留白。\n"
            "- 格 2（右上）：放松自然正侧面。\n- 格 3（左下）：半身特写，女子手持长剑挥舞。\n"
            "- 格 4（右下）：全身背面，显示大小各自独立。\n哑光皮肤质感，皮肤通透。\n负面清单：美颜磨皮，CG，3D渲染。"
        )
        self.assertTrue(cal.lint_track_b(cheat_b, style="photoreal", layout="headless")[0])
        self.assertTrue(cal.lint_track_b(cheat_b.replace("- 格 3（左下）：", "- 格3"), style="photoreal", layout="headless")[0])
        en_cheat = (
            "3:4 vertical 2x2 four-view character sheet.\nCORE VISUAL SPECIFICATION:\n- BODY: arms hanging naturally at sides, empty hands.\n"
            "- PANEL 1: eye-level face front.\n- PANEL 2: natural relaxed side profile.\n"
            "- PANEL 3: cropped at the neck with head and face completely out of frame, right hand holding a long sword, uniformly scaled with flexible margins.\n"
            "- PANEL 4: full-body rear view, independent display scale.\nSTUDIO PRESENTATION: natural skin texture with matte finish."
        )
        self.assertTrue(any("empty hands" in e for e in cal.lint_track_b(en_cheat, style="photoreal", layout="headless")[0]))
        nat_b = (
            "3:4 竖版 2×2 四视图角色设定卡。\n- 格 1（左上）：正脸。\n- 格 2（右上）：放松自然正侧面。\n"
            "- 格 3（左下）：齐颈裁切无人物头脸，纯服装正面与背面结构，双手空手垂侧，按统一比例缩放并保留灵活留白。\n"
            "- 格 4（右下）：全身背面，各自独立展示大小。\n哑光皮肤质感，皮肤通透。"
        )
        self.assertEqual(cal.lint_track_b(nat_b, style="photoreal", layout="headless")[0], [])

    def test_deep_skin_diverse_hair_2d_tail_strip_and_batch_median(self):
        zh_deep = (
            "3:4 竖版单人定妆肖像，平视近正面，取景从完整发顶至大腿中段，肩背舒展，双眼自然睁开。"
            "34岁深棕肤色女性，高颧骨鹅蛋脸，深黑紧实脏辫与贴头辫收束后颈。身着哑光石板灰短夹克配拉丝银白铝扣。"
            "中浅灰无缝背景，左前柔和侧前光，深棕肤色保留健康自然的柔和镜面高光，皮肤通透，近景受光处见细腻皮纹，画面干净锐利。单人单幅无字。"
        )
        en_deep = (
            "3:4 vertical single-subject casting portrait, eye-level near-front view, framing from top of head to upper chest, "
            "30-year-old deep-skinned female engineer with tight natural coils and sharp fade at temples, sculpted cheekbones, defined jawline, straight nose bridge, dark brows, warm focused eyes, "
            "wearing structured charcoal canvas jacket over cream knit, matte metal buttons, seamless mid-gray backdrop, soft broad front-side key light, "
            "natural skin texture with soft specular rolloff. Single subject, no text."
        )
        self.assertEqual(cal.lint_track_a(zh_deep, style="photoreal"), ([], []))
        self.assertEqual(cal.lint_track_a(en_deep, style="photoreal"), ([], []))
        e_miss, w_miss = cal.lint_track_a(en_deep.replace(", natural skin texture with soft specular rolloff", ""), style="photoreal")
        self.assertEqual(e_miss, [])
        self.assertTrue(any("skin" in w or "specular" in w for w in w_miss), w_miss)

        # 2D flat-backdrop tail stripping & batch median richness decay (n=3, 4, 5)
        self.assertNotIn("无透视平底", cal._strip_track_a_studio_tail("3:4 竖版单人定妆立绘，21岁青年，纯色极浅米白无透视平底背景，干净赛璐璐平涂。"))
        long_b = _TRACK_A_PHOTO.replace("中浅灰无缝背景", "袖口细微磨损、双排暗纹织料与天然牛角扣纹理清晰可辨，肩线自然贴合，衣领内衬斜纹织物、下摆走线与锁边针脚细腻真实。中浅灰无缝背景")
        short_b = "3:4 竖版单人定妆肖像，平视近正面，取景从完整发顶到上胸，25岁女子黑短发穿蓝衣。中浅灰无缝背景，左前柔光，哑光皮肤质感，皮肤通透。单人单幅无字。"
        for batch, expect_char in (([long_b, short_b, short_b], "Char 2"), ([long_b, short_b, short_b, long_b], "Char 2"), ([long_b, short_b, short_b, short_b, long_b], "Char 3")):
            _, bw = cal.lint_batch_track_a(batch, style="photoreal")
            self.assertTrue(any("richness decay" in w.lower() and expect_char in w for w in bw), (len(batch), bw))


class TestDocsAndBenchmarkContracts(unittest.TestCase):
    def test_golden_fixtures_end_to_end(self):
        # 1) 16:9 daylight 2D comedy golden fixture
        p2d = json.loads(read(ROOT / "evals/daylight_2d_comedy_sample.json"))
        src2d = read(ROOT / "evals/daylight_2d_comedy_sample.txt")
        u2d, r2d = _check_pass(self, p2d, src2d)
        self.assertEqual((r2d["minimum"], r2d["veto"], r2d["revise"], r2d["advisories"]), (100, [], [], []), r2d)
        self.assertIn("脱口而出，语速明快连珠炮：", u2d[0]["video"])
        for ban in ("焦点落在画面清晰", "焦点落在清晰定格", "180° 安全轴"):
            self.assertNotIn(ban, u2d[0]["video"])
        html2d = sl.render_html(p2d, u2d, r2d)
        self.assertIn('data-plan="OTS"', html2d)
        self.assertNotIn('<span class="sep" aria-hidden="true">·</span><span></span>', html2d)
        self.assertEqual(html_parity_check([x["video"] for x in u2d], html2d)[0], [])

        # 2) Neutral/HappyWan golden fixture (incl. Windows SAPI & inline vs separate acting mix)
        nhw, nhw_src = _load_nhw()
        self.assertTrue(nhw.get("notes") and nhw["units"][0].get("plan_b"))
        self.assertIsNone(nhw["units"][0]["shots"][0].get("acting"))
        self.assertIsInstance(nhw["units"][0]["shots"][1].get("acting"), dict)
        u_nhw, r_nhw = _check_pass(self, nhw, nhw_src, use_sapi=(sys.platform == "win32"))
        self.assertEqual((r_nhw["minimum"], r_nhw["veto"], r_nhw["revise"]), (100, [], []), r_nhw)
        self.assertNotIn("同上英文对白", sl.render_html(nhw, u_nhw, r_nhw))

        # 3) SD2.0 golden fixture (lint + character_asset_lint Track A CLI)
        rc20, d20, _ = _run_lint_cli(ROOT / "evals/sample_sd20_prompts.md", "--ratio", "9:16")
        self.assertEqual((rc20, d20["errors"], d20["review"], d20["units"]), (0, [], [], 2), d20)
        cp_ca = _run_script("character_asset_lint.py", "--mode", "track_a", "--style", "photoreal", "--json", ROOT / "evals/sample_sd20_prompts.md")
        self.assertEqual(cp_ca.returncode, 0, cp_ca.stdout + cp_ca.stderr)
        d_ca = json.loads(cp_ca.stdout)
        self.assertEqual((d_ca["blocks"], d_ca["errors"], d_ca["warnings"]), (1, [], []), d_ca)

        # 4) evals.json file attachment & photo.json voice cleanliness
        self.assertFalse(PHOTO["voices"]["林夏"].endswith(("，", ",")))
        evs = {it["id"]: it for it in json.loads(read(ROOT / "evals/evals.json"))["evals"]}
        self.assertEqual(evs[1]["files"], ["evals/photo.txt"])
        self.assertTrue((ROOT / evs[1]["files"][0]).is_file())

    def test_spec_demos_executable_and_budget_compliant(self):
        # 1) SEEDANCE_26_PRODUCTION_SPEC.md §5.1 + §5.2 demos pass audit_sd26 & render_sd26_html cleanly
        spec26 = read(ROOT / "references/SEEDANCE_26_PRODUCTION_SPEC.md")
        res26 = audit_sd26(spec26, is_html=False)
        self.assertEqual((res26["units"], res26["shots"], res26["seconds"], res26["errors"], res26["review"]), (2, 3, 20.0, [], []), res26)
        html26 = sd20_lint.render_sd26_html(spec26)
        prompts26 = [b for b in FENCE.findall(spec26) if any(h in b for h in sd20_lint._SD26_HDR_KEYS)]
        self.assertEqual(html_parity_check(prompts26, html26)[0], [])
        for req in ("6图·1视·1音", ">视</span>", "handoff-note", "无缝转场单镜示范"):
            self.assertIn(req, html26)
        for ban in ("@图片3 全模态参考", '<span class="sep" aria-hidden="true">·</span><span></span>'):
            self.assertNotIn(ban, html26)
        u2_html = html26.split('id="unit-U-02"', 1)[1]
        self.assertIn("35mm", u2_html.split("shot-body", 1)[0])
        self.assertNotIn('data-plan="OTS"', u2_html.split("shot-body", 1)[0])
        self.assertNotIn("本视频为单一连续长镜头", u2_html.split("全局声场", 1)[0])
        self.assertEqual(
            sd20_lint._SD26_REF_LINE_RE.findall("  @图片1 — 锁定周叙。\n- @图片2 — 深夜长廊；@图片3 — 清晨大厅。"),
            [("图片", "1", "锁定周叙。"), ("图片", "2", "深夜长廊"), ("图片", "3", "清晨大厅。")],
        )

        # 2) PROMPT_PATTERNS §4/§5.4 demo lines stay within actable speech rate <= 4.5 chars/s
        pp = read(ROOT / "references/PROMPT_PATTERNS.md")
        hits = re.findall(r"②(\d+(?:\.\d+)?)至(\d+(?:\.\d+)?)秒[^{}\n]+\{([^{}\n]+)\}", pp)
        self.assertGreaterEqual(len(hits), 3)
        for s0, s1, line_txt in hits:
            self.assertLessEqual(len(re.findall(r"[\u4e00-\u9fff]", line_txt)) / (float(s1) - float(s0)), 4.5, (line_txt, s0, s1))

        # 3) CHARACTER_ASSET_DESIGN §4.3/§4.4 negative token budgets stay within 10..15 items
        cad_full = read(ROOT / "references/CHARACTER_ASSET_DESIGN.md")
        for sec_hdr in ("### 4.3", "### 4.4"):
            m_b = re.search(rf"{re.escape(sec_hdr)}.*?```text\n(.*?)\n```", cad_full, re.S)
            self.assertIsNotNone(m_b, sec_hdr)
            _, neg_toks = cal._extract_negative_tokens(m_b.group(1))
            self.assertTrue(10 <= len(neg_toks) <= 15, (sec_hdr, len(neg_toks), neg_toks))

    def test_docs_links_routing_slices_and_redlines(self):
        all_docs = [ROOT / "SKILL.md", ROOT / "README.md"] + sorted((ROOT / "references").glob("*.md")) + sorted((ROOT / "templates").glob("*.md"))
        # 1) All markdown links and explicit § section references must resolve across the entire skill
        for doc_path in all_docs:
            txt = read(doc_path)
            for ban in ("实人脸风控", "写实真人人脸风控"):
                self.assertNotIn(ban, txt, doc_path.name)
            for m in re.finditer(r"\[([^\]]+)\]\(([^)#]+\.md)\)", txt):
                lbl, rel_tgt = m.group(1), m.group(2)
                tgt = (doc_path.parent / rel_tgt).resolve()
                self.assertTrue(tgt.is_file(), (doc_path.name, rel_tgt))
                for sr in re.findall(r"§([一二三四五六七八九十]+|\d+(?:\.\d+)?)", lbl):
                    tgt_txt = read(tgt)
                    pat = rf"(?:^#{{1,6}}\s+{re.escape(sr)}\b|^\s*{re.escape(sr.split('.')[1])}\.\s)" if "." in sr else rf"^#{{1,6}}\s+{re.escape(sr)}[、.\s]"
                    self.assertIsNotNone(re.search(pat, tgt_txt, re.M), (doc_path.name, lbl, rel_tgt, sr))

        # 2) SKILL.md byte budget, discovery keywords, and dynamic line-range routing slices
        skill_txt = read(ROOT / "SKILL.md")
        self.assertLess(len(skill_txt.encode("utf-8")), 17500)
        for kw in ("storyboard", "shotlist", "blocking", "casting"):
            self.assertIn(kw, skill_txt[:500].lower())
        cad_lines = read(ROOT / "references/CHARACTER_ASSET_DESIGN.md").splitlines()
        html_lines = read(ROOT / "templates/HTML_TEMPLATE.md").splitlines()

        def _slice(lines, ranges):
            return "\n".join("\n".join(lines[s - 1:e]) for s, e in ranges)

        for label, txt in (("SKILL.md", skill_txt), ("CHARACTER_ASSET_DESIGN.md", "\n".join(cad_lines[:10]))):
            m_ta = re.search(r"Track A[^；\n]*?约\s*L(\d+)[–-]L(\d+)[/、]L(\d+)[–-]L(\d+)", txt)
            m_tb = re.search(r"Track B[^）\n]*?约\s*L(\d+)[–-]L(\d+)[/、]L(\d+)[–-]L(\d+)", txt)
            self.assertTrue(m_ta and m_tb, label)
            ta_txt = _slice(cad_lines, [(int(m_ta.group(1)), int(m_ta.group(2))), (int(m_ta.group(3)), int(m_ta.group(4)))])
            tb_txt = _slice(cad_lines, [(int(m_tb.group(1)), int(m_tb.group(2))), (int(m_tb.group(3)), int(m_tb.group(4)))])
            for req in ("## 一、", "## 二、", "## 三、", "### 3.3", "TRACK_A_HANDOVER_海伦:", "## 五、交付前自检与预检"):
                self.assertIn(req, ta_txt, (label, req))
            self.assertNotIn("## 四、轨道 B", ta_txt, label)
            for req in ("## 四、轨道 B", "### 4.3", "### 4.4", "## 六、换装", "character_lock_<name>:"):
                self.assertIn(req, tb_txt, (label, req))

        m_ht = re.search(r"HTML_TEMPLATE.*?约\s*L(\d+)[–-]L(\d+)", skill_txt)
        self.assertIsNotNone(m_ht)
        ht_slice = _slice(html_lines, [(int(m_ht.group(1)), int(m_ht.group(2)))])
        self.assertTrue("## 5." in ht_slice and "## 6. Embedded Offline Stylesheet" not in ht_slice)

        # 3) Anti-Goodhart & deprecated-term redlines
        for doc_rel in ("references/PROMPT_DENSITY.md", "references/FINAL_QUALITY_GATE.md"):
            txt = read(ROOT / doc_rel)
            for ban in ("2,500", "2500", "3,000", "3000", "3500"):
                self.assertNotIn(ban, txt, (doc_rel, ban))
        for doc_rel in ("references/PROMPT_TEMPLATE_ASSET_EXPANSION.md", "references/SCENE_ASSET_DESIGN.md", "references/PROP_ASSET_DESIGN.md", "references/CHARACTER_ASSET_DESIGN.md"):
            txt = read(ROOT / doc_rel)
            self.assertTrue("四级分层" not in txt and "L1–L4" not in txt, doc_rel)
        ev_raw = read(ROOT / "evals/evals.json")
        self.assertTrue("H1 闸口" not in ev_raw and "H2 闸口" not in ev_raw)


if __name__ == "__main__":
    unittest.main()
