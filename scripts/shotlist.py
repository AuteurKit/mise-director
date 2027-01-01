"""Compile a grounded director's plan. Reject incomplete boards before writing deliverables."""
# SPDX-License-Identifier: MIT
# Provenance: mise-director v1.3.0 | Author: AuteurKit | Source: https://github.com/AuteurKit/mise-director
__author__ = "AuteurKit"
__version__ = "1.3.0"
__license__ = "MIT"
__source__ = "https://github.com/AuteurKit/mise-director"

import argparse
import base64
import collections
import copy
import difflib
import html as html_lib
import io
import json
import math
import re
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

from sd20_lint import (
    ABSTRACT_POS, BRANCH_LEAK_RE, COMPASS, CROSS_UNIT_REF, FENCE, LEAK,
    SPOKEN, VALID_MEDIUMS, VERTICAL_TILT_RE, apply_speech_norm, audit_unit,
    check_ref_caps, check_style_policy, classify_sapi_margin, collapse,
    collect_svg_files, html_parity_check, joins_line, parse_speech_norm, read,
    resolve_svg_file, run_speech_probe, scan_shot_common,
)

NEUTRAL_REF_RE = re.compile(r"参考(?:图|视频|音频)(\d+)")
AT_HANDLE_RE = re.compile(r"(?<![A-Za-z0-9._%+-])@([^\s（()）“”\"'’「」『』【】\[\]—–：:，,。；;！？!?、+]+)")
SD20_SYMBOL_RE = re.compile(r"[\{\}<>⚠️]|" + AT_HANDLE_RE.pattern)
SD20_SYMBOL_ALLOW_AT_RE = re.compile(r"[\{\}<>⚠️]")
EXPLICIT_FOCUS_RE = re.compile(
    r"焦点(?:稳?(?:落|锁|聚|定|停|跟|收)|全程|始终|先|由|从|随|顺|转|切|拉|移|在|对准|锁定|聚焦|贴紧)"
    r"|(?:焦面|落焦)(?:稳?(?:落|锁|聚|定|停|在|由|从|移|拉|切))"
    r"|(?:跟焦|锁焦|合焦|定焦于|聚焦于)(?:至|到|向|于|在)[^，。；\n]{1,24}|全镜深焦|前后景深(?:通清|同清|清晰)"
    r"|(?:由|从)[^，。；\n]{1,24}(?:拉焦|移焦|切焦|换焦|顺焦)(?:至|到|向|掠向)[^，。；\n]{1,24}"
    r"|(?:由|从)[^，。；\n]{1,24}(?:至|到|向)[^，。；\n]{1,24}(?:拉焦|移焦|切焦|换焦|顺焦)"
)
RACK_FOCUS_CUE_RE = re.compile(r"移焦|拉焦|切焦|换焦|再落|转落|转向|转至|顺抬至|掠向|拉向|收至")
ABSOLUTE_FOCUS_PRED_RE = re.compile(
    r"^(?:(?:移|拉|切|换|转|顺|跟|合|聚|锁)焦|定焦(?!镜头|光学|镜片|定焦)|稳?落(?:在|于)"
    r"|保持(?:清晰|锐利|跟焦|深焦|合焦|对焦)|贯穿(?:前后|全镜|景深)"
    r"|随[^，。；\n]{1,12}(?:跟焦|保持清晰|保持锐利|保持跟焦|移焦|拉焦|转焦|换焦)"
    r"|(?:始终|全程)(?:落[在于]|锁焦|跟焦|对焦|合焦|清晰))"
)
CLAUSE_FOCUS_PRED_RE = re.compile(
    r"^(?:先(?:落(?!地|泪|下|叶)|锁|聚|定|停|跟|收|对准|在|由|从)|稳落|锁(?:定|在|于|住)|定(?:在|于)"
    r"|停(?:在|落|留|驻|于)|聚(?:焦|于|在|合)|贴(?:紧|合|于)|紧跟|对准|(?:转|切|拉|移|顺)(?:落|至|到|向)"
    r"|(?:始终|全程)(?:落|锁|停|跟|保持|对准|在))"
)
NO_FACE_FRAMING_RE = re.compile(
    r"背影|背对|背身|背朝|侧背|全身背面|人物背面|背面(?:跟拍|拍|视角|构图|镜头)|剪影|后脑|后背|大远景|远景|全景|帽檐|头盔|面具|蒙面|遮面|遮脸|主观|POV|第一人称|手部(?:特写|近景|局部)|脚部(?:特写|近景|局部)|纯手部|纯脚部|局部特写",
    re.I,
)
PURE_ABSTRACT_ACTING_RE = re.compile(
    r"^(?:非常|极其|极度|十分|特别|很|太|有点|略微|充满|感到|显得|表现得|显得很|十分地?)?"
    r"(?:激动|愤怒|伤心|难过|开心|高兴|悲伤|绝望|害怕|恐惧|紧张|焦虑|震惊|惊讶|痛苦|委屈|欣慰|悲痛欲绝|怒火中烧|心如刀割|情绪崩溃|崩溃|失落|冷漠|平静|犹豫|困惑|疑虑|动容|震撼|感动|愧疚|得意|狂喜|哀恸|悲愤|惊慌)[。！!.]*$"
)
EMPTY_STATIC_ACTING_RE = re.compile(
    r"^(?:在原地|在那里|在那儿|静静地?|默默地?|只是|一直|仍|依然|继续)?"
    r"(?:(?:站着|站在原地|站在那里|站着不动|站立|坐着|坐在原地|坐着不动|躺着|原地不动|低头|抬头)(?:说话|开口|发声|张口|讲话|回应|说道|开口说|看着)?"
    r"|说话|开口|发声|张口|讲话|回应|说道|开口说|看着)[。，,！!.？?]*$"
)
GAZE_CUE_RE = re.compile(r"背对|背影|背身|面向|朝向|朝画|面朝|望向|盯向|钉向|看向|注视|直视|斜视|俯瞰|俯视|仰望|仰视|平视|侧脸|视线|目光|凝视|回望|对望|深望")
CUT_TRANSITION_RE = re.compile(
    r"(?:柔切|匹配切|动作切|视线切|声桥切|叠化|溶切|渐隐|切至|切入(?:镜头|近景|特写|大特写|中近景|中全景|中景|全景|远景|反打|下一?镜|画面)|转切|推切|跳切|硬切)"
)
_SELF_FOCAL_PRED_RE = re.compile(
    r"^(?:(?:全程|始终)?(?:跟焦|锁焦|合焦|移焦|拉焦|切焦|换焦|顺焦|对焦|定焦(?!镜头|光学|镜片|定焦))"
    r"|(?:画面(?:全程|始终)?|全程|始终)?清晰(?:保持|呈现|定格))"
)
DOF_OPENER_RE = re.compile(r"^(?:极?浅景深|中浅景深|中深景深|大景深|深景深)")
FOCAL_MM_RE = re.compile(r"(\d+(?:\.\d+)?(?:[-–—~]\d+(?:\.\d+)?)?)\s*mm", re.I)
VAGUE = re.compile("电影感拉满|气氛到位|非常震撼|极其紧张|适当运镜|充满故事感|强烈情绪|富有感染力|高级感")
PLACEHOLDER = re.compile(
    r"待填|待定|(?<![如合一共连陪协不])同上(?!次|车|前|衣|楼|班|台|阶|山|岸|路)|参考前文|按需填写|(?<![A-Za-z0-9_])(?:TBD|TODO|XXX)(?![A-Za-z0-9_])|任选|自行发挥|\\n"
)
_MOVE_PHASE_RE = re.compile(
    r"(?:随后|而后|接着|继而|然后|→|后转为|再转为|转为|后改为|再改为|改为|切回|渐停为|停为|收稳成|稳住成|即刻|随即转?|便转为|遂转为)"
    r"|见[^，。；\n]{1,10}(?:即刻|即|便|遂)"
    r"|(?<=秒)[，。；]\s*(?!同时|伴随)"
    r"|[，。；]\s*(?=(?:②|③|④|步骤[②③④]|于?\s*\d+(?:\.\d+)?秒|第\d+(?:\.\d+)?秒|\d+(?:\.\d+)?(?:至|到|-|–|—)\d"
    r"|再[^\s，。；]{0,3}(?:推|拉|摇|移|跟|升|降|甩|环)|待|当|随着|片刻后"
    r"|(?!同时|伴随|前后|向后|往后|退后|身后|背后)[^\s，。；]{1,6}(?<!前|向|往|退|身|背|随)后(?!拉|退|撤|仰|倾|移|摇|坐|靠|视|景)"
    r"|至[^\s，。；]{1,6}|到镜尾|后半[拍段]|下半[拍段]"
    r"|(?!同时|伴随|并)[^\s，。；]{1,8}(?<!顺|方|轻|随)(?:即|便|遂)))"
    r"|(?<=[^前向往退身背随，。；\s]后)(?=[^\s，。；]{0,4}(?:推近|推进|拉远|跟拍|横移|摇摄|环绕|甩镜|升降|拉升|垂降|固定机位|锁定机位))"
)
_SUBJECT_INFRAME_MOVE_RE = re.compile(
    r"(?:人群|路人|行人|身影|黑影|车辆|车流|车影|背影|角色|前景|后景|背景|门外|窗外|光影|雨幕|烟雾|船头|车头|列车|电梯门|铁门)[^，。；\n]{0,12}(?:横移|推近|推进|拉远)"
)
_MIRROR_MEDIA_RE = re.compile(
    r"镜面|镜中|后视镜|倒影|反光镜|落地镜|梳妆镜|镜子|玻璃反光|橱窗反光|车窗反光|玻璃映出|橱窗映出|车窗映出|水面映出|倒映"
)
_RULE_B_MIRROR_RE = re.compile(r"(?<!禁写)(?<!禁用)(?<!严禁)(?<!不要)(?<!不可)(?<!勿写)(?<!非)左右镜像")
_FULLBODY_SAFE_RE = re.compile(
    r"全身(?:湿透|发抖|颤抖|紧绷|僵硬|失力|发冷|淋湿|泥泞|血迹|焦黑|剧震|一震|发凉|起鸡皮)"
    r"|(?:不含|不拍|不带|不收|未拍|无)[^，。；）]{0,6}全身|全身[^，。；）]{0,8}(?:留在画外|出画|不入画|未入画|虚影|倒影)"
)

SCHEMA_KEYS = {
    "plan": set(
        "title model ratio seconds scenes assets voices beats units medium fps no_music dialogue_rule "
        "speech_norm span post_nodes min_seconds max_seconds max_total_refs max_slots max_total_slots "
        "max_chars ref_syntax micro_acting_mode require_style integer_unit_seconds pairs strict_style "
        "profile_required frontmatter notes object_only proposal_only pace montage_order".split()
    ),
    "profile": set(
        "model ratio version sapi strict_style medium fps no_music speech_norm min_seconds max_seconds "
        "max_total_refs max_slots max_total_slots max_chars ref_syntax micro_acting_mode require_style "
        "integer_unit_seconds pairs object_only proposal_only pace project name notes description updated".split()
    ),
    "scene": set("where conflict turn look asset opening mood sensory_contrast".split()),
    "asset": set("kind lock unit_locks file role for voice_desc details conflicts text_only_reason prompt".split()),
    "beat": set("id scene quote speaker line".split()),
    "post_node": set("shot unit type spec handoff".split()),
    "unit": set(
        "id scene seconds layout shots style plot_overview plan_b blocking_svg object_only "
        "transition carry reset_scene one_shot extra_scenes 技术与物理 音频".split()
    ),
    "blocking_svg": {"file", "caption"},
    "shot": set(
        "owns continues j_cut visual_insert seconds size angle lens composition center heights move "
        "focus reason purpose light cut cut_on plan_b visible offscreen detail axis screen screen_end "
        "moved looks bridge in out steps faces acting read_point no_face_reason intentional_repeat projection".split()
    ),
    "projection": set("gate_mm points sensor_w_mm sensor_h_mm gate_axis".split()),
    "step": set("action from until sfx speech delivery changes pace".split()),
    "acting": {"cue", "response"},
}
VALID_LOOK_DIRS = ("左", "右", "上", "下", "前", "后", "镜头", "镜中")
NON_OPTICAL_MEDIUMS = ("2d", "painterly", "stylized")
BASE_SIZES = ("大远景", "远景", "中全景", "全景", "中近景", "中景", "大特写", "微距", "特写", "近景")
SHOT_TEXT = "size angle composition move focus reason purpose light".split()
NON_VISUAL_SHOT_FIELDS = {"reason", "purpose", "cut"}
WEIGHTS = {"剧本": 20, "导演": 15, "构图": 15, "连续": 15, "动作": 12, "视频": 18, "表达": 5}
_TERM_LEAD_STOP = set("的了着在与和及向从自于为被把将以由至到对让给但却而并且也仍已刚正再一不无有是里中旁边侧尾处时瞬间秒个只道声句步半两三四五全各每其这那她他它们")
_TERM_TAIL_STOP = _TERM_LEAD_STOP | set("上下前后内外") - set("尾")
_TERM_STOPWORDS = set(
    "固定机位 画左 画右 画中 前景 后景 中景 近景 特写 全景 大特写 中近景 定焦 镜头 焦点 音效 自然 清晰 柔和 微微 轻轻 缓缓 缓慢 "
    "瞬间 目光 视线 眼神 画面 人物 双唇 闭合 双手 右手 左手 指尖 眼眸 双眸 胸口 稳住 保持 面向 望向 看向 真实 质感 层次 暗部 "
    "阴影 底噪 无配乐 空间布局 皮肤 灯光 色彩 风格 音频 音乐 技术 物理 电影 实拍 运动 重力 惯性 轮廓 光影 高光 低沉 平稳 快速 "
    "突然 骤然 立刻 立即 随即 随后 同时 标准 广角 长焦 平拍 斜拍 仰拍 俯拍 跟拍 推近 拉远 横移 手持 微震 微表演 硬切 切点 动作 "
    "机位 背景 环境 活动 字幕 水印 乱码 跨镜 外观 服化 基础 克制 细腻 通透 沉实 丰润 透视 笔直 过渡 柔顺 焦面".split()
)


def dec(value):
    number = Decimal(str(value))
    if not number.is_finite():
        raise ValueError("无效时间")
    return number


def sec(x):
    return format(dec(x).normalize(), "f")


def _norm_fps(raw):
    if raw is None or raw == "":
        return "24fps"
    if isinstance(raw, (int, float)):
        return f"{sec(raw)}fps"
    s = str(raw).strip()
    return f"{s}fps" if re.fullmatch(r"\d+(?:\.\d+)?", s) else s


def say_time(lines):
    try:
        return run_speech_probe(lines)
    except RuntimeError as exc:
        raise ValueError(str(exc)) from exc


def _strip_unit_speech(text, spoken_parts):
    for part in sorted(set(spoken_parts or ()), key=len, reverse=True):
        text = text.replace(f"“{part}”", "")
    return text


def _cfg(profile, plan, key, default):
    return profile[key] if (profile is not None and profile.get(key) is not None) else plan.get(key, default)


def _unit_extra_assets(plan, unit):
    return {plan["scenes"][sc]["asset"] if sc in plan["scenes"] else sc for sc in unit.get("extra_scenes", ())}


def _unit_unbound_assets(plan, unit, scene):
    needed = {scene["asset"]} | _unit_extra_assets(plan, unit) | {
        nm for s in unit["shots"] for nm in (s["visible"] if isinstance(s.get("visible"), list) else ())
    }
    return [(k, v) for k, v in plan["assets"].items() if v["kind"] == "image" and not v.get("file") and k in needed]


def _format_layout(layout, prefix):
    if layout.startswith("（") and ("\n" in layout or not prefix.startswith("⚠️")):
        return prefix + layout
    return f"{prefix}：\n{layout}" if "\n" in layout else f"{prefix}：{layout}"


class Review:
    def __init__(self):
        self.scores, self.errors, self.notes, self.advisories, self.repairs = {}, [], [], [], []
        self.at("全局")

    def at(self, label):
        self.label = label
        self.scores.setdefault(label, WEIGHTS.copy())

    def flag(self, category, message, cost=None):
        row = f"{self.label} · {category} · {message}"
        if cost is None:
            self.errors.append(row)
            self.scores[self.label][category] = 0
        elif cost == 0:
            self.advisories.append(f"{row}（软提示）")
        else:
            self.notes.append(f"{row}（−{cost}）")
            self.scores[self.label][category] = max(0, self.scores[self.label][category] - cost)

    def clean(self, value, *, allow_newlines=False, check_vague=True, field=""):
        if not isinstance(value, str):
            raise ValueError(f"{self.label} 的文字字段类型不符" + (f"（{field}）" if field else ""))
        if allow_newlines:
            fixed = "\n".join(ln.strip() for ln in value.strip().splitlines() if ln.strip())
        else:
            fixed = re.sub(r"([^。！？\n]{3,}[。！？])(?:\1)+", r"\1", value.strip())
            if fixed != value:
                self.repairs.append(self.label + " 去首尾空格或相邻重复句 " + value[:24])
        if not fixed or PLACEHOLDER.search(fixed) or (not allow_newlines and "\n" in fixed):
            self.flag("表达", f"{f'{field} ' if field else ''}空字段、换行或占位内容 " + fixed[:24])
        if check_vague and VAGUE.search(fixed):
            self.flag("表达", "改成能看见的行为 " + fixed[:24], 3)
        return fixed

    def report(self):
        totals = {k: sum(v.values()) for k, v in self.scores.items()}
        low = [k for k, v in totals.items() if v < 90]
        return dict(pass_text=not self.errors and not low, minimum=min(totals.values()), below_90=low,
                    scores=self.scores, veto=self.errors, revise=self.notes,
                    advisories=self.advisories, repairs=self.repairs)


def _check_keys(obj, kind, scope, review, *, cost=None):
    if isinstance(obj, dict) and (extra := sorted(set(obj) - SCHEMA_KEYS[kind])):
        allowed = SCHEMA_KEYS[kind]
        hints = [f"{k}（是否应为 {near[0]}？）" if (near := difflib.get_close_matches(k, allowed, n=1, cutoff=0.6)) else k for k in extra[:4]]
        review.flag("表达", f"{scope} 含未知字段：{'、'.join(hints)}", cost)


def _check_plan_schema(plan, profile, review):
    """Validate all JSON keys across the entire plan tree in one clean pass."""
    _check_keys(plan, "plan", "plan", review)
    if profile is not None:
        _check_keys(profile, "profile", "profile", review, cost=0)
    for idx_b, b in enumerate(plan.get("beats", ()), 1):
        _check_keys(b, "beat", f"beats[{idx_b}]", review)
    for sc_id, sc in (plan.get("scenes") or {}).items():
        _check_keys(sc, "scene", f"scenes[{sc_id}]", review)
    for k, a in (plan.get("assets") or {}).items():
        _check_keys(a, "asset", f"assets[{k}]", review)
    if isinstance(plan.get("post_nodes"), list):
        for idx_pn, node in enumerate(plan["post_nodes"], 1):
            _check_keys(node, "post_node", f"post_nodes[{idx_pn}]", review)


def _check_neutral_spatial(text, scope_label, review):
    if COMPASS.search(text):
        review.flag("连续", f"{scope_label}含罗盘方位词，须改用具体实景{'地标' if scope_label == '空间布局' else '空间位置'}")
    if ABSTRACT_POS.search(text):
        review.flag("连续", f"{scope_label}含抽象位置代号，须换为具体实景{'位置' if scope_label == '空间布局' else '空间位置'}")


def source_check(plan, source, review, speech_norm=()):
    if plan.get("span"):
        left, right = plan["span"]
        if source.count(left) != 1 or source.count(right) != 1 or source.index(left) >= source.index(right):
            raise ValueError("起止锚点需唯一、有序，结束锚点不含在样段内")
        source = source[source.index(left):source.index(right)]
    montage = bool(plan.get("montage_order"))
    beats, cursor, quote_uses = {}, 0, collections.Counter()
    for idx_b, item in enumerate(plan["beats"], 1):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not isinstance(item.get("quote"), str):
            review.flag("剧本", f"beats[{idx_b}] 须包含字符串 id 与 quote")
            continue
        key, quote = item["id"], item["quote"]
        at = source.find(quote, 0 if montage else cursor)
        quote_uses[quote] += 1
        dup_quote = montage and bool(quote.strip()) and quote_uses[quote] > source.count(quote)
        if not quote.strip() or key in beats or at < 0 or dup_quote:
            review.flag("剧本", f"{key} 原文缺失、重复编号或先后错位")
        if not montage and quote.strip() and at >= 0:
            cursor = max(cursor, at + len(quote))
        if "line" in item:
            line_ok = bool(item["line"]) and (
                item["line"] in quote or apply_speech_norm(item["line"], speech_norm) in apply_speech_norm(quote, speech_norm)
            )
            if not line_ok or not item.get("speaker"):
                review.flag("剧本", f"{key} 台词或说话人缺依据")
        beats[key] = item
    if locked := SPOKEN.findall(source):
        locked_norm = [apply_speech_norm(x, speech_norm) for x in locked]
        beat_norm = [apply_speech_norm(b["line"], speech_norm) for b in beats.values() if "line" in b]
        mismatch = collections.Counter(locked_norm) != collections.Counter(beat_norm) if montage else locked_norm != beat_norm
        if mismatch:
            review.flag("剧本", "所选剧本的锁字行与节拍未逐句闭合")
    return beats


def style_tail(template, unit, duration, ratio, review=None, *, require_footer=True, medium="photoreal"):
    if not template:
        style_text = review.clean(unit["style"], allow_newlines=True) if review else unit["style"]
        return style_text + (f"\n{sec(duration)}秒。{ratio}。" if require_footer else "")
    block, style_map = FENCE.findall(template)[0], unit["style"]
    for field_name in ("环境活动", "皮肤", "材质", "表演"):
        m_opt = re.search(rf"(?:^|(?<=[。\n]))({field_name}：\[([^\]]+)\][。.]?)", block)
        can_omit = (field_name == "环境活动" or (field_name == "皮肤" and (unit.get("object_only") or medium != "photoreal"))
                    or (field_name in ("材质", "表演") and unit.get("object_only")))
        if m_opt and not str(style_map.get(m_opt.group(2)) or "").strip() and can_omit:
            block = re.sub(rf"(?:^|(?<=[。\n])){re.escape(m_opt.group(1))}\s*", "", block, count=1)

    def _sub_ph(m):
        cleaned = review.clean(style_map[m[1]]) if review else str(style_map[m[1]]).strip()
        return cleaned.rstrip("。") if m.end() < len(block) and block[m.end()] == "。" else cleaned

    block = re.sub(r"\[([^\]]+)\]", _sub_ph, block)
    next_keys = "风格|灯光|色彩|镜头|皮肤|材质|表演|技术与物理|环境活动|音频|音乐"
    for field in ("技术与物理", "音频"):
        val = review.clean(unit[field]) if review else unit[field]
        block, n = re.subn(rf"{field}：.*?(?=(?:(?<=。)\s*(?:{next_keys})：)|\n|$)",
                           lambda _, f=field, v=val: f"{f}：{v.rstrip('。')}。", block, count=1)
        if n != 1:
            raise ValueError("风格模板不兼容 " + field)
    if require_footer:
        if not block.endswith("<时长>秒。" + ratio + "。"):
            raise ValueError("风格锁与项目画幅冲突")
        return block.replace("<时长>", sec(duration))
    return re.sub(r"\n?<时长>秒。\d+(?:\.\d+)?:\d+(?:\.\d+)?。$", "", block).strip().replace("<时长>", sec(duration))


def _split_move_phases(mv):
    out = []
    for seg in _MOVE_PHASE_RE.split(mv):
        if re.match(r"^\s*(?:起幅|开场|初始)", seg) and re.search(r"[，。；]\s*(?!同时|伴随)", seg):
            out.extend(re.split(r"[，。；]\s*(?!同时|伴随)", seg, maxsplit=1))
        else:
            out.append(seg)
    return out


def _pair_nums(val):
    if isinstance(val, (list, tuple)) and len(val) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in val):
        return float(val[0]), float(val[1])
    return None


def camera_check(s, review, ratio, medium="photoreal"):
    focal_m = FOCAL_MM_RE.search(s["lens"])
    aper_m = re.search(r"(?<![A-Za-z0-9])([FT])/?(\d+(?:\.\d+)?)(?![A-Za-z0-9])", s["lens"], re.I)
    focal_vals = [float(v) for v in re.split(r"[-–—~]", focal_m.group(1))] if focal_m else []
    focal_val = focal_vals[0] if focal_vals else 0.0
    aper_val = float(aper_m.group(2)) if aper_m else 0.0
    need_916_geom = ratio == "9:16" and medium not in NON_OPTICAL_MEDIUMS
    geom = {}
    for fk, lbl, spec_s in (("center", "视觉中心 center", "[x, y]"), ("heights", "必读高差 heights", "[low, high]")):
        if s.get(fk) is None:
            if need_916_geom:
                review.flag("构图", f"9:16 光学镜须标明{lbl}={spec_s}")
        elif (pair := _pair_nums(s[fk])) is None:
            review.flag("构图", f"{lbl} 须为二元数字数组 {spec_s}（收到 {s.get(fk)!r}）")
        else:
            geom[fk] = pair
    has_center, has_heights = "center" in geom, "heights" in geom
    x, y = geom.get("center", (None, None))
    low, high = geom.get("heights", (None, None))
    is_tilt = bool(VERTICAL_TILT_RE.search(s["move"]))
    mv = re.sub(r"(?:禁|不[作做]?|无|零|未[作做]?)(?:推近|推进|拉远|跟拍|横移|摇摄|环绕|甩镜|升降|拉升|垂降|移动|运动|抖动|晃动|固定机位|锁定机位)", "", s["move"])
    mv = re.sub(
        r"(?i:(?:crash|snap)\s*zoom)(?:\s*(?:急|缓|快|慢)?(?:推近|推进|拉远))?"
        r"|(?:急|急速|缓|快|慢|镜内|光学){0,3}(?:变焦(?:瞬间|骤然)?(?:急|缓|快|慢)?(?:推近|推进|拉远)|(?:推近|推进|拉远)变焦)",
        "光学变焦", mv,
    )
    for cond, cat, msg, cost in (
        (medium not in NON_OPTICAL_MEDIUMS and (not focal_m or not aper_m or any(fv <= 0 for fv in focal_vals) or aper_val <= 0),
         "构图", f"标明设计焦距及光圈（收到 {s['lens']!r}，示例：50mm标准定焦，F2.0浅景深）", None),
        (s["purpose"] == s["reason"], "导演", "明确观众新读到的信息与选择机位的理由", 8),
        (not re.search("左|右|中|上|下|央|边|顶|底|沿|近|远|前|后|满|居|层|侧|框|占|三分|对称|对角|黄金|留白|画内画|纵深", s["composition"]),
         "构图", "主体未见明确画幅落点或构图关系，复核构图指向是否清晰", 0),
        (bool(_RULE_B_MIRROR_RE.search(s["angle"] + s["composition"])),
         "连续", "规则 B 反向回拍严禁写「左右镜像」，请改写为沿纵轴反向回拍画面左右旋转对调", None),
        (s["size"] not in BASE_SIZES, "构图", f"未知景别 {s['size']!r}（合法值：大远景/远景/全景/中全景/中景/中近景/近景/特写/大特写/微距）", None),
        (has_center and not (0 <= x <= 100 and 0 <= y <= 100), "构图", f"视觉中心出框 center={s.get('center')}（须在 0–100 内）", None),
        (has_center and 0 <= x <= 100 and 0 <= y <= 100 and ratio == "9:16" and (y < 9 or y > 83), "构图", "落点接近上下边缘，复核平台字幕/UI遮挡", 0),
        (has_center and 0 <= x <= 100 and 9 <= y <= 83 and ratio == "9:16" and (x < 10 or x > 90), "构图", "左右偏心边缘构图，确认非裁切失误且有明确构图动机", 0),
        (has_heights and high < low, "构图", "必读细节高差上下界倒置", None),
        (has_heights and high >= low and high - low > 1 and s["size"] in ("近景", "特写", "大特写", "微距"),
         "构图", "紧景别含垂直大幅扫摇，确认运镜速度与起止落点清晰可读" if is_tilt else "必读细节高差与紧景别不相容，按视线拆镜或重选机位", 0 if is_tilt else None),
        (bool(collapse(s["size"] + s["composition"])),
         "构图", "动态垂摇跨越脸与地面，确认起止幅分时可读" if is_tilt else "脸和地面冲突", 0 if is_tilt else None),
        (any(re.search("固定机位|锁定机位", seg) and re.search("推近|推进|拉远|跟拍|横移|摇摄|环绕|甩镜|升降|拉升|垂降", _SUBJECT_INFRAME_MOVE_RE.sub("", seg)) for seg in _split_move_phases(mv)),
         "导演", "机位固定和机械运动冲突", None),
        (s["size"] in ("微距", "特写", "大特写") and "全身" in _FULLBODY_SAFE_RE.sub("", s["composition"]), "构图", "全身和特写互斥", None),
    ):
        if cond:
            review.flag(cat, msg, cost)
    if "projection" in s and focal_vals and all(fv > 0 for fv in focal_vals):
        p = s["projection"]
        if not isinstance(p, dict):
            review.flag("构图", "projection 须为对象")
            return None
        w, h = map(float, ratio.split(":"))
        _check_keys(p, "projection", "projection", review)
        if (p.get("sensor_w_mm") is None) != (p.get("sensor_h_mm") is None):
            review.flag("构图", "sensor_w_mm 与 sensor_h_mm 须成对填写")
            return None
        pts = p.get("points")
        if not isinstance(pts, list) or not pts or not all(
            isinstance(pt, (list, tuple)) and len(pt) == 3 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in pt)
            for pt in pts
        ):
            review.flag("构图", "投影缺有效边界点（points 每项须为 [px, py, d] 三元数字）")
            return None

        def _half_fov(fv):
            try:
                if p.get("sensor_w_mm") is not None and p.get("sensor_h_mm") is not None:
                    return float(p["sensor_w_mm"]) / (2 * fv), float(p["sensor_h_mm"]) / (2 * fv)
                gate = float(p.get("gate_mm", 0))
            except (ValueError, TypeError):
                return 0.0, 0.0
            if (w >= h and p.get("gate_axis") != "height") or p.get("gate_axis") == "width":
                return gate / (2 * fv), (gate / (2 * fv)) * h / w
            return (gate / (2 * fv)) * w / h, gate / (2 * fv)

        wide_hx = _half_fov(min(focal_vals))[0]
        for fv in dict.fromkeys(focal_vals):
            hx, hy = _half_fov(fv)
            if hx <= 0 or hy <= 0:
                review.flag("构图", "投影缺有效画门或边界点")
                return None
            if any(d <= 0 or abs(px) > d * hx or abs(py) > d * hy for px, py, d in pts):
                review.flag("构图", f"关键边界点超出视锥（{sec(fv)}mm 端），复核距离与焦距")
                break
        return round(math.degrees(2 * math.atan(wide_hx)), 2) if wide_hx > 0 else None


_MIRROR_STRICT_P = r"(?:镜面|镜中|后视镜|反光镜|落地镜|梳妆镜|镜子)"
_MIRROR_SURF_P = rf"(?:{_MIRROR_STRICT_P}|玻璃反光|橱窗反光|车窗反光|倒影|倒映)"
_MIRROR_LOOK_P = r"(?:对着|面向|朝向|面朝|望向|看向|盯向|注视|透过)"


def _is_mirror_look(comp, who, target):
    if not comp or not _MIRROR_MEDIA_RE.search(comp):
        return False
    t_esc, w_esc = re.escape(target), re.escape(who)
    return any(re.search(pat, comp) for pat in (
        rf"{_MIRROR_STRICT_P}(?:内|里|中|上)?(?:反光|倒影|映出|倒映)?[^，。；\n]{{0,14}}{t_esc}",
        rf"(?:玻璃|橱窗|车窗|水面)(?:内|里|中|上)?(?:反光|倒影|映出|倒映)[^，。；\n]{{0,14}}{t_esc}",
        rf"{t_esc}[^，。；\n]{{0,10}}(?:倒影|反光|映在|映出|倒映|镜中)",
        rf"{w_esc}[^，。；\n]{{0,10}}{_MIRROR_LOOK_P}[^，。；\n]{{0,12}}{_MIRROR_SURF_P}",
        rf"{_MIRROR_LOOK_P}[^，。；\n]{{0,10}}{_MIRROR_SURF_P}[^，。；\n]{{0,12}}{w_esc}",
    ))


def continuity(s, state, sides, axis, review, last_h_looks=None):
    last_h_looks = {} if last_h_looks is None else last_h_looks
    if not isinstance(s.get("in"), dict) or not isinstance(s.get("out"), dict) or not isinstance(s.get("screen"), dict):
        review.flag("连续", "in、out 与 screen 须为字典对象")
        return
    if "screen_end" in s and s["screen_end"] is not None and not isinstance(s["screen_end"], dict):
        review.flag("连续", "screen_end 须为字典对象")
        return
    if not s["in"] and (s["visible"] or s["out"]):
        review.flag("连续", "人物或物件缺状态记录")
    if s["in"] != state:
        keys = sorted(k for k in s["in"].keys() | state.keys() if s["in"].get(k) != state.get(k))
        diffs = [f"{k}（期望：{state.get(k)!r}，实际：{s['in'].get(k)!r}）" for k in keys[:2]]
        review.flag("连续", "首态未承接 " + "、".join(keys) + "；" + "；".join(diffs))
    if set(s["out"]) != set(state):
        miss, extra = sorted(set(state) - set(s["out"])), sorted(set(s["out"]) - set(state))
        detail = " ".join(filter(None, [f"缺：{'、'.join(miss)}" if miss else "", f"多：{'、'.join(extra)}" if extra else ""]))
        review.flag("连续", f"状态字段增减，画外物也须继续记账（{detail}）")
    for key, value in s["out"].items():
        if not value:
            review.flag("连续", "空终态 " + key)
        elif value != state.get(key) and not any(
            isinstance(step, dict) and isinstance(step.get("changes", []), list) and key in step.get("changes", [])
            for step in (s["steps"] if isinstance(s.get("steps"), list) else ())
        ):
            review.flag("连续", "状态改变缺动作证据 " + key)
    if s.get("bridge"):
        review.clean(s["bridge"])
        sides.clear()
        last_h_looks.clear()
    elif axis and s["axis"] != axis:
        review.flag("连续", "无中性桥镜、重定场或可见越轴")
    same_axis = bool(axis) and s["axis"] == axis and not s.get("bridge")
    mv = s.get("moved")
    moved = set(mv) if isinstance(mv, list) else {mv} if isinstance(mv, str) else set(s["screen"]) if mv is True else set()
    for k in [k for k in last_h_looks if k[0] in moved or k[1] in moved]:
        del last_h_looks[k]
    prev_sides, short_sided = dict(sides), set()

    raw_looks = s.get("looks") or []
    valid_looks = []
    if not isinstance(raw_looks, list):
        review.flag("连续", "looks 须为三元组数组")
    else:
        for item in raw_looks:
            if isinstance(item, (list, tuple)) and len(item) == 3 and all(isinstance(x, str) for x in item):
                valid_looks.append(tuple(item))
            else:
                review.flag("连续", f"looks 每项须为 [主体, 目标, 方向] 三元字符串（收到 {item!r}）")

    def _h_dir(sm, who, target):
        ws, ts = sm.get(who), sm.get(target)
        if not ws or not ts or ws == ts:
            return None
        return ts if ts in ("左", "右") else ("右" if ws == "左" else "左")

    for name, side in s["screen"].items():
        if side not in ("左", "右", "中") or name not in s["visible"]:
            review.flag("连续", "屏位未对应可见主体 " + name)
        if name in prev_sides and side != prev_sides[name] and name not in moved:
            if side in ("左", "右") and len(set(s["screen"].values())) == 1 and same_axis and name in s["visible"]:
                h_looks = [(t, d) for w, t, d in valid_looks if w == name and d in ("左", "右")]
                prev_dirs = [last_h_looks.get((name, t)) or _h_dir(prev_sides, name, t) for t, _ in h_looks]
                if (h_looks and all(d == side for _, d in h_looks) and all(t not in s["screen"] for t, _ in h_looks)
                        and any(prev_dirs) and all(pd in (None, d) for (_, d), pd in zip(h_looks, prev_dirs))):
                    lbl = "同轴单人短边构图" if len(s["screen"]) == 1 else "同轴同侧多人短边构图"
                    review.flag("连续", f"{lbl}（{name} 居{side}望{side}，视线方向未反，保留原轴线锚点）", 0)
                    short_sided.add(name)
                    continue
            if {prev_sides[name], side} == {"左", "右"}:
                review.flag("连续", "屏位翻转缺移动依据 " + name)
            else:
                review.flag("连续", f"屏位由「{prev_sides[name]}」移至「{side}」（单人居中或子集重构图请确认轴线顺畅，实际走位请补 moved） " + name, 0)
        sides[name] = side
    end_sides = {**sides, **{n: es for n, es in (s.get("screen_end") or {}).items() if es in ("左", "右", "中") and n in s["visible"]}}
    comp_txt = s.get("composition", "")
    for who, target, direction in valid_looks:
        if who not in s["visible"] or who not in sides or direction not in VALID_LOOK_DIRS:
            review.flag("连续", "视线主体或方向缺定位")
        elif direction in ("左", "右") and not _is_mirror_look(comp_txt, who, target):
            if who in short_sided:
                last_h_looks[(who, target)] = direction
                continue
            moved_inv = bool(s.get("screen_end")) and (end_sides.get(who) != sides.get(who) or end_sides.get(target) != sides.get(target))
            ok_sides = _h_dir(sides, who, target) in (None, direction) or (moved_inv and _h_dir(end_sides, who, target) in (None, direction))
            prev_dir = last_h_looks.get((who, target)) if (same_axis and not moved_inv and who not in moved and target not in moved) else None
            if not ok_sides or (prev_dir is not None and direction != prev_dir):
                review.flag("连续", who + " 看向错误方向 " + target)
            else:
                last_h_looks[(who, target)] = direction
    changed_end = set()
    for name, end_side in (s.get("screen_end") or {}).items():
        if end_side not in ("左", "右", "中") or name not in s["visible"]:
            review.flag("连续", "终位屏位无效或未对应可见主体 " + name)
        else:
            if sides.get(name) != end_side:
                changed_end.add(name)
            sides[name] = end_side
    for k, d in list(last_h_looks.items()):
        if (k[0] in changed_end or k[1] in changed_end) and _h_dir(sides, *k) != d:
            del last_h_looks[k]


def _embed_speech(action, has_slot, off, speaker, voice, delivery, payload, other_people):
    voice_sep = "，" if (voice and delivery and not voice.endswith(("）", ")"))) else ""
    v_compact = f"（{voice}）" if (voice and not (voice.startswith(("（", "(")) and voice.endswith(("）", ")")))) else voice
    speech_clause, compact_head = f"{off}{speaker}{voice}{voice_sep}{delivery}：" + payload, f"{v_compact}{delivery}"

    def _single_subj(pre_r):
        cur = re.split(r"[。；;！!？?\n]", pre_r)[-1].strip()
        return cur.startswith(speaker) and not any(other in cur for other in other_people)

    def _compact_sep(base_pre):
        if v_compact or not delivery or not base_pre:
            return ""
        if base_pre.endswith((speaker, "她", "他", "，", ",", "、", "；", ";", "：", ":", "（", "(")) or re.search(r"边[^，。；\n]{1,10}边$", base_pre):
            return ""
        return "，"

    if not has_slot:
        pre_r = action.rstrip("。")
        if pre_r.endswith(("：", ":")):
            if not off and (_single_subj(pre_r) or speaker in pre_r[-26:]):
                base_pre = pre_r[:-1]
                return (base_pre + _compact_sep(base_pre) + compact_head + "：" + payload) if compact_head else (pre_r + payload)
            return pre_r[:-1] + "，" + speech_clause
        return pre_r + ("" if pre_r.endswith(("，", "；")) else "，") + speech_clause

    pre, post = action.split("{speech}", 1)
    pre_r, pre_core = pre.rstrip(), pre.rstrip().rstrip("，,")
    has_subj = bool(pre_r and (pre_r.endswith((speaker, "她", "他")) or _single_subj(pre_r)
                               or speaker in pre_r[-26:] or re.search(r"(?:她|他)[^，。；\n]{0,12}$", pre_r)))
    is_compact_end = bool(
        pre_r.endswith((speaker, "她", "他", "：", ":")) or re.search(r"边[^，。；\n]{1,10}边$", pre_r)
        or re.search(r"(?:说|道|喊|吼|问|反问|追问|答|应答|叹|笑|低语|开口|轻声|低声|回应|交代|斥责|唤出|喃喃|厉喝|质问|响彻[^，。；\n]{0,4}|吐出[^，。；\n]{0,4})[：:]?$", pre_core)
    )
    if not off and pre_r and has_subj and is_compact_end:
        if pre_r.endswith(("：", ":")):
            base_pre = pre_r[:-1]
            pre, slot_text = (base_pre + _compact_sep(base_pre) + compact_head + "：") if compact_head else pre_r, payload
        else:
            base_pre = pre_core if pre_r.endswith(("，", ",")) else pre
            pre, slot_text = base_pre, f"{_compact_sep(base_pre.rstrip())}{compact_head}：" + payload
    else:
        if pre_r.endswith(("：", ":")):
            pre = pre_r[:-1] + "，"
        elif pre_r and not pre_r.endswith(("，", ",", "；", ";", "。", ".", "！", "!", "？", "?", "—", "…")):
            pre = pre_r + "，"
        slot_text = speech_clause
    ends_term = payload.endswith(("。”", "？”", "！”", ".”", "?”", "!”", "…”", "—”", "。}", "？}", "！}", ".}", "?}", "!}", "…}", "—}"))
    if post.startswith(("，", ",", "；", ";", "。", ".")) and ends_term:
        post = post[1:]
    elif post and not ends_term and not re.match(r"^[\s，,；;。\.！!？?、：:）\)\]}—…]", post):
        post = "，" + post
    return pre + slot_text + post


def build_steps(s, start, end, beats, voices, speech, review, neutral, *,
                ref_syntax="index", audio_index_by_speaker=None, voice_in_header=None,
                spoken_offscreen=None, speech_norm=(), unit_spoken_parts=None, default_pace="normal"):
    previous, lines, prev_sig = start, [], None
    audio_map, header_voices = audio_index_by_speaker or {}, voice_in_header or set()
    seen_off = spoken_offscreen if spoken_offscreen is not None else set()
    if not isinstance(s.get("steps"), list):
        review.flag("动作", "steps 须为数组")
        return ""
    for index, step in enumerate(s["steps"], 1):
        if not isinstance(step, dict) or "until" not in step or "action" not in step:
            review.flag("动作", f"第{index}步须为包含 until 与 action 的对象")
            continue
        try:
            stop = start + dec(step["until"])
            step_start = start + dec(step["from"]) if "from" in step else previous
        except (ValueError, ArithmeticError, TypeError):
            review.flag("动作", f"第{index}步 from/until 时间值无效")
            continue
        is_overlap = "speech" in step and step_start < previous
        if step_start < start or stop <= step_start or stop > end or (stop <= previous and not is_overlap):
            review.flag("动作", f"第{index}步动作顺序或落点越界")
        elif step_start > previous:
            review.flag("动作", f"第{index}步动作时间出现空档")
        elif step_start < previous:
            overlap = previous - step_start
            if not is_overlap or overlap > Decimal("1.2"):
                review.flag("动作", f"第{index}步非对白或超时重叠（语音重叠须<=1.2秒）")
            elif overlap > Decimal("0.5"):
                review.flag("动作", f"第{index}步语音重叠 {sec(overlap)}s（>0.5s），实片请核验双人口型与混音清晰度", 0)
        action = review.clean(step["action"])
        has_slot = "{speech}" in action
        if has_slot and ("speech" not in step or action.count("{speech}") > 1):
            review.flag("剧本", "{speech} 占位符仅可用于发声步且每步限一次")
        if any(c in (action.replace("{speech}", "") if has_slot else action) for c in "{}"):
            review.flag("剧本", "台词仅从 speech 引入")
        raw_changes = step.get("changes", [])
        if not isinstance(raw_changes, list):
            review.flag("动作", f"第{index}步 changes 须为状态键数组")
        elif isinstance(s.get("out"), dict) and not set(raw_changes).issubset(s["out"]):
            review.flag("动作", "引用未知状态")
        if "speech" in step:
            sp_raw = step["speech"]
            if not (isinstance(sp_raw, (list, tuple)) and len(sp_raw) == 2 and isinstance(sp_raw[0], str) and sp_raw[0] in beats):
                review.flag("剧本", f"第{index}步 speech 须为 [节拍ID, 台词] 且引用已定义节拍")
            elif "line" not in beats[sp_raw[0]] or not beats[sp_raw[0]].get("speaker"):
                review.flag("剧本", f"第{index}步引用的节拍 {sp_raw[0]} 无对白或说话人")
            else:
                key, part = sp_raw
                if part is None:
                    part = apply_speech_norm(beats[key]["line"], speech_norm)
                    review.repairs.append(review.label + " 从定稿补齐整句 " + key)
                elif not isinstance(part, str):
                    review.flag("剧本", f"第{index}步 speech 台词须为字符串或 null")
                    part = ""
                speaker = beats[key]["speaker"]
                if key not in (s.get("owns") or []) + (s.get("continues") or []) + (s.get("j_cut") or []):
                    review.flag("剧本", "发声未绑定对应节拍 " + key)
                if speaker not in s["visible"] and speaker not in s.get("offscreen", []):
                    review.flag("剧本", "说话人不在场且未标画外来源")
                if not voices.get(speaker):
                    review.flag("视频", "未定义音色或参考 " + speaker)
                off = ("嘴部被遮挡的" if speaker in s["visible"] else "画外") if speaker in s.get("offscreen", []) else ""
                raw_v = voices.get(speaker, "").strip().rstrip("，,。；;")
                wrapped_v = raw_v if (not raw_v or (raw_v.startswith(("（", "(")) and raw_v.endswith(("）", ")")))) else f"（{raw_v}）"
                if neutral:
                    if speaker in audio_map:
                        voice = f"（参考音频{audio_map[speaker]}）" if ref_syntax == "index" else "（参考音色）"
                    elif speaker in header_voices or speaker in seen_off or not raw_v:
                        voice = ""
                    else:
                        voice = wrapped_v
                        seen_off.add(speaker)
                else:
                    voice = wrapped_v
                delivery = review.clean(step["delivery"]) if step.get("delivery") else ""
                payload = f"“{part}”" if neutral else "{" + part + "}"
                others = {nm for nm in (set(voices) | set(s.get("faces") or ())) if nm and nm != speaker}
                action = _embed_speech(action, has_slot, off, speaker, voice, delivery, payload, others)
                step_pace = step.get("pace", default_pace)
                if step_pace not in ("normal", "fast"):
                    review.flag("视频", f"第{index}步无效语速档位 pace={step_pace!r}（仅支持 normal 或 fast）")
                    step_pace = "normal"
                speech.append((key, part, stop - step_start, review.label, step_pace))
                if unit_spoken_parts is not None:
                    unit_spoken_parts.append(part)
        if step.get("sfx"):
            sound = review.clean(step["sfx"])
            action += f"（音效：{sound}）" if neutral else f" <{sound}>"
        if not action.endswith(("。", "？", "！", "}", "”", ">", "）")):
            action += "。"
        lines.append(f"{chr(0x245f + index) if index <= 20 else f'{index}. '}{sec(step_start)}至{sec(stop)}秒{action}")
        sp_sig = step["speech"][0] if (isinstance(step.get("speech"), (list, tuple)) and step["speech"]) else None
        sfx_sig = step["sfx"].strip() if isinstance(step.get("sfx"), str) else ""
        chg_sig = tuple(sorted(str(x) for x in raw_changes)) if isinstance(raw_changes, list) else ()
        cur_sig = (step["action"].strip(), sp_sig, sfx_sig, chg_sig)
        if prev_sig is not None and cur_sig == prev_sig:
            review.flag("动作", "相邻动作步完全重复且无新台词/音效/状态变化，复核是否有新结果", 0)
        prev_sig, previous = cur_sig, max(previous, stop)
    if previous != end or not lines:
        review.flag("动作", "动作必须覆盖至镜尾，显式写出余韵或保持")
    return "".join(ln + ("；" if idx < len(lines) - 1 and ln.endswith(("}", "”", ">", "）")) else "") for idx, ln in enumerate(lines))


def _asset_lock_for_unit(asset, uid, review=None):
    ul = asset.get("unit_locks")
    raw = ul[uid] if isinstance(ul, dict) and uid in ul else asset["lock"]
    return review.clean(raw) if review else raw.strip()


def _resolve_pair_groups(plan, profile=None):
    stem_to_name = {Path(a["file"]).stem: nm for nm, a in plan["assets"].items() if a.get("file")}
    groups = []
    for grp in list(plan.get("pairs", [])) + list((profile or {}).get("pairs", [])):
        if len(resolved := [stem_to_name.get(item, item) for item in grp]) >= 2 and resolved not in groups:
            groups.append(resolved)
    return groups


def _clean_voice_desc(asset, voices, name):
    v = (asset.get("voice_desc") or voices.get(name, "")).strip().rstrip("，。")
    return "" if v == "（参考音色）" else v


def collect_refs(plan, unit, review, *, neutral=False, ref_syntax="index", pairs=()):
    uid, assets = unit["id"], plan["assets"]
    visible = {nm for sh in unit["shots"] for nm in (sh["visible"] if isinstance(sh.get("visible"), list) else ())}
    beats_spk = {b["id"]: b.get("speaker") for b in plan["beats"] if isinstance(b, dict) and isinstance(b.get("id"), str)}
    speaking = {
        beats_spk[st["speech"][0]]
        for sh in unit["shots"]
        for st in (sh["steps"] if isinstance(sh.get("steps"), list) else ())
        if isinstance(st, dict) and isinstance(st.get("speech"), (list, tuple)) and len(st["speech"]) == 2 and st["speech"][0] in beats_spk
    }
    needed = visible | {plan["scenes"][unit["scene"]]["asset"]} | _unit_extra_assets(plan, unit)
    if unknown := sorted(needed - assets.keys()):
        review.flag("连续", "引用未建档资产 " + "、".join(unknown))
        needed = needed & assets.keys()

    active_by_kind = {"image": [], "video": [], "audio": []}
    for name, asset in assets.items():
        kind = asset["kind"]
        if kind not in active_by_kind or not asset.get("file"):
            continue
        if kind == "audio":
            if (tgt := asset.get("for")) in speaking:
                if plan["voices"].get(tgt) != "（参考音色）":
                    review.flag("视频", name + " 已绑声音，勿叠加第二套声线")
                active_by_kind["audio"].append((name, asset))
        elif name in needed:
            active_by_kind[kind].append((name, asset))

    counts = {k: len(v) for k, v in active_by_kind.items()}
    audio_idx = {a["for"]: idx for idx, (_, a) in enumerate(active_by_kind["audio"], 1) if a.get("for")}
    img_idx = {nm: idx for idx, (nm, _) in enumerate(active_by_kind["image"], 1)}
    pair_primary, pair_skip = {}, set()
    for grp in pairs:
        if all(m in img_idx for m in grp):
            pair_primary[grp[0]] = grp[1:]
            pair_skip.update(grp[1:])

    rows, headers, upload_rows, valid_tokens, valid_at, voice_in_header = [], [], [], set(), set(), set()
    use_index = neutral and ref_syntax == "index"
    for kind, prefix, tok_prefix in (("image", "图片", "参考图"), ("video", "视频", "参考视频"), ("audio", "音频", "参考音频")):
        for n, (name, asset) in enumerate(active_by_kind[kind], 1):
            stem, tok = Path(asset["file"]).stem, f"{tok_prefix}{n}"
            valid_tokens.add(tok)
            valid_at.add(stem)
            if n == 1:
                rows.append(prefix + "参考")
            ref_tag = tok if use_index else f"@{stem}"
            rows.append(f"  {n}. {ref_tag} ← {asset['file']} ({name} · {asset['role']})")
            upload_rows.append((f"{prefix} {n}", ref_tag, asset["file"], f"{name} · {asset['role']}"))
            if kind == "image" and name in pair_skip:
                continue
            lock_txt = _asset_lock_for_unit(asset, uid, review).rstrip("。")
            extra_v = ""
            if neutral and kind == "image" and name in speaking and name not in audio_idx and (vc := _clean_voice_desc(asset, plan["voices"], name)):
                extra_v = f"；声线：{vc}"
                voice_in_header.add(name)
            if kind == "image" and name in pair_primary:
                others = pair_primary[name]
                if use_index:
                    headers.append(f"{tok}（{name}外观）与{'、'.join(f'参考图{img_idx[o]}（比例）' for o in others)}同属唯一一件实物：{lock_txt}。")
                else:
                    ostems = " ".join(f"@{Path(assets[o]['file']).stem}" for o in others)
                    headers.append(f"@{stem} {ostems} ({name}) — 同属唯一一件实物：{lock_txt}。")
            elif use_index:
                headers.append(f"{tok}（{name}）— {lock_txt}{extra_v}。")
            else:
                headers.append(f"@{stem} ({name}) — {lock_txt}{extra_v}" + ("。" if neutral else ""))

    if neutral:
        voice_in_header.update(
            nm for nm, a in assets.items()
            if a["kind"] == "image" and not a.get("file") and nm in visible and nm in speaking
            and nm not in audio_idx and _clean_voice_desc(a, plan["voices"], nm)
        )
    return rows, headers, {
        "counts": counts, "total_refs": sum(counts.values()), "valid_tokens": valid_tokens,
        "valid_at_handles": valid_at, "audio_index_by_speaker": audio_idx, "voice_in_header": voice_in_header,
        "active_names": set(img_idx) | {n for k in ("video", "audio") for n, _ in active_by_kind[k]},
        "speaking": speaking, "needed": needed, "upload_rows": upload_rows,
    }


def _core_acting_text(text, names=()):
    cleaned = text.replace("{speech}", "").strip()
    for nm in sorted(set(names), key=len, reverse=True):
        if nm:
            cleaned = cleaned.replace(nm, "")
    return re.sub(r"^(?:她|他|对方|二人|两人|众人)[，,、\s]*", "", cleaned.strip()).strip("，,。！!？?；;：:、 ")


def _is_focus_predicate(f):
    if ABSOLUTE_FOCUS_PRED_RE.match(f):
        return True
    if f.startswith(("由", "从")) and (RACK_FOCUS_CUE_RE.search(f) or re.search(r"(?:移|拉|切|换|转|顺|掠|收)(?:至|到|向)", f)):
        return True
    if CLAUSE_FOCUS_PRED_RE.match(f):
        return ("的" not in re.split(r"[，,；;]", f, maxsplit=1)[0]) or (bool(RACK_FOCUS_CUE_RE.search(f)) and ("，" in f or "," in f))
    return False


_COMBAT_MOTION_RE = re.compile(r"扑|滚|摔|格挡|闪避|劈|踢|拳|搏斗|缠斗|撞|挣脱|翻滚|急奔|狂奔|跃|挥刀|拔枪")


def performance(s, voices, beats, review, *, micro_acting_mode="separate", medium="photoreal", pace="normal"):
    """Validate acting at the scale the camera actually sees, including silent listeners, silhouettes & intentional stillness."""
    visible = set(s["visible"])
    dict_steps = [st for st in (s["steps"] if isinstance(s.get("steps"), list) else ()) if isinstance(st, dict)]
    steps_text = " ".join(st["action"].replace("{speech}", "").strip() for st in dict_steps if isinstance(st.get("action"), str)).strip()
    detail_map = s["detail"] if isinstance(s.get("detail"), dict) else {}
    speech_steps = [
        st["speech"] for st in dict_steps
        if isinstance(st.get("speech"), (list, tuple)) and len(st["speech"]) == 2 and st["speech"][0] in beats
    ]
    onscreen_talking = {beats[k]["speaker"] for k, _ in speech_steps if beats[k].get("speaker")} - set(s.get("offscreen", []))
    is_no_face = (
        bool(s.get("no_face_reason")) or s["size"] in ("大远景", "远景", "全景")
        or (not onscreen_talking and s["size"] == "中全景")
        or bool(NO_FACE_FRAMING_RE.search(s["composition"] + s["angle"]))
        or (not onscreen_talking and dec(s["seconds"]) < Decimal("1.5"))
    )
    faces, acting = s.get("faces"), s.get("acting")
    look_whos = {lk[0] for lk in (s.get("looks") or ()) if isinstance(lk, (list, tuple)) and len(lk) == 3 and isinstance(lk[0], str)}
    is_combat_motion = bool(_COMBAT_MOTION_RE.search(steps_text))
    combat_ms_exempt = (
        not onscreen_talking and s["size"] == "中景"
        and isinstance(faces, list) and not faces
        and not is_no_face and is_combat_motion
    )
    required = set() if ((is_no_face or combat_ms_exempt) and isinstance(faces, list) and not faces) else (onscreen_talking | look_whos)
    if combat_ms_exempt:
        review.flag("导演", "无对白动作中景设 faces=[]，已按强动作豁免复核，建议补填 no_face_reason 明确无可读面孔理由", 0)
    if faces is None:
        faces = sorted((visible.intersection(voices) - set(detail_map)) | required)
    if not isinstance(faces, list) or not set(faces) <= visible or len(faces) != len(set(faces)):
        review.flag("导演", "可读面孔与可见主体不一致")
        return ""
    if not required <= set(faces):
        review.flag("导演", "画内发声者或主动视线缺微表演 " + "、".join(sorted(required - set(faces))))
    if not faces:
        if acting:
            review.flag("导演", "无可读面孔，局部动作应写入动作栏")
        return ""
    if micro_acting_mode == "inline" and (acting is None or acting == {}):
        core = _core_acting_text(steps_text, faces)
        if len(core) < 4 or PURE_ABSTRACT_ACTING_RE.fullmatch(core) or EMPTY_STATIC_ACTING_RE.fullmatch(core):
            review.flag("导演", "inline 融演模式下动作栏缺在场角色可见表演行为 " + "、".join(faces))
        elif len(faces) > 1 and (missing := [nm for nm in faces if nm not in steps_text]):
            review.flag("导演", "inline 融演模式下动作栏未交代在场角色反应 " + "、".join(missing))
        else:
            shot_pace = "fast" if (pace == "fast" or any(st.get("pace") == "fast" for st in dict_steps)) else "normal"
            if medium not in NON_OPTICAL_MEDIUMS and shot_pace != "fast":
                if s["size"] in ("近景", "特写", "大特写") and onscreen_talking and dec(s["seconds"]) >= Decimal("3.0"):
                    review.flag("导演", "长近景/特写画内对白省略独立 acting，复核 action 内是否已写清句中触发转折与可见生理细节", 0)
                if len(faces) >= 2 and not (not onscreen_talking and is_combat_motion):
                    review.flag("导演", "多人可读面孔镜省略独立 acting，复核 action 内每位在场角色均具主动可见反应而非仅作语法宾语", 0)
        return ""
    if not isinstance(acting, dict) or set(acting) != set(faces):
        review.flag("导演", "微表演须逐人覆盖可读面孔 " + "、".join(faces))
        return ""
    spoken_lines = []
    for key, part in speech_steps:
        spoken = ((part if isinstance(part, str) else None) or beats[key].get("line") or "").strip()
        toks = re.findall(r"[A-Za-z0-9']+|[\u4e00-\u9fff]", spoken)
        if spoken and not (len(toks) <= 2 or (len(toks) <= 3 and spoken.endswith(("—", "——")))):
            spoken_lines.append(spoken)
    step_actions = {st["action"] for st in dict_steps if isinstance(st.get("action"), str)}
    entries = []
    for name in faces:
        act_obj = acting.get(name)
        if not isinstance(act_obj, dict) or "cue" not in act_obj or "response" not in act_obj:
            review.flag("导演", name + " 微表演须为包含 cue 与 response 的对象")
            continue
        cue, resp = review.clean(act_obj["cue"]), review.clean(act_obj["response"])
        if PURE_ABSTRACT_ACTING_RE.fullmatch(_core_acting_text(resp, (name,))):
            review.flag("导演", name + " 缺可见表演反应（勿仅写抽象情绪标签，请转为可见行为、姿态或节奏变化）")
        if any(tok in cue + resp for tok in ("{", "}", "<", ">", "微表演细节")):
            review.flag("导演", name + " 表演混入对白或音效标记")
        for spoken in spoken_lines:
            if spoken in resp:
                review.flag("导演", name + " 微表演不复述整句对白")
        if resp in step_actions:
            review.flag("导演", name + " 微表演照抄动作栏")
        entries.append(f"- {name}：{cue}，{resp.rstrip('。')}。")
    return "\n".join(entries)


def _format_move_line(move, focus, read_point=None, review=None):
    m, f = move.rstrip("。，,；; "), focus.strip().rstrip("。")
    if not f:
        return m
    if EXPLICIT_FOCUS_RE.search(m) or ("焦点" in m and f in m):
        if RACK_FOCUS_CUE_RE.search(f) and not RACK_FOCUS_CUE_RE.search(m):
            if review is not None:
                review.flag("构图", "move 已含焦点句且 focus 另有移焦信息，已自动保留，建议合并进 move 使句式更精炼", 0)
            if f.startswith(("焦点", "焦面")) or _SELF_FOCAL_PRED_RE.match(f):
                f_clause = f
            elif _is_focus_predicate(f):
                f_clause = f"焦点{f}"
            else:
                f_clause = f"焦点转落{f}"
            return f"{m}；{f_clause}"
        if read_point and read_point in f and read_point not in m:
            return f"{m}（兼落{read_point}）"
        if f not in m and review is not None:
            chunks = [c for c in re.split(r"[与和及、，,；;的至到向落在上中下前后左右]+", re.sub(r"^(?:焦点|焦面|先|稳?落|锁定?在?)", "", f)) if len(c) >= 2]
            if missing := [c for c in chunks if c not in m and not any(c[i:i + 2] in m for i in range(len(c) - 1))]:
                review.flag("构图", f"move 已含焦点句，focus 中的「{'/'.join(missing[:3])}」未写入 move，确认是否有意省略或合并进 move", 0)
        return m
    if f.startswith(("焦点", "焦面")) or _SELF_FOCAL_PRED_RE.match(f):
        return f"{m}，{f}"
    return f"{m}，焦点{f}" if _is_focus_predicate(f) else f"{m}，焦点落在{f}"


def serialize_shot(plan, s, i, start, end, action, acting, review, *, neutral=False, micro_acting_mode="separate"):
    if micro_acting_mode not in ("separate", "inline"):
        raise ValueError("micro_acting_mode 仅支持 separate 或 inline")
    raw_detail = s.get("detail")
    if raw_detail is not None and not isinstance(raw_detail, dict):
        review.flag("连续", "detail 须为对象")
        detail_map = {}
    else:
        detail_map = raw_detail or {}
    for name in s["visible"]:
        if name not in plan["assets"]:
            review.flag("连续", "引用未建档视觉主体 " + name)
            continue
        a = plan["assets"][name]
        if a["kind"] == "audio":
            review.flag("连续", "声音不能作视觉主体")
        variant = detail_map.get(name)
        if variant is not None:
            details_map = a.get("details")
            if not isinstance(details_map, dict) or variant not in details_map:
                review.flag("连续", f"资产 {name} 缺失细项变体 {variant}")
            else:
                review.clean(details_map[variant])
        else:
            review.clean(a["lock"])
    angle_clean = s["angle"]
    if s["size"] in angle_clean or (s["size"] == "全景" and angle_clean.endswith("宽景")):
        angle_size = angle_clean
    else:
        for bs in BASE_SIZES:
            if angle_clean.endswith(bs):
                angle_clean = angle_clean[:-len(bs)]
                break
        if re.search(r"(?:单人|双人|三人|多人|群像|过肩|主观|客观|正拍|反拍|斜拍|平拍|俯拍|仰拍|侧拍)镜$", angle_clean):
            angle_clean = angle_clean[:-1]
        angle_size = f"{angle_clean}{s['size']}"
    framing = "，".join(filter(None, [s["lens"], angle_size, s["composition"]]))
    valid_looks = [lk for lk in (s.get("looks") or ()) if isinstance(lk, (list, tuple)) and len(lk) == 3 and all(isinstance(x, str) for x in lk)]
    if valid_looks and not re.search(r"仰拍|俯拍|陡仰|垂直", angle_size + s["composition"]):
        if not neutral:
            if gaze_notes := list(dict.fromkeys(f"{w}面朝画{d}" for w, _, d in valid_looks if d in ("左", "右") and f"画{d}" not in framing)):
                framing += "，" + "，".join(gaze_notes)
        elif not GAZE_CUE_RE.search(s["angle"] + s["composition"]):
            mg = "、".join(f"{w}朝画{d}" if d in ("左", "右") else f"{w}望向{d}" for w, _, d in valid_looks)
            review.flag("构图", f"构图未显式写明视线方向（{mg}），确认画面朝向已清晰", 0)
    move_line = _format_move_line(s["move"], s["focus"], s.get("read_point"), review=review)
    video = f"[{sec(start)}-{sec(end)}s] 镜头{i}\n机位：{framing}。\n摄影机运动：{move_line}。\n背景与光影：{s['light']}。\n动作：{action}"
    if acting:
        video += ("\n微表演细节：" if neutral else "\n⚠️⚠️⚠️微表演细节：") + ("\n" if acting.startswith("- ") else "") + acting
    if s.get("cut_on"):
        cut_txt = re.sub(rf"[，,、\s]*硬切镜头\s*{i + 1}[。.]?$", "", review.clean(s["cut_on"], check_vague=False)).rstrip("。，,；;、 ")
        if CUT_TRANSITION_RE.search(cut_txt):
            if f"镜头{i + 1}" in cut_txt:
                cut_body = cut_txt if cut_txt.endswith(("。", "？", "！")) else f"{cut_txt}。"
            else:
                cut_body = f"{cut_txt}（接镜头{i + 1}）。"
        else:
            cut_body = f"{cut_txt}{'' if cut_txt.endswith(('。', '？', '！')) else '，'}硬切镜头{i + 1}。"
        video += ("\n切点：" if neutral else "\n⚠️") + cut_body
    return video, framing


def _extract_top_repeated_terms(text, *, exclude_names=(), min_count=6, limit=5):
    cleaned = re.sub(r"\[[\d.\-]+s\]\s*镜头\d+|\d+(?:\.\d+)?至\d+(?:\.\d+)?秒|焦点落在|硬切镜头\d+", " ", text)
    cleaned = re.sub(r"(?:机位|摄影机运动|背景与光影|动作|微表演细节|微表演|切点|空间布局|风格|灯光|色彩|镜头|皮肤|材质|表演|技术与物理|环境活动|音频|音乐|音效|参考图\d+|参考音频\d+|参考视频\d+)：?", " ", cleaned)
    excl_names = sorted({n for n in exclude_names if n}, key=len, reverse=True)
    if multi_names := [n for n in excl_names if len(n) >= 2]:
        cleaned = re.sub("|".join(re.escape(n) for n in multi_names), " ", cleaned)
    cleaned = re.sub(r"[的了着与和及在被把将由至到让给但却而并且也仍已或]", " ", cleaned)
    excl = _TERM_STOPWORDS | set(excl_names)
    counts = collections.Counter(
        g for run in re.findall(r"[\u4e00-\u9fff]{2,}", cleaned)
        for length in range(2, min(6, len(run)) + 1)
        for i in range(len(run) - length + 1)
        if (g := run[i:i + length])[0] not in _TERM_LEAD_STOP and g[-1] not in _TERM_TAIL_STOP and g not in excl
    )
    kept = []
    for g, c in sorted(((g, c) for g, c in counts.items() if c >= min_count), key=lambda kv: (-len(kv[0]), -kv[1], kv[0])):
        if not any(g in bg and c <= bc * 1.25 for bg, bc in kept):
            kept.append((g, c))
    final = []
    for g, c in sorted(kept, key=lambda kv: (-kv[1], -len(kv[0]), kv[0])):
        if any((g[1:] in p or g[:-1] in p) and len(g) >= 3 and c <= pc for p, pc in final):
            continue
        if len(g) == 2 and any(
            (g[1] == p[0] and cleaned.count(g[0] + p) >= max(2, c // 4))
            or (g[0] == p[-1] and cleaned.count(p + g[1]) >= max(2, c // 4))
            for p, _ in final
        ):
            continue
        final.append((g, c))
        if len(final) >= limit:
            break
    return [{"term": g, "count": c} for g, c in final]


def _build_craft_summary(plan, results, medium, runtime):
    is_non_opt = medium in NON_OPTICAL_MEDIUMS
    names = set(plan.get("voices", {})) | {nm for u in plan["units"] for s in u["shots"] for nm in (s.get("faces") or ())}
    unit_entries, ep_sizes, ep_focals, ep_sfx, ep_dof, ep_shots = [], [], [], 0, 0, 0
    for res in results:
        shots = [r["shot"] for r in res["shots"]]
        n, durs = len(shots), [float(dec(s["seconds"])) for s in shots]
        sizes = list(dict.fromkeys(s["size"] for s in shots))
        focals = [] if is_non_opt else list(dict.fromkeys(
            f"{re.sub(r'[–—~]', '-', fm.group(1))}mm" for s in shots if (fm := FOCAL_MM_RE.search(s["lens"]))
        ))
        ep_sizes = list(dict.fromkeys(ep_sizes + sizes))
        ep_focals = list(dict.fromkeys(ep_focals + focals))
        sfx_n = sum(1 for s in shots if any(isinstance(st, dict) and st.get("sfx") for st in (s["steps"] if isinstance(s.get("steps"), list) else ())))
        dof_n = sum(1 for s in shots if DOF_OPENER_RE.match(s["light"].strip()))
        ep_shots, ep_sfx, ep_dof, chars = ep_shots + n, ep_sfx + sfx_n, ep_dof + dof_n, len(res["video"])
        top_terms = _extract_top_repeated_terms(_strip_unit_speech(res["video"], res.get("spoken_parts", ())), exclude_names=names)
        obs = [msg for cond, msg in (
            (dof_n >= 2 and dof_n / n >= 0.6, f"光影景深开句占比 {dof_n}/{n}，可核对是否改直写光向与受光主体"),
            (n >= 3 and sfx_n == n, f"全单元 {n}/{n} 镜均含音效（无静音留白），可按戏型核对声场呼吸"),
            (not is_non_opt and n >= 3 and len(focals) == 1, f"单单元仅用单一焦段（{focals[0] if focals else ''}），确认是否有意定焦美学"),
            (n >= 4 and len(sizes) <= 2, f"单单元 {n} 镜仅用 {len(sizes)} 种景别（{'/'.join(sizes)}），可复核景别变化"),
        ) if cond]
        unit_entries.append({
            "unit": res["unit"]["id"], "shots": n, "chars": chars,
            "asl": round(sum(durs) / n, 2) if n else 0.0, "min_shot_s": min(durs, default=0.0), "max_shot_s": max(durs, default=0.0),
            "sizes": sizes, "unique_sizes": len(sizes), "focals": focals, "unique_focals": len(focals),
            "sfx_shots": sfx_n, "sfx_ratio": round(sfx_n / n, 2) if n else 0.0, "dof_opener_shots": dof_n,
            "top_repeated_terms": top_terms, "observations": obs,
        })
    return {
        "units": unit_entries,
        "episode": {
            "units": len(unit_entries), "shots": ep_shots, "asl": round(float(runtime) / ep_shots, 2) if ep_shots else 0.0,
            "sizes": ep_sizes, "unique_sizes": len(ep_sizes), "focals": ep_focals, "unique_focals": len(ep_focals),
            "non_optical": is_non_opt, "sfx_shots": ep_sfx, "sfx_ratio": round(ep_sfx / ep_shots, 2) if ep_shots else 0.0,
            "dof_opener_shots": ep_dof,
        },
    }


def check_speech(beats, speech, use_sapi, review, *, speech_norm=(), montage_order=False):
    by_beat, first_seen = collections.defaultdict(list), []
    for key, part, *_ in speech:
        if key not in by_beat:
            first_seen.append(key)
        by_beat[key].append(part)
    expected = [k for k, b in beats.items() if "line" in b]
    if (set(first_seen) != set(expected) or len(first_seen) != len(expected)) if montage_order else (first_seen != expected):
        review.flag("剧本", "说话节拍重复、缺失或顺序改变")
    for key in expected:
        raw_line = beats[key]["line"]
        if not (joins_line([apply_speech_norm(raw_line, speech_norm)], by_beat[key]) or joins_line([raw_line], by_beat[key])):
            review.flag("剧本", "对白未逐字复原 " + key)
    if not use_sapi:
        latin_ch = r"A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f\u1e00-\u1eff"
        for row in speech:
            key, line, window, label = row[:4]
            pace = row[4] if len(row) > 4 else "normal"
            fast = pace == "fast"
            han = len(re.findall(r"[\u3400-\u9fff]", line))
            latin = len(re.findall(rf"[{latin_ch}]+(?:['’][{latin_ch}]+)*", line))
            kana_hangul = len(re.findall(r"[\u3040-\u30ff\uac00-\ud7af]", line))
            digits = len(re.findall(r"\d", line))
            other_alpha = len(re.findall(rf"[^\W\d_\u3400-\u9fff\u3040-\u30ff\uac00-\ud7af{latin_ch}]", line))
            est = (
                han / (5.5 if fast else 4.5)
                + latin / (4.2 if fast else 3.45)
                + kana_hangul / (7.5 if fast else 6.0)
                + digits / (4.5 if fast else 3.5)
                + other_alpha / (14.0 if fast else 11.0)
            )
            win_f = float(window)
            if kana_hangul or other_alpha or (digits and not han and not latin):
                review.at(label)
                review.flag("视频", f"{key} 含非中英或纯数字口播，非 SAPI 仅按保守语速估算（{est:.2f}s / 窗 {win_f:.2f}s），请实测语速", 0)
            if est > win_f * 1.5:
                review.at(label)
                review.flag("视频", f"{key} 纸面口播严重超窗（估算 {est:.2f}s > 1.5×分配窗 {win_f:.2f}s），物理不可播")
            elif est > win_f:
                review.at(label)
                review.flag("视频", key + " 纸面口播过紧，先重排后实测", 6)
        return []
    measurements = say_time([{"text": row[1], "pace": row[4]} if (len(row) > 4 and row[4] == "fast") else row[1] for row in speech])
    for entry, row in zip(measurements, speech):
        key, _, window, label = row[:4]
        pace = row[4] if len(row) > 4 else "normal"
        review.at(label)
        entry.update(id=key, shot=label, window=float(window), pace=pace)
        if entry.get("status") == "unmeasured" or entry.get("active") is None:
            review.flag("视频", f"{key} SAPI 未实测（{entry.get('reason', 'unmeasured')}），请按语速人工复核", 0)
            continue
        active_sec = dec(entry["active"])
        status, margin = classify_sapi_margin(window, active_sec, pace=pace)
        if status == "overrun":
            review.flag("视频", key + " SAPI 净发声超窗，重排动作和切点")
        elif status == "tight_02":
            review.flag("视频", key + " 可用表演余量不足 0.2 秒", 4)
        elif status == "fast":
            review.flag("视频", f"{key} 启用 fast 快语速（Rate=2 净声 {sec(active_sec)}s，分配窗 {sec(window)}s，余量 +{sec(margin)}s），实片请重点复核口型与咬字清晰度", 0)
        elif status == "tight_soft":
            review.flag("视频", f"{key} SAPI 净声余量偏紧（净声 {sec(active_sec)}s，分配窗 {sec(window)}s，余量 +{sec(margin)}s，建议核对情感停顿与气口）", 0)
    return measurements


def _assemble_unit(plan, unit, scene, uid, layout, headers, results_shots, operator,
                   ref_meta, time, unit_spoken_parts, unit_obj, opts, review):
    profile, template, ratio, medium = opts["profile"], opts["template"], opts["ratio"], opts["medium"]

    def cfg(key, default=None):
        return _cfg(profile, plan, key, default)

    clips = [row["video"] for row in results_shots]
    unbound_items = _unit_unbound_assets(plan, unit, scene)

    # Shared pair-group completeness check across SD2.0 & neutral
    sd20_pairs = []
    for grp in opts["pair_groups"]:
        stems = [Path(plan["assets"][m]["file"]).stem for m in grp if m in plan["assets"] and plan["assets"][m].get("file")]
        if plan["model"] == "Seedance 2.0" and len(stems) == len(grp) and len(stems) >= 2:
            sd20_pairs.append(stems)
        elif set(grp).intersection(ref_meta["active_names"]) and not set(grp).issubset(ref_meta["active_names"]):
            review.flag("视频", "成对参考不全 " + " + ".join(grp))

    if plan["model"] == "Seedance 2.0":
        n = len(results_shots)
        if unbound := [f"{k}，{lk}" for k, v in unbound_items if (lk := _asset_lock_for_unit(v, uid, review)) not in layout]:
            layout = layout.rstrip("。") + "。" + "。".join(unbound)
        intro = ["多机位剪辑（multi-shot）。" if n > 1 else "单镜头（one-shot，无剪辑）。", _format_layout(layout, "⚠️空间布局")]
        if any("{" in clip for clip in clips) and plan.get("dialogue_rule"):
            intro.append("⚠️对白规则：" + plan["dialogue_rule"])
        intro.append(f"⚠️本视频严格只有{n}个镜头" + ("，镜间清晰硬切。" if n > 1 else "。"))
        video = "\n\n".join(filter(None, ["\n".join(headers), "\n".join(intro), *clips, style_tail(template, unit, time, ratio, review=review, medium=medium)]))
        strict_raw = cfg("strict_style")
        strict_check = bool(strict_raw) if strict_raw is not None else (True if (template is not None or profile is not None) else not opts["proposal_only"])
        bad, warn, _, _ = audit_unit(
            operator, video, ratio, sd20_pairs, strict_check,
            acting_shots={i for i, sh in enumerate(results_shots, 1) if sh["acting"]},
            fps=opts["fps"], no_music=opts["no_music"], medium=medium, object_only=unit_obj,
            max_seconds=cfg("max_seconds", 15), max_chars=cfg("max_chars", 5000),
            max_slots=tuple(cfg("max_slots", (9, 3, 3))), max_total_slots=cfg("max_total_slots", 12),
        )
        for msg in bad:
            review.flag("视频", msg)
        for msg in warn:
            cost = 0 if "（软提示）" in msg else (4 if "负向排雾或排补光词" in msg else 2)
            review.flag("表达", msg.replace("（软提示）", ""), cost)
        return video

    # Neutral (HappyWan default) unit assembly and verification
    min_s, max_s = dec(cfg("min_seconds", 2)), dec(cfg("max_seconds", 45))
    max_chars = int(cfg("max_chars", 25000))
    for cond, msg in (
        (time < min_s, f"单单元时长 {sec(time)}s 低于下限 {sec(min_s)}s"),
        (time > max_s, f"单单元时长 {sec(time)}s 超出上限 {sec(max_s)}s"),
        (cfg("integer_unit_seconds", False) and time != int(time), f"单单元时长 {sec(time)}s 须为整数秒"),
    ):
        if cond:
            review.flag("视频", msg)
    counts_3 = [ref_meta["counts"]["image"], ref_meta["counts"]["video"], ref_meta["counts"]["audio"]]
    for msg in check_ref_caps(counts_3, tuple(cfg("max_slots", (50, 10, 10))), int(cfg("max_total_refs", 70)), require_visual_for_audio=False):
        review.flag("视频", msg)

    unbound = []
    for nm, a in unbound_items:
        ltxt = _asset_lock_for_unit(a, uid, review).rstrip("。")
        vc = _clean_voice_desc(a, plan["voices"], nm) if nm in ref_meta["voice_in_header"] else ""
        unbound.append(f"{nm}：{ltxt}{f'；声线：{vc}' if vc else ''}。")
    req_raw = cfg("require_style")
    require_style = bool(req_raw) if req_raw is not None else (profile is not None)
    raw_style, unit_style = unit.get("style"), ""
    if raw_style is not None:
        if isinstance(raw_style, dict) and template:
            unit_style = style_tail(template, unit, time, ratio, review=review, require_footer=False, medium=medium)
        elif isinstance(raw_style, str):
            unit_style = review.clean(raw_style, allow_newlines=True)
        else:
            review.flag("视频", "neutral 单元 style 须为非空字符串（或配模板的字典）")
    elif require_style or not opts["proposal_only"]:
        review.flag("视频", "缺少单元风格与声音声明（neutral 须显式声明音频与音乐策略；最小试拍提案请显式设 proposal_only: true）")

    if unit_style:
        st_err, st_warn = check_style_policy(
            unit_style, medium=medium, object_only=unit_obj, fps=opts["fps"], no_music=opts["no_music"],
            require_fields=require_style, mode="neutral",
        )
        for msg in st_err:
            review.flag("视频", msg)
        for kind, msg in st_warn:
            review.flag("表达", msg.replace("（软提示）", ""), 0 if kind in ("cg", "perf_len") else 4)

    is_one_shot = unit.get("one_shot") is True or (unit.get("one_shot") is not False and len(results_shots) == 1 and time >= Decimal("8"))
    layout_block = ("单镜头连续拍摄（one-shot，全程无剪辑）。\n" if is_one_shot else "") + _format_layout(layout, "空间布局")
    video = "\n\n".join(filter(None, ["\n".join([*headers, *unbound]), layout_block, *clips, unit_style or scene["look"]]))
    if len(video) > max_chars:
        review.flag("视频", f"单单元提示词长度 {len(video)} 超过上限 {max_chars} 字符")
    v_ns = _strip_unit_speech(video, unit_spoken_parts)
    if "剧情概述：" in v_ns:
        review.flag("视频", "剧情概述不得写入可复制视频提示词")
    for pat, cat, msg, cost in (
        (LEAK, "视频", "提示词含元信息或文件名泄漏：", None),
        (BRANCH_LEAK_RE, "表达", "提示词残留未收束的条件分支说明：", 3),
        (CROSS_UNIT_REF, "连续", "含跨单元相对指代，独立片段须自洽写出开场状态：", None),
    ):
        if m := pat.search(v_ns):
            review.flag(cat, msg + m[0], cost)
    for idx_r, row in enumerate(results_shots):
        sh_ns = _strip_unit_speech(row["video"], unit_spoken_parts)
        raw_steps = row["shot"].get("steps")
        step_acts = [
            _strip_unit_speech(st["action"], unit_spoken_parts)
            for st in (raw_steps if isinstance(raw_steps, list) else ())
            if isinstance(st, dict) and isinstance(st.get("action"), str)
        ]
        raw_act = row["shot"].get("acting")
        perf_txts = [f"{v.get('cue', '')} {v.get('response', '')}" for v in raw_act.values() if isinstance(v, dict)] if isinstance(raw_act, dict) else []
        for kind, val, _ in scan_shot_common(row["shot"]["light"], step_acts, sh_ns, row["start"], row["stop"], is_first=(idx_r == 0), neutral=True, acting_texts=perf_txts):
            if kind == "pink_light":
                review.flag("表达", f"{row['id']} 光影含白象式负向词：{val}", 4)
            elif kind == "screen_side":
                review.flag("连续", f"{row['id']} 动作步含静态画面方位词（静态站位归机位栏；静止凝视宜写实景目标或「目光未移」，发生视线转移时按实际眼动或转头幅度描写，确有叙事需要可留存）：{val}", 0)
            elif kind == "acting_screen_side":
                review.flag("连续", f"{row['id']} 微表演含静态画面方位词（静态朝向归机位栏；静止凝视宜写实景目标或「目光未移」，发生视线转移时按实际眼动或转头幅度描写，确有叙事需要可留存）：{val}", 0)
            elif kind == "shot1_prev":
                review.flag("连续", "单元首镜含跨片段相对指代，首镜须自洽写出开场状态：" + val)
            elif kind == "stiff":
                review.at(row["id"])
                review.flag("表达", f"含过度僵硬措辞「{val}」，人物表演或镜头建议改为可见受力、视线落点与自然呼吸描写", 0)
                review.at(uid)
            elif kind == "time_pt":
                review.at(row["id"])
                review.flag("动作", f"镜内时间触发点「{val}」不在本镜绝对时间窗 [{sec(row['start'])}–{sec(row['stop'])}s] 内，须换算为绝对时刻")
                review.at(uid)
    for m_ref in NEUTRAL_REF_RE.finditer(v_ns):
        if m_ref.group(0) not in ref_meta["valid_tokens"]:
            review.flag("视频", "正文引用了未上传的参考编号 " + m_ref.group(0))
    if opts["ref_syntax"] == "at":
        for m_at in AT_HANDLE_RE.finditer(v_ns):
            if m_at.group(1) not in ref_meta["valid_at_handles"]:
                review.flag("视频", "正文引用了未上传的参考句柄 @" + m_at.group(1))
    if m_sym := (SD20_SYMBOL_ALLOW_AT_RE if opts["ref_syntax"] == "at" else SD20_SYMBOL_RE).search(v_ns):
        review.flag("表达", "neutral 提示词混入 SD2.0 专用符号：" + m_sym[0], 3)
    return video


def _validate_board_config(plan, source, profile, template, use_sapi, ledger, speech_norm, review):
    _check_plan_schema(plan, profile, review)
    norm_pairs = parse_speech_norm(plan.get("speech_norm")) + parse_speech_norm((profile or {}).get("speech_norm")) + parse_speech_norm(speech_norm)
    beats = source_check(plan, source, review, speech_norm=norm_pairs)
    model, ratio, project = plan["model"], plan["ratio"], profile is not None
    if model not in ("neutral", "Seedance 2.0"):
        raise ValueError(f"仅支持 neutral 或 Seedance 2.0 的结构化草案，请按 SKILL.md 路由其他平台（收到 {model!r}）")
    ratio_pat = r"[1-9]\d*(?:\.\d+)?:[1-9]\d*(?:\.\d+)?" if model == "neutral" else r"[1-9]\d*:[1-9]\d*"
    if not isinstance(ratio, str) or not re.fullmatch(ratio_pat, ratio):
        if model == "Seedance 2.0":
            raise ValueError(f"Seedance 2.0 仅支持整数画幅比（如 9:16、16:9、21:9；宽银幕 2.39:1 请映射为 21:9），收到 {ratio!r}")
        raise ValueError(f"无效画幅比 {ratio!r}（示例：9:16、16:9、2.39:1）")
    if plan.get("profile_required") and not profile:
        raise ValueError("此方案须传入项目配置")
    if project:
        if (model, ratio) != (profile.get("model", model), profile.get("ratio", ratio)) or (profile.get("version") and not template):
            raise ValueError("配置与模型、画幅或风格文件不符")
        if profile.get("version"):
            for key in ("doc_id", "stage", "status", "version", "last_updated", "upstream_sources", "downstream_targets", "canon_locks"):
                if key not in plan.get("frontmatter", {}):
                    review.flag("视频", "文件头缺 " + key)
            fm = re.match(r"^---\r?\n(.*?)\r?\n---", template, re.S)
            fm_ver = re.search(r"(?m)^version\s*:\s*[\"']?([^\"'\r\n#]+?)[\"']?\s*(?:#.*)?$", fm.group(1)) if fm else None
            if not fm_ver or fm_ver.group(1).strip() != str(profile["version"]).strip():
                review.flag("视频", "风格锁版本已改变，重新核对配置")
        if profile.get("sapi") and any("line" in b for b in beats.values()) and not use_sapi:
            review.flag("视频", "项目要求 --sapi 实测")
    medium = _cfg(profile, plan, "medium", "photoreal")
    if not isinstance(medium, str) or medium not in VALID_MEDIUMS:
        raise ValueError(f"不支持的 medium {medium!r}（合法值：{'/'.join(VALID_MEDIUMS)}）")
    if not beats or not plan["units"] or not plan["title"].strip():
        raise ValueError("缺剧本节拍、单元或片名")
    ledger_cells = [c.strip().strip("`").strip() for r in (ledger or "").splitlines() if r.startswith("|") for c in r.strip().strip("|").split("|")]
    for key, a in plan["assets"].items():
        a["lock"] = review.clean(a["lock"])
        if project and a.get("file"):
            fn = re.split(r"[/\\]", a["file"])[-1]
            fn_re = re.compile(rf"(?<![A-Za-z0-9_\u4e00-\u9fff._-]){re.escape(fn)}(?![A-Za-z0-9_\u4e00-\u9fff._-])")
            if not ledger_cells or not any(c == fn or c.endswith(("/" + fn, "\\" + fn)) or fn_re.search(c) for c in ledger_cells):
                review.flag("连续", "文件未见于项目台账 " + fn)
        if a.get("file") and (not a.get("role") or "@" in a["file"] or re.search(r"\s", a["file"])):
            review.flag("视频", "参考文件需有清楚角色与合法句柄（文件名不可含 @ 或空白） " + key)
        if a["kind"] not in ("audio", "image", "video") or (a["kind"] == "audio" and not a.get("file")):
            review.flag("连续", "资产类型或音频文件缺失 " + key)
    if (pnodes := plan.get("post_nodes")) is not None:
        if not isinstance(pnodes, list):
            review.flag("视频", "post_nodes 须为数组")
        else:
            for idx_pn, node in enumerate(pnodes, 1):
                if not isinstance(node, dict) or not (node.get("shot") or node.get("unit")) or not node.get("spec"):
                    review.flag("视频", f"post_nodes[{idx_pn}] 须包含 shot/unit 与 spec")
                else:
                    for k in ("shot", "unit", "spec", "type", "handoff"):
                        if node.get(k):
                            review.clean(str(node[k]))
    default_acting_mode = "inline" if model == "neutral" else "separate"
    ref_syntax, micro_acting_mode, default_pace = _cfg(profile, plan, "ref_syntax", "index"), _cfg(profile, plan, "micro_acting_mode", default_acting_mode), _cfg(profile, plan, "pace", "normal")
    if model == "neutral" and ref_syntax not in ("index", "at"):
        raise ValueError("neutral 的 ref_syntax 仅支持 index 或 at")
    if micro_acting_mode not in ("separate", "inline"):
        raise ValueError("micro_acting_mode 仅支持 separate 或 inline")
    if default_pace not in ("normal", "fast"):
        raise ValueError(f"不支持的 pace {default_pace!r}（仅支持 normal 或 fast）")
    return beats, {
        "norm_pairs": norm_pairs, "model": model, "ratio": ratio, "project": project, "medium": medium,
        "ref_syntax": ref_syntax, "micro_acting_mode": micro_acting_mode, "default_pace": default_pace,
        "fps": _norm_fps(_cfg(profile, plan, "fps", "24fps")), "no_music": _cfg(profile, plan, "no_music", True),
        "proposal_only": bool(_cfg(profile, plan, "proposal_only", False)), "profile": profile, "template": template,
        "pair_groups": _resolve_pair_groups(plan, profile),
    }


def compile_board(plan, source, profile=None, template=None, use_sapi=False, ledger=None, *,
                  assets_dir=None, speech_norm=None, svg_dirs=None):
    plan = copy.deepcopy(plan)
    review = Review()
    beats, opts = _validate_board_config(plan, source, profile, template, use_sapi, ledger, speech_norm, review)
    model, ratio, project, medium = opts["model"], opts["ratio"], opts["project"], opts["medium"]
    montage_order = bool(plan.get("montage_order"))
    non_char_role_re = re.compile(r"^(?:(?:G-)?[SPV]\d|场景|实景|道具|载具|车辆|物件|静物|建筑|环境)|(?:场景|实景|道具|载具|物件|比例锚|空镜|环境)参考", re.I)
    char_role_kw_re = re.compile(r"人物|角色|主角|配角|反派|造型|定妆|群演")
    scene_assets = {sc["asset"] for sc in plan["scenes"].values() if sc.get("asset")}
    shot_char_refs = (
        set(plan.get("voices") or ())
        | {b["speaker"] for b in plan["beats"] if isinstance(b, dict) and b.get("speaker")}
        | {
            nm for u in plan["units"] for sh in u["shots"]
            for nm in (
                *(sh.get("faces") or ()),
                *(sh["acting"].keys() if isinstance(sh.get("acting"), dict) else ()),
                *(lk[0] for lk in (sh.get("looks") or ()) if isinstance(lk, (list, tuple)) and lk and isinstance(lk[0], str)),
            )
        }
    )
    char_assets = set()
    for nm, a in plan["assets"].items():
        if a.get("kind") != "image" or nm in scene_assets:
            continue
        role_s, fname_s = str(a.get("role") or "").strip(), Path(str(a.get("file") or "")).name
        if re.match(r"^(?:G-)?[SPV]\d", fname_s, re.I) or re.match(r"^(?:G-)?[SPV]\d", role_s, re.I):
            continue
        if nm in shot_char_refs or _HTML_CHAR_RE.match(role_s) or _HTML_CHAR_RE.match(fname_s):
            char_assets.add(nm)
        elif not non_char_role_re.search(role_s) and char_role_kw_re.search(role_s):
            char_assets.add(nm)
    owned, speech, results, seen = [], [], [], set()
    shot_seq, owner_shot_idx, jcut_refs = 0, {}, []
    svg_owners, svg_orig_names = collections.defaultdict(list), {}
    check_svg_dirs = [
        Path(d) for d in (
            *(svg_dirs or ()),
            *((assets_dir if isinstance(assets_dir, (list, tuple)) else [assets_dir]) if assets_dir is not None else ()),
        ) if d
    ]
    svg_dir_idx = collect_svg_files(svg_dirs=check_svg_dirs)[1] if (assets_dir is not None or svg_dirs is not None) else None
    sides, last_h_looks, previous_scene, axis, previous_shot, runtime, scene_exit_states = {}, {}, None, None, None, Decimal(0), {}

    for unit in plan["units"]:
        uid, scene_id = unit["id"], unit["scene"]
        review.at(uid)
        if scene_id not in plan["scenes"]:
            review.flag("连续", f"引用未知场景 {scene_id}")
            continue
        scene = plan["scenes"][scene_id]
        _check_keys(unit, "unit", uid, review)
        if (bsvg := unit.get("blocking_svg")) is not None:
            bf_valid = None
            if isinstance(bsvg, dict):
                _check_keys(bsvg, "blocking_svg", f"{uid}.blocking_svg", review)
                bf, bc = bsvg.get("file"), bsvg.get("caption")
                if not isinstance(bf, str) or not bf.strip() or not bf.strip().lower().endswith(".svg"):
                    review.flag("表达", "blocking_svg.file 须为非空 .svg 路径或文件名")
                else:
                    bf_valid = bf.strip()
                if bc is not None and not isinstance(bc, str):
                    review.flag("表达", "blocking_svg.caption 须为字符串")
            elif not isinstance(bsvg, str) or not bsvg.strip() or not bsvg.strip().lower().endswith(".svg"):
                review.flag("表达", "blocking_svg 须为非空 .svg 路径字符串或 {file, caption} 对象")
            else:
                bf_valid = bsvg.strip()
            if bf_valid:
                bkey = Path(bf_valid).name.lower()
                svg_owners[bkey].append(uid)
                svg_orig_names.setdefault(bkey, Path(bf_valid).name)
                if svg_dir_idx is not None and resolve_svg_file(bf_valid, base_dirs=check_svg_dirs, by_base=svg_dir_idx) is None:
                    if assets_dir is not None:
                        review.flag("视频", f"本地俯视调度图文件缺失：{bf_valid}")
                    else:
                        review.flag("表达", f"本地未找到俯视调度图文件：{bf_valid}（离线 HTML 将降级回首尾态与轴线）", 0)
        if results and uid != f"U-{int(results[-1]['unit']['id'][2:]) + 1:02}":
            review.flag("连续", "单元编号跳号或错序")
        if not unit["shots"] or uid in seen or not re.fullmatch(r"U-\d{2,}", uid):
            raise ValueError("无镜头、单元编号错误或重复 " + uid)
        seen.add(uid)
        if previous_scene != scene_id:
            if previous_scene is not None:
                scene_exit_states[previous_scene] = dict(state)
                if not unit.get("transition"):
                    review.flag("连续", "场景改变缺过场依据或道具接力")
            target_state = scene["opening"] if (unit.get("reset_scene") or scene_id not in scene_exit_states) else scene_exit_states[scene_id]
            if previous_scene:
                carry_keys = set(unit.get("carry", []))
                for key in unit.get("carry", []):
                    if key not in state or target_state.get(key) != state[key]:
                        review.flag("连续", "跨场接力不符 " + key)
                if not carry_keys and (mutated := sorted(k for k in state.keys() & target_state.keys() if state[k] != target_state[k])):
                    review.flag("连续", f"跨场同名状态键「{'、'.join(mutated[:3])}」未入 carry 且状态改变，确认是否系刻意时间跳跃", 0)
            sides, last_h_looks, axis, previous_shot, state, previous_scene = {}, {}, None, None, dict(target_state), scene_id

        extra_assets = _unit_extra_assets(plan, unit)
        rows, headers, ref_meta = collect_refs(plan, unit, review, neutral=(model == "neutral"), ref_syntax=opts["ref_syntax"], pairs=opts["pair_groups"])
        if assets_dir is not None:
            base_dirs = [Path(d) for d in (assets_dir if isinstance(assets_dir, (list, tuple)) else [assets_dir]) if d]
            for name in sorted(ref_meta["active_names"]):
                if (raw_file := plan["assets"][name].get("file")) and not any(
                    ((p_raw := Path(raw_file)).is_absolute() and p_raw.is_file()) or (bd / p_raw).is_file() or (bd / p_raw.name).is_file()
                    for bd in base_dirs
                ):
                    review.flag("视频", f"本地参考文件缺失：{raw_file}（查找目录：{', '.join(str(b) for b in base_dirs)}）")
        layout = review.clean(unit["layout"], allow_newlines=True)
        if unit.get("plan_b") is not None and (str(unit["plan_b"]).strip() != "" or not isinstance(unit["plan_b"], str)):
            unit["plan_b"] = review.clean(unit["plan_b"], check_vague=False, field="plan_b")
        if model == "neutral":
            _check_neutral_spatial(layout, "空间布局", review)
        for field in ("where", "look"):
            review.clean(scene[field], check_vague=(field == "look"), field=f"{scene_id}.{field}")
        for field in ("conflict", "turn", "mood", "sensory_contrast"):
            if scene.get(field) is not None and (str(scene[field]).strip() != "" or not isinstance(scene[field], str)):
                review.clean(scene[field], check_vague=False, field=f"{scene_id}.{field}")

        results_shots, spoken_offscreen, unit_spoken_parts, time = [], set(), [], Decimal(0)
        for i, s in enumerate(unit["shots"], 1):
            shot_seq += 1
            sid = f"{uid}-S{i:02}"
            review.at(sid)
            _check_keys(s, "shot", sid, review)
            for fk, allow_missing, allow_none, msg in (
                ("visible", False, False, "visible 须为资产名数组"),
                ("offscreen", True, False, "offscreen 须为资产名数组"),
                ("owns", False, True, "owns 须为节拍编号数组"),
                ("continues", True, True, "continues 须为节拍编号数组"),
                ("j_cut", True, True, "j_cut 须为节拍编号数组"),
            ):
                if allow_missing and fk not in s:
                    continue
                if s.get(fk) is None:
                    if allow_none:
                        s[fk] = []
                    elif not allow_missing:
                        review.flag("剧本", msg)
                        s[fk] = []
                elif not isinstance(s[fk], list):
                    review.flag("剧本", msg)
                    s[fk] = []
            for idx_st, st_obj in enumerate(s.get("steps", ()) if isinstance(s.get("steps"), list) else (), 1):
                _check_keys(st_obj, "step", f"{sid}.steps[{idx_st}]", review)
            if isinstance(s.get("acting"), dict):
                for act_nm, act_obj in s["acting"].items():
                    _check_keys(act_obj, "acting", f"{sid}.acting[{act_nm}]", review)
            for k in SHOT_TEXT + ["axis", "lens"]:
                if k == "lens" and medium in NON_OPTICAL_MEDIUMS and not str(s.get("lens") or "").strip():
                    s["lens"] = ""
                elif k == "focus" and not str(s.get("focus") or "").strip() and EXPLICIT_FOCUS_RE.search(str(s.get("move") or "")):
                    s["focus"] = ""
                else:
                    s[k] = review.clean(s[k], check_vague=(k not in NON_VISUAL_SHOT_FIELDS), field=k)
            s["cut"] = review.clean(s["cut"], check_vague=False) if (i < len(unit["shots"]) or s.get("cut")) else ""
            if s.get("plan_b") is not None and (str(s["plan_b"]).strip() != "" or not isinstance(s["plan_b"], str)):
                s["plan_b"] = review.clean(s["plan_b"], check_vague=False, field="plan_b")
            is_vis_ins = bool(s.get("visual_insert"))
            if is_vis_ins:
                if s["owns"] or s.get("continues") or s.get("j_cut"):
                    review.flag("剧本", "visual_insert 纯视觉插镜不可同时绑定 owns、continues 或 j_cut")
                if any(isinstance(st, dict) and "speech" in st for st in (s["steps"] if isinstance(s.get("steps"), list) else ())):
                    review.flag("剧本", "visual_insert 纯视觉插镜不可夹带对白")
            if (not is_vis_ins and not (s["owns"] or s.get("continues"))) or len(set(s["visible"])) != len(s["visible"]):
                review.flag("剧本", "缺新增信息或重复主体")
            for k in s.get("continues", []):
                if k not in beats:
                    review.flag("剧本", "continues 引用未知节拍 " + str(k))
                elif k not in owned:
                    review.flag("剧本", "接续尚未发生的节拍 " + k)
            valid_scenes = {scene_id, *(unit.get("extra_scenes") or ())}
            for k in s["owns"]:
                if k not in beats:
                    review.flag("剧本", "owns 引用未知节拍 " + str(k))
                else:
                    if beats[k]["scene"] not in valid_scenes:
                        review.flag("剧本", "原文场次不符 " + k)
                    owner_shot_idx.setdefault(k, shot_seq)
            for k in s.get("j_cut", []):
                if k not in beats:
                    review.flag("剧本", "j_cut 引用未知节拍 " + str(k))
                elif "line" not in beats[k]:
                    review.flag("剧本", f"j_cut 节拍 {k} 无对白，仅对白先声可使用 j_cut")
                elif k in owned or k in s["owns"]:
                    review.flag("剧本", f"j_cut 节拍 {k} 已被当前或前镜归属，接续请用 continues")
                else:
                    jcut_refs.append((shot_seq, sid, k))
            owned.extend(k for k in s["owns"] if k in beats)
            declared = set(s["visible"]) | set(s.get("offscreen", [])) | {scene["asset"]} | extra_assets
            pic_txt = " ".join([s["composition"], s["light"]] + [x["action"] for x in (s["steps"] if isinstance(s.get("steps"), list) else ()) if isinstance(x, dict) and isinstance(x.get("action"), str)])
            for name, asset in plan["assets"].items():
                if asset["kind"] == "image" and len(name) >= 2 and name in pic_txt and name not in declared:
                    pic_clean = re.sub(
                        rf"(?:想起|回忆|提到|说起|提及|念及|望向|瞥向|看向|扫向|朝向|面向|钉向|转向|回望|紧盯|冷望|听见[^，。；\n]{{0,6}})(?:[^，。；\n]{{0,4}})?{re.escape(name)}"
                        rf"|等{re.escape(name)}(?:表态|开口|回应|答复)"
                        rf"|{re.escape(name)}(?:的)?(?:亲笔|字迹|笔迹|签名|旧照|照片|铃声|提示音|震动声|响起|的回忆|的往事|背影|声音|脚步声|气息|方向|一侧)",
                        "", pic_txt,
                    )
                    if name in pic_clean:
                        review.flag("连续", "正文提及未登记可见或画外资产 " + name)
            for name in s["visible"]:
                if name in plan["assets"] and any(w in pic_txt for w in plan["assets"][name].get("conflicts", [])):
                    review.flag("连续", "画面与当前资产版本矛盾 " + name)
            if previous_shot:
                if previous_shot["purpose"] == s["purpose"]:
                    review.flag("导演", "与前镜叙事目的完全相同，复核是否提供新视觉信息", 0)
                if not s.get("intentional_repeat") and all(previous_shot[k] == s[k] for k in ("size", "angle", "composition", "move")):
                    review.flag("导演", "同机位同构图，确认是有意重复修辞或考虑变景别/合并", 0)
            previous_shot = s
            hfov = camera_check(s, review, ratio, medium=medium)
            if model == "neutral":
                _check_neutral_spatial(" ".join([s["axis"], s["composition"], s["light"]] + [x["action"] for x in (s["steps"] if isinstance(s.get("steps"), list) else ()) if isinstance(x, dict) and isinstance(x.get("action"), str)]), "镜头正文", review)
            if project and sum(1 for n in s["visible"] if n in char_assets) > 1 and hfov is None and medium not in NON_OPTICAL_MEDIUMS:
                review.flag("构图", "多人镜缺视锥边界点")
            if "in" not in s:
                s["in"] = state.copy()
                review.repairs.append(sid + " 从上一镜终态补齐首态")
            if isinstance(s.get("steps"), list) and s["steps"] and isinstance(s["steps"][-1], dict) and "until" not in s["steps"][-1]:
                s["steps"][-1]["until"] = s["seconds"]
                review.repairs.append(sid + " 末步按定长闭合")
            continuity(s, state, sides, axis, review, last_h_looks)
            state, axis, stop = (s["out"] if isinstance(s.get("out"), dict) else state), s["axis"], time + dec(s["seconds"])
            if stop <= time:
                review.flag("视频", "镜长必须为正")
            action = build_steps(
                s, time, stop, beats, plan["voices"], speech, review, model == "neutral",
                ref_syntax=opts["ref_syntax"], audio_index_by_speaker=ref_meta["audio_index_by_speaker"],
                voice_in_header=ref_meta["voice_in_header"], spoken_offscreen=spoken_offscreen,
                speech_norm=opts["norm_pairs"], unit_spoken_parts=unit_spoken_parts, default_pace=opts["default_pace"],
            )
            if s.get("cut_on") and i == len(unit["shots"]):
                review.flag("连续", "单元尾镜不可虚构下一镜编号")
            if "read_point" in s:
                anchor = review.clean(s["read_point"])
                focal_txt = (s["move"] + " " + s["focus"]) if (not s["focus"] or EXPLICIT_FOCUS_RE.search(s["move"])) else s["focus"]
                if anchor not in s["composition"] or anchor not in focal_txt:
                    review.flag("构图", "必读部位未同时进入构图和落焦 " + anchor)
            acting = performance(s, plan["voices"], beats, review, micro_acting_mode=opts["micro_acting_mode"], medium=medium, pace=opts["default_pace"])
            video, _ = serialize_shot(plan, s, i, time, stop, action, acting, review, neutral=(model == "neutral"), micro_acting_mode=opts["micro_acting_mode"])
            results_shots.append(dict(id=sid, shot=s, video=video, hfov=hfov, acting=bool(acting), start=time, stop=stop))
            time = stop

        review.at(uid)
        if time != dec(unit["seconds"]):
            review.flag("视频", "分镜合计与单元时长不同")
        bridges = sum(1 for idx_s, sh_s in enumerate(unit["shots"], 1) if idx_s > 1 and sh_s.get("bridge"))
        if len(unit["shots"]) >= 4 and bridges >= 3 and bridges / (len(unit["shots"]) - 1) > 0.6:
            review.flag("连续", f"本单元 {bridges}/{len(unit['shots']) - 1} 个切点使用 bridge，复核是否滥用 bridge 绕过同侧轴线守恒", 0)
        runtime += time
        if project:
            for nm in set().union(*(set(s["visible"]) for s in unit["shots"])) | {scene["asset"]} | extra_assets:
                if nm in plan["assets"] and not plan["assets"][nm].get("file") and not plan["assets"][nm].get("text_only_reason"):
                    review.flag("视频", "未绑定视觉参考或记录文字方案依据 " + nm)
        scene_exit_states[scene_id] = dict(state)
        unit_obj = bool(unit.get("object_only", _cfg(profile, plan, "object_only", False)))
        op_head = f"【Unit {uid} 操作员上传清单】" + ("（纯器物/无人物单元）" if model == "Seedance 2.0" and unit_obj else "")
        operator = "\n".join([op_head, *rows]) + ("\n文字提案，未绑定参考文件" if model == "Seedance 2.0" and not rows else "")
        video = _assemble_unit(plan, unit, scene, uid, layout, headers, results_shots, operator, ref_meta, time, unit_spoken_parts, unit_obj, opts, review)
        eff_cfg = {"fps": opts["fps"], "no_music": opts["no_music"], "ref_syntax": opts["ref_syntax"], "medium": medium, "assets": plan["assets"]}
        results.append(dict(unit=unit, shots=results_shots, operator=operator, video=video, ref_meta=ref_meta, spoken_parts=unit_spoken_parts, effective=eff_cfg))

    review.at("全局")
    for j_idx, j_sid, k in jcut_refs:
        if owner_shot_idx.get(k, -1) <= j_idx:
            review.at(j_sid)
            review.flag("剧本", f"j_cut 先声节拍 {k} 须由后续镜头在 owns 中归属")
            review.at("全局")
    for bkey, uids in svg_owners.items():
        if len(uids) > 1:
            review.flag("连续", f"多个单元复用同一俯视调度图「{svg_orig_names[bkey]}」（{'、'.join(uids)}），确认是否为同实景完全共享固定站位与机位组，否则请拆分为独立单元 SVG", 0)
    if (len(owned) != len(beats) or set(owned) != set(beats)) if montage_order else (owned != list(beats)):
        review.flag("剧本", "节拍未按序唯一归属，核对漏拍、重复和提前揭示")
    if runtime != dec(plan["seconds"]):
        review.flag("视频", "总时长与目标不符，先核对获准的实装时长")
    timing = check_speech(beats, speech, use_sapi, review, speech_norm=opts["norm_pairs"], montage_order=montage_order)
    report = review.report()
    report.update(
        seconds=float(runtime), shots=sum(len(u["shots"]) for u in results), chars=[len(u["video"]) for u in results],
        sapi=timing, acting_shots=[s["id"] for u in results for s in u["shots"] if s["acting"]],
        craft_summary=_build_craft_summary(plan, results, medium, runtime),
    )
    return results, report


def state_text(state):
    return "，".join(f"{k} {v}" for k, v in state.items())


def _md_row(cells):
    return "| " + " | ".join(str(x).replace("|", r"\|") for x in cells) + " |"


def _md_table(title, headers, rows, lead=""):
    return [
        "", f"## {title}", "", *([lead, ""] if lead else []),
        _md_row(headers), "|" + "|".join(["---"] * len(headers)) + "|", *(_md_row(r) for r in rows),
    ]


def markdown(plan, results, report):
    eff = (results[0].get("effective") if results else None) or {}
    if eff.get("assets"):
        plan = {**plan, "assets": eff["assets"]}
    fence, beats = chr(96) * 3, {b["id"]: b for b in plan["beats"]}
    ratio_disp = f"{plan['ratio']}（API 投放映 21:9）" if (plan["model"] == "neutral" and plan["ratio"] == "2.39:1") else plan["ratio"]
    doc = [f"# {plan['title']}", f"{plan['model']} · {ratio_disp} · {sec(plan['seconds'])} 秒 · "
           f"{report['shots']} 镜 · 文本检查最低 {report['minimum']}/100", "视频按单元整段使用。", "", "## 视觉档案", ""]
    if plan.get("notes"):
        doc[2:2] = ["", plan["notes"], ""]
    doc.extend(f"- **{nm}**　{a['lock']}" for nm, a in plan["assets"].items())

    asset_uses, scene_last = collections.defaultdict(list), {}
    audio_by_spk = collections.defaultdict(list)
    for anm, aobj in plan["assets"].items():
        if aobj.get("kind") == "audio" and aobj.get("for"):
            audio_by_spk[aobj["for"]].append(anm)

    for result in results:
        unit, scene = result["unit"], plan["scenes"][result["unit"]["scene"]]
        asset_uses[scene["asset"]].append(f"{unit['id']}(场景)")
        for ex_a in _unit_extra_assets(plan, unit):
            asset_uses[ex_a].append(f"{unit['id']}(跨室)")
        scene_last[unit["scene"]] = (unit["id"], result["shots"][-1]["id"], result["shots"][-1]["shot"])

        doc += ["", f"## 单元 {unit['id']} · {unit['scene']} {scene['where']} · {sec(unit['seconds'])} 秒"]
        if unit.get("plot_overview"):
            doc.append(f"> **剧情概述**：{unit['plot_overview']}")
        if unit.get("plan_b"):
            doc.append(f"> **Plan B 拆镜预案**：{unit['plan_b']}")
        scene_summary = "。 ".join(
            str(scene.get(k)).strip().rstrip("。") for k in ("conflict", "turn", "mood", "sensory_contrast")
            if scene.get(k) and str(scene.get(k)).strip()
        )
        shot_rows = []
        for row in result["shots"]:
            s = row["shot"]
            owns_s = s.get("owns") or []
            tags = owns_s + [f"续{k}" for k in (s.get("continues") or [])] + [f"前声{k}" for k in (s.get("j_cut") or [])] + (["视觉插镜"] if s.get("visual_insert") else [])
            shot_rows.append([row["id"] + (" " + "、".join(tags) if tags else ""), sec(s["seconds"]) + "s",
                              " ".join(filter(None, [s["size"], s["lens"], s["angle"], s["composition"]])),
                              f"{s['move']}，{s['reason']}", s["purpose"], s["cut"] or "—"])
            for nm in s["visible"]:
                asset_uses[nm].append(row["id"])
            for nm in s.get("offscreen", ()):
                asset_uses[nm].append(f"{row['id']}(画外)")
            for st in s["steps"]:
                if "speech" in st:
                    for anm in audio_by_spk.get(beats[st["speech"][0]].get("speaker"), ()):
                        asset_uses[anm].append(row["id"])
        doc += [scene_summary + ("。" if scene_summary else ""), unit.get("transition", ""), unit["layout"], "",
                "| 镜号与原文 | 时长 | 景别、机位及构图 | 运镜及动机 | 叙事目的 | 衔接 |", "|---|---|---|---|---|---|",
                *(_md_row(r) for r in shot_rows)]
        for row in result["shots"]:
            s = row["shot"]
            refs = (s.get("owns") or []) + (s.get("continues") or []) + (s.get("j_cut") or [])
            ref_line = "原文　" + (" / ".join(f"{k} {beats[k]['quote']}" for k in refs) if refs else "视觉插镜（无对应原文节拍）")
            center_seg = f"　视觉重心（画幅百分比）{s['center']}" if s.get("center") is not None else ""
            doc += ["", f"### {row['id']} · {s['purpose']}", ref_line, "",
                    f"轴侧　{s['axis']}　{s.get('bridge', '')}{center_seg}", "",
                    "接入　" + state_text(s["in"]), "", "交出　" + state_text(s["out"]), ""]
            if row["hfov"]:
                doc.append(f"设计水平视场角 {row['hfov']}°，按提案画门及镜头坐标计算。")
            if s.get("plan_b"):
                doc.append(f"Plan B 拆镜预案　{s['plan_b']}")
            doc += ["", "**视频镜内段落**", fence + "shot", row["video"], fence]
        if plan["model"] != "neutral" or "\n" in result["operator"]:
            doc += ["", "### 操作员上传清单", fence + "text", result["operator"], fence]
        doc += ["", "### 单元视频提示词", fence + "text", result["video"], fence]

    if plan.get("post_nodes"):
        doc += _md_table("后期合成台账（POST_NODES）", ["镜号 / 单元", "类型", "画面净面与合成要求", "交接说明"], [
            [it.get("shot") or it.get("unit") or "—", it.get("type") or "后期合成", it.get("spec") or "", it.get("handoff") or "交离线 NLE / 后期合成"]
            for it in plan["post_nodes"]
        ])
    if report["sapi"]:
        doc += _md_table("口播容量实测", ["镜号", "台词", "原始秒", "净秒", "分配秒"], [
            [it["shot"], it["id"], it["raw"], "未测" if it.get("active") is None else it["active"], it["window"]] for it in report["sapi"]
        ], lead="Windows SAPI 中性合成，净发声剔除首尾低于 −40 dBFS 的静音采样（未测项已标明原因）。")
    if (cs := report.get("craft_summary")) and cs.get("units"):
        ep_cs = cs.get("episode", {})
        is_non_opt = bool(ep_cs["non_optical"]) if "non_optical" in ep_cs else plan.get("medium", "photoreal") in NON_OPTICAL_MEDIUMS
        doc += _md_table("导演视听多样性体检（仅统计参考，不扣分）",
                         ["单元", "镜数", "字数", "ASL", "景别数", "焦段数", "音效占比", "景深开句", "高频词（≥6次）", "观察参考"], [
                             [r["unit"], r["shots"], r["chars"], f"{r['asl']}s", r["unique_sizes"],
                              "—" if is_non_opt else (f"{r['unique_focals']}（{'/'.join(r['focals'])}）" if r["focals"] else "0"),
                              f"{r['sfx_shots']}/{r['shots']} ({int(round(r['sfx_ratio'] * 100))}%)",
                              f"{r['dof_opener_shots']}/{r['shots']}",
                              "、".join(f"{t['term']}({t['count']})" for t in r["top_repeated_terms"]) or "—",
                              "；".join(r["observations"]) or "—"]
                             for r in cs["units"]
                         ])
    doc += _md_table("资产-镜头反向依赖表", ["资产简称", "类型", "绑定文件", "出现单元与镜号"], [
        [anm, aobj["kind"], aobj.get("file") or "纯文字未绑文件", "、".join(dict.fromkeys(asset_uses.get(anm, ()))) or "—"]
        for anm, aobj in plan["assets"].items()
    ])
    doc += _md_table("跨集末态交接单", ["场次 / 末单元", "末镜轴线与屏位", "终态交接"], [
        [f"{sc_id} / {uid}（{sid}）",
         f"{lshot['axis']}（{'、'.join(f'{k}:{v}' for k, v in lshot.get('screen', {}).items()) or '—'}）",
         state_text(lshot["out"]) or "—"]
        for sc_id, (uid, sid, lshot) in scene_last.items()
    ])
    if plan.get("post_nodes"):
        doc.append(f"\n> 后期合成待办（POST_NODES）：共 {len(plan['post_nodes'])} 项，见上方台账。")
    if report["revise"]:
        doc += ["", "## 复核", *report["revise"]]
    if report.get("advisories"):
        doc += ["", "## 导演复核提示（不扣分、不要求清零）", *report["advisories"]]
    if plan.get("frontmatter"):
        doc[:0] = ["---", *(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in plan["frontmatter"].items()), "---", ""]
    return "\n".join(doc) + "\n"


_HTML_TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "templates" / "HTML_TEMPLATE.md"
_PLAN_SIZE_CODE = {
    "大远景": "EWS", "远景": "WS", "全景": "WS", "中全景": "WS",
    "中景": "MS", "中近景": "MCU", "近景": "CU", "特写": "CU", "大特写": "ECU", "微距": "MACRO",
}
_HTML_MD_RE = (
    (re.compile(r"\*\*`([^`\n]+)`\*\*"), r'<strong class="mono">\1</strong>'),
    (re.compile(r"\*\*([^*\n]+)\*\*"), r"<strong>\1</strong>"),
    (re.compile(r"`([^`\n]+)`"), r'<span class="mono">\1</span>'),
)
_HTML_CODE_RE = re.compile(r"^([A-Z](?:-[A-Z0-9]+)+|[A-Z]\d{2,3}(?:-[A-Z0-9]+)?)\s+")
_HTML_PAREN_RE = re.compile(r"[（(]([^）)]+)[）)]")
_HTML_CAUTION_RE = re.compile(r"操作员|裁切|核实|勿传|成对|仅参考|方案|净面|素净|留白|左舵|单格|注意|必须|须")
_HTML_CHAR_RE = re.compile(r"^(?:G-)?C\d", re.I)
_HTML_IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def _html_ico(path: str, size: int = 14, cls: str = "") -> str:
    return (
        f'<svg class="{" ".join(filter(None, ("ico", cls)))}" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{path}</svg>'
    )


_ICO_SEARCH = _html_ico('<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>')
_ICO_COPY = _html_ico('<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>', 13)
_ICO_SUN = _html_ico('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>', 14, "ico-sun")
_ICO_MOON = _html_ico('<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>', 14, "ico-moon")
_ICO_AUDIO = _html_ico('<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>', 13)
_ICO_DOCK = _html_ico('<path d="M12 4v11"/><path d="m7.5 11 4.5 4.5L16.5 11"/><path d="M5 20h14"/>', 13)
_ICO_FOCUS = _html_ico('<path d="M4 9V5a1 1 0 0 1 1-1h4M15 4h4a1 1 0 0 1 1 1v4M20 15v4a1 1 0 0 1-1 1h-4M9 20H5a1 1 0 0 1-1-1v-4"/><circle cx="12" cy="12" r="2"/>', 13)


def _load_html_assets():
    tpl = read(_HTML_TEMPLATE_PATH)
    m_css = re.search(r"```css\r?\n(.*?)\r?\n```", tpl, re.S)
    m_js = re.search(r"```javascript\r?\n(.*?)\r?\n```", tpl, re.S)
    if not m_css or not m_js:
        raise ValueError("templates/HTML_TEMPLATE.md 缺少离线 CSS 或 JS 区块")
    return m_css.group(1).strip().replace("\r\n", "\n"), m_js.group(1).strip().replace("\r\n", "\n")


def _shot_plan_code(shot):
    angle = str(shot.get("angle", ""))
    if "过肩" in angle or "OTS" in angle.upper():
        return "OTS"
    if "主观" in angle or "POV" in angle.upper():
        return "POV"
    if shot.get("size") == "单镜":
        return "ONE"
    return _PLAN_SIZE_CODE.get(shot.get("size", ""), "MS")


def _html_esc(val):
    return html_lib.escape("" if val is None else str(val), quote=True)


def _html_md_inline(text):
    s = _html_esc(text)
    for pat, rep in _HTML_MD_RE:
        s = pat.sub(rep, s)
    return s


def _html_aspect_px(ratio):
    try:
        a, b = (float(x) for x in str(ratio).split(":", 1))
        if a > 0 and b > 0:
            if a < b:
                return (max(7, min(13, round(13 * a / b))), 13)
            if a > b:
                return (15, max(7, min(13, round(15 * b / a))))
            return (11, 11)
    except Exception:
        pass
    return (8, 13)


def _html_caution(role):
    return "；".join(s.strip() for s in _HTML_PAREN_RE.findall(str(role or "")) if s.strip() and _HTML_CAUTION_RE.search(s))


def _derive_state_chain(results):
    seq = {}
    for res in results:
        uid = res["unit"]["id"]
        for row in res["shots"]:
            sid, st_in, st_out = row["id"], row["shot"].get("in") or {}, row["shot"].get("out") or {}
            for k in list(st_in) + [x for x in st_out if x not in st_in]:
                e = seq.setdefault(k, {"key": k, "steps": [], "units": set()})
                e["units"].add(uid)
                if not e["steps"] and st_in.get(k):
                    e["steps"].append((sid, st_in[k]))
                if st_out.get(k) and (not e["steps"] or e["steps"][-1][1] != st_out[k]):
                    e["steps"].append((sid, st_out[k]))
    rows = [e for e in seq.values() if e["steps"]]
    evo = [e for e in rows if len(e["steps"]) >= 2 or len(e["units"]) >= 2]
    return (evo, len(rows) - len(evo)) if evo else (rows, 0)


def _build_html_thumbs(plan, asset_dirs=(), thumb_size=360, quality=78):
    by_base, by_stem = {}, {}
    for d in asset_dirs or ():
        dp = Path(d)
        if dp.is_dir():
            for fp in dp.rglob("*"):
                if fp.is_file():
                    by_base.setdefault(fp.name, fp)
                    by_base.setdefault(fp.name.lower(), fp)
                    if fp.suffix.lower() in _HTML_IMG_EXTS:
                        by_stem.setdefault(fp.stem.lower(), fp)

    def miss(st, note):
        return {"uri": None, "status": st, "note": note, "w": 0, "h": 0}

    thumbs = {}
    for anm, aobj in plan["assets"].items():
        kind, fn = str(aobj.get("kind") or "image").lower(), str(aobj.get("file") or "").strip()
        if kind == "audio":
            ok = bool(fn and (Path(fn).name in by_base or Path(fn).name.lower() in by_base))
            thumbs[anm] = miss("audio", "本地音频已校验" if ok else ("纯文字音色" if not fn else "未匹配本地音频"))
            continue
        if not fn:
            thumbs[anm] = miss("text_only", "纯文字提案")
            continue
        base = Path(fn).name
        fp = by_base.get(base) or by_base.get(base.lower())
        if fp is None:
            alt = by_stem.get(Path(base).stem.lower())
            thumbs[anm] = miss("ext_mismatch" if alt else "missing", f"扩展名待核（磁盘为 {alt.suffix}）" if alt else "无本地缩略图")
            continue
        if kind != "image" or fp.suffix.lower() not in _HTML_IMG_EXTS:
            thumbs[anm] = miss("missing", "非静态图像")
            continue
        if Image is None:
            thumbs[anm] = miss("no_pillow", "未安装 Pillow，无法生成压缩缩略图")
            continue
        try:
            with Image.open(fp) as im:
                ow, oh = im.size
                rgb = im.convert("RGB")
                rgb.thumbnail((thumb_size, thumb_size), Image.Resampling.LANCZOS)
                buf, mime = io.BytesIO(), "image/webp"
                try:
                    rgb.save(buf, format="WEBP", quality=quality, method=4)
                except Exception:
                    buf, mime = io.BytesIO(), "image/jpeg"
                    rgb.save(buf, format="JPEG", quality=quality, optimize=True)
                thumbs[anm] = {"uri": f"data:{mime};base64,{base64.b64encode(buf.getvalue()).decode('ascii')}", "status": "ok", "note": f"{ow}×{oh}", "w": ow, "h": oh}
        except Exception:
            thumbs[anm] = miss("missing", "缩略图解码失败")
    return thumbs


def _build_html_blocking_svgs(plan, results, svg_dirs=()):
    base_dirs = [Path(d) for d in (svg_dirs or ()) if d and Path(d).is_dir()]
    _, by_base = collect_svg_files(svg_dirs=base_dirs)
    uri_cache, resolved = {}, {}
    for res in results:
        u = res["unit"]
        raw = u.get("blocking_svg")
        if not raw:
            continue
        fn, cap = (str(raw.get("file") or "").strip(), str(raw.get("caption") or "").strip()) if isinstance(raw, dict) else (str(raw).strip(), "")
        if not fn or (fp := resolve_svg_file(fn, base_dirs=base_dirs, by_base=by_base)) is None:
            continue
        key = str(fp.resolve())
        if key not in uri_cache:
            data = fp.read_bytes()
            if b"<svg" not in data[:4096].lower():
                continue
            uri_cache[key] = f"data:image/svg+xml;base64,{base64.b64encode(data).decode('ascii')}"
        sc = plan["scenes"][u["scene"]]
        default_cap = f"{u['id']} {sc['where']}（{sec(u['seconds'])}s · {len(res['shots'])} 镜）"
        resolved[u["id"]] = {"uri": uri_cache[key], "caption": cap or default_cap}
    return resolved


def _pick_html_covers(plan, results, thumbs):
    used, covers = set(), {}
    for res in results:
        u = res["unit"]
        sc_a = plan["scenes"][u["scene"]].get("asset")
        active = list(res["ref_meta"].get("active_names") or ())
        if sc_a and sc_a not in used and thumbs.get(sc_a, {}).get("uri"):
            chosen = sc_a
        else:
            cands = [nm for nm in active if nm != sc_a and nm not in used and thumbs.get(nm, {}).get("uri") and str(plan["assets"].get(nm, {}).get("kind") or "image").lower() == "image"]
            non_char = sorted((nm for nm in cands if not _HTML_CHAR_RE.match(str(plan["assets"].get(nm, {}).get("role") or ""))), key=lambda nm: thumbs[nm]["w"] / max(1, thumbs[nm]["h"]), reverse=True)
            chosen = non_char[0] if non_char else (sc_a if sc_a and thumbs.get(sc_a, {}).get("uri") else (cands[0] if cands else (sc_a or (active[0] if active else None))))
        covers[u["id"]] = chosen
        if chosen:
            used.add(chosen)
    return covers


def _html_drawer(pid, title, note, body, aria):
    return (
        f'<section class="ledger-panel" id="{_html_esc(pid)}" aria-label="{_html_esc(aria)}">'
        f'<div class="between wrap-row ledger-head"><div class="row" style="align-items:baseline;gap:12px;"><h2>{_html_esc(title)}</h2><span class="muted">{_html_esc(note)}</span></div>'
        f'<button type="button" class="plain muted" data-ledger-target="{_html_esc(pid)}" style="font-size:12.5px;">收起</button></div>{body}</section>'
    )


def _render_html_ledgers(plan, visual, audio, thumbs, asset_units, state_chain, omitted):
    cards, modal = [], {}
    for idx, (anm, aobj) in enumerate(visual, 1):
        role, fn = str(aobj.get("role") or ""), str(aobj.get("file") or "").strip()
        m = _HTML_CODE_RE.match(role)
        code = m.group(1) if m else f"A{idx:02d}"
        th = thumbs.get(anm, {"uri": None, "status": "missing", "note": "无本地缩略图"})
        lock = str(aobj.get("lock") or "")
        vc = _clean_voice_desc(aobj, plan.get("voices") or {}, anm)
        if vc and vc not in lock:
            lock = f"{lock.rstrip('。')}；声线：{vc}。"
        uids = asset_units.get(anm, [])
        modal[anm] = {"code": code, "file": fn, "role": role, "caution": _html_caution(role), "lock": lock, "units": uids, "prompt": str(aobj.get("prompt") or ""), "thumbNote": th.get("note", "")}
        if th.get("uri"):
            cls = ' class="is-portrait"' if th.get("h", 0) > th.get("w", 0) else ""
            thumb_h = f'<img{cls} data-thumb-ref="{_html_esc(anm)}" alt="{_html_esc(anm)}">'
        else:
            warn_cls = " is-warn" if th.get("status") == "ext_mismatch" else ""
            thumb_h = f'<div class="stack asset-ph"><span class="asset-ph-code">{_html_esc(code)}</span><span class="asset-ph-note{warn_cls}">{_html_esc(th.get("note") or "无缩略图")}</span></div>'
        u_links = "".join(f'<a href="#unit-{_html_esc(u)}">{_html_esc(u)}</a>' for u in uids) or "<span>未启用</span>"
        cards.append(
            f'<div class="stack asset-card"><button type="button" class="asset-thumb-btn" data-open-asset="{_html_esc(anm)}" title="查看「{_html_esc(anm)}」详情">{thumb_h}</button>'
            f'<div class="stack asset-card-body"><div class="between" style="align-items:baseline;gap:6px;"><button type="button" class="plain asset-name-btn" data-open-asset="{_html_esc(anm)}">{_html_esc(anm)}</button><span class="asset-code">{_html_esc(code)}</span></div>'
            f'<div class="between" style="gap:6px;"><span class="row wrap-row asset-units">{u_links}</span><button type="button" class="plain asset-filter-link" data-filter-asset="{_html_esc(anm)}">筛镜</button></div></div></div>'
        )
    aud_h = ""
    if audio:
        a_items = []
        for a, o in audio:
            fn = str(o.get("file") or "").strip()
            chip = f'<button type="button" class="file-chip mono" data-copy-text="{_html_esc(fn)}">{_html_esc(fn)}</button>' if fn else f'<span class="muted">{_html_esc(a)}</span>'
            a_items.append(f'<span class="row" style="gap:7px;">{chip}<button type="button" class="plain asset-filter-link" data-filter-asset="{_html_esc(a)}">筛镜</button></span>')
        aud_h = f'<div class="row wrap-row audio-strip"><span class="row audio-strip-label">{_ICO_AUDIO} 音色参考（{len(audio)}）</span>{"".join(a_items)}</div>'

    matched = sum(1 for a, _ in visual if thumbs.get(a, {}).get("uri"))
    a_note = f"已内嵌 {matched}/{len(visual)} 张压缩缩略图 · 点击卡片查看详情与精确文件名" if matched else "未传入本地图目录，已降级为编号占位卡"
    panels = [_html_drawer("panel-assets", "资产库", a_note, f'<div class="asset-grid">{"".join(cards)}</div>{aud_h}', "视觉与声音资产库")]
    if state_chain:
        s_rows = "".join(
            f'<tr><td style="width:16%;white-space:nowrap;"><strong>{_html_esc(r["key"])}</strong></td><td>'
            + "".join(f'<div class="state-step"><a class="step-sid mono" href="#shot-{_html_esc(sid)}">{_html_esc(sid)}</a><span>{_html_esc(val)}</span></div>' for sid, val in r["steps"])
            + "</td></tr>"
            for r in state_chain
        )
        s_note = f"跨镜/跨单元状态演进（已省略 {omitted} 项单镜无变化项）" if omitted else "跨镜状态演进节点"
        panels.append(_html_drawer("panel-state", "状态演进链", s_note, f'<table><thead><tr><th>主体 / 道具</th><th>关键状态演进节点</th></tr></thead><tbody>{s_rows}</tbody></table>', "状态演进链"))
    qa_lis = "".join(
        f'<li><label><input type="checkbox"> <span>{it}</span></label></li>'
        for it in ("核实全部实图与音色文件存在，单格裁切与朝向无误", "核对上传顺序与视频提示词句柄 1:1 对应", "核对跨单元起止衔接与核心道具状态延续", "实片回看复核口型停顿、跨镜轴线与画质稳定")
    )
    panels.append(_html_drawer("panel-qa", "交付前人工签核", "逐项勾选，本地自动保存", f'<ul class="qa-list">{qa_lis}</ul>', "交付签核"))
    return "\n".join(panels), modal


def _render_html_shot(uid, idx_s, row, sc, beats, audio_by_spk):
    s, sid = row["shot"], row["id"]
    size = str(s.get("size") or "")
    pcode_attr = _shot_plan_code(s)
    pcode_disp = pcode_attr
    lens = " · ".join(p.strip() for p in re.split(r"[、，,/]+", str(s.get("lens") or "")) if p.strip())
    steps = s.get("steps") or []
    has_speech, has_sfx = any("speech" in st for st in steps), any(st.get("sfx") for st in steps)

    assets = list(dict.fromkeys(x for x in list(s.get("visible") or ()) + list(s.get("offscreen") or ()) + [sc.get("asset")] if x))
    off_set = set(s.get("offscreen") or ())
    spoken_lines, off_speakers, act_blocks = set(), [], []
    for st in steps:
        a_txt, sfx = str(st.get("action", "")), (f"（音效：{st['sfx']}）" if st.get("sfx") else "")
        if "speech" in st:
            bid, part = st["speech"]
            bobj = beats.get(bid, {})
            spoken, spk = (part or bobj.get("line") or "").strip(), bobj.get("speaker", "")
            if spoken:
                spoken_lines.add(spoken)
            if spk:
                if spk in off_set and spk not in off_speakers:
                    off_speakers.append(spk)
                for x in (spk, *audio_by_spk.get(spk, ())):
                    if x not in assets:
                        assets.append(x)
            pre, post = a_txt.split("{speech}", 1) if "{speech}" in a_txt else (a_txt, "")
            pre_c, post_c = pre.strip().rstrip("，,、；;：:"), (post.strip().lstrip("，,、；;：:") + sfx).strip()
            if pre_c:
                act_blocks.append(f'<div class="act-flow">{_html_esc(pre_c)}</div>')
            spk_h = f'<span class="speech-spk">{_html_esc(spk)}</span>' if spk else ""
            act_blocks.append(f'<div class="speech-line">{spk_h}<span class="speech-txt">“{_html_esc(spoken)}”</span></div>')
            if post_c:
                sfx_cls = " is-sfx-only" if post_c.startswith("（音效：") else ""
                act_blocks.append(f'<div class="act-flow{sfx_cls}">{_html_esc(post_c)}</div>')
        elif (comb := (a_txt + sfx).strip()):
            sfx_cls = " is-sfx-only" if comb.startswith("（音效：") else ""
            act_blocks.append(f'<div class="act-flow{sfx_cls}">{_html_esc(comb)}</div>')
    if s.get("acting"):
        act_str = "；".join(f"{k}：{v['cue']}→{v['response']}" for k, v in s["acting"].items())
        act_blocks.append(f'<div class="acting-note"><strong>微表演 · </strong>{_html_esc(act_str)}</div>')
    if s.get("cut"):
        act_blocks.append(f'<div class="cut-line"><span class="cut-k">切点</span><span>{_html_esc(s["cut"])}</span></div>')

    sigs = (['<span class="sig-axis">换轴</span>'] if s.get("bridge") else []) + (
        [f'<span class="sig-quiet" title="画外发声：{_html_esc("、".join(off_speakers))}">画外声</span>'] if off_speakers
        else (['<span class="sig-quiet">静默</span>'] if not has_speech and not has_sfx else [])
    )
    craft = "".join(
        f'<div class="craft-row{cls}"><span class="craft-k">{k}</span><span class="craft-v">{_html_esc(v)}</span></div>'
        for k, v, cls in (
            ("机位", "；".join(filter(None, (s.get("angle", ""), s.get("composition", "")))), ""),
            ("运镜", s.get("move", ""), ""),
            ("焦点", s.get("focus", ""), ""),
            ("换轴", s.get("bridge", ""), " is-bridge"),
            ("必读", s.get("read_point", ""), " is-read"),
            ("光影", s.get("light", ""), ""),
        ) if v
    )
    owns_s = s.get("owns") or []
    tags = owns_s + [f"续{k}" for k in (s.get("continues") or [])] + [f"前声{k}" for k in (s.get("j_cut") or [])] + (["视觉插镜"] if s.get("visual_insert") else [])
    b_html = " / ".join(
        f'<strong class="mono">{_html_esc(k)}</strong>（同上对白）' if str(beats[k]["quote"]).strip() in spoken_lines else f'<strong class="mono">{_html_esc(k)}</strong> {_html_md_inline(beats[k]["quote"])}'
        for k in (owns_s + (s.get("continues") or []) + (s.get("j_cut") or [])) if k in beats
    ) or ("视觉插镜（无对应原文节拍）" if s.get("visual_insert") else "—")
    intent = "".join(f'<div><strong>{lbl}：</strong>{_html_esc(s[k])}</div>' for k, lbl in (("reason", "运镜动机"), ("purpose", "叙事目的"), ("plan_b", "Plan B 预案")) if s.get(k)) or "—"
    audit_h = (
        f'<details class="shot-audit"><summary><span class="mono audit-tag">{_html_esc("、".join(tags) or ("视觉插镜" if s.get("visual_insert") else "节拍"))}</span>原文 · 导演意图</summary>'
        f'<div class="reveal-box shot-audit-body"><div><div class="audit-h">原文节拍</div><div>{b_html}</div></div><div><div class="audit-h">导演意图</div>{intent}</div></div></details>'
    ) if (b_html != "—" or intent != "—") else ""

    lens_h = f'<span class="sep" aria-hidden="true">·</span><span>{_html_esc(lens)}</span>' if lens else ""
    return (
        f'<article class="shot-entry" id="shot-{_html_esc(sid)}" data-unit="{_html_esc(uid)}" data-plan="{_html_esc(pcode_attr)}" data-assets="{_html_esc(" | ".join(assets))}">'
        f'<div class="between wrap-row shot-top"><div class="row shot-id-group"><span class="shot-num">{idx_s:02d}</span><span class="shot-code">{_html_esc(sid)}</span>'
        f'<span class="shot-tc">{sec(row["start"])}–{sec(row["stop"])}s</span><span class="shot-dur">{sec(s["seconds"])}s</span></div>'
        f'<div class="row wrap-row shot-optics"><span class="plan-label">{_html_esc(size)}<span class="mono plan-en">{_html_esc(pcode_disp)}</span></span>'
        f'{lens_h}{"".join(sigs)}</div></div>'
        f'<div class="shot-body"><div>{"".join(act_blocks)}</div><div class="stack shot-craft">{craft}</div></div>'
        f'{audit_h}</article>'
    )


def _render_html_unit(plan, res, multi, need_handle, beats, audio_by_spk, thumbs, cover, file_role, file_name, blocking=None):
    u, shots = res["unit"], res["shots"]
    uid, sc_id = u["id"], u["scene"]
    sc = plan["scenes"][sc_id]
    turn = u.get("plot_overview") or "。".join(str(sc[k]).strip().rstrip("。") for k in ("conflict", "turn", "mood", "sensory_contrast") if sc.get(k) and str(sc[k]).strip())
    open_d, exit_d = ((shots[0]["shot"].get("in") or {}) if shots else {}), ((shots[-1]["shot"].get("out") or {}) if shots else {})

    def fmt_st(d):
        return "".join(f'<div><strong>{_html_esc(k)}：</strong>{_html_esc(v)}</div>' for k, v in d.items()) or "<div>—</div>"

    axes = list(dict.fromkeys(r["shot"]["axis"] for r in shots if r["shot"].get("axis")))
    carry_note = f"（延续：{'、'.join(u['carry'])}）" if u.get("carry") else ""
    trans = f'<div class="unit-transition"><span class="turn-label">承接</span>{_html_esc(u["transition"])}{_html_esc(carry_note)}</div>' if u.get("transition") else ""

    has_still = bool(cover and thumbs.get(cover, {}).get("uri"))
    still_btn = f'<button type="button" class="chapter-still" data-open-asset="{_html_esc(cover)}" title="查看场景图「{_html_esc(cover)}」"><img data-thumb-ref="{_html_esc(cover)}" alt="{_html_esc(cover)}"></button>' if has_still else ""
    active = set(res["ref_meta"].get("active_names") or ())
    chars, props = [], []
    for nm, o in plan["assets"].items():
        if nm in active and nm != cover and str(o.get("kind") or "image").lower() == "image" and thumbs.get(nm, {}).get("uri"):
            (chars if _HTML_CHAR_RE.match(str(o.get("role") or "")) else props).append(nm)
    cast = (chars + props)[:5]
    cast_btns = "".join(f'<button type="button" class="cast-avatar" data-open-asset="{_html_esc(n)}" title="查看「{_html_esc(n)}」定妆参考"><img data-thumb-ref="{_html_esc(n)}" alt="{_html_esc(n)}"></button>' for n in cast)
    cast_h = f'<div class="row cast-strip">{cast_btns}</div>' if cast else ""

    u_rows = res["ref_meta"].get("upload_rows") or []
    if u_rows:
        trs = []
        for idx_r, (lbl, tag, fn, desc) in enumerate(u_rows):
            fn = str(fn or "").strip()
            anm = (file_name.get(fn) if fn else None) or str(desc).split("·")[0].strip()
            caut = _html_caution(file_role.get(fn, str(desc)) if fn else str(desc))
            is_aud = "音" in lbl or fn.lower().endswith((".mp3", ".wav", ".m4a"))
            is_vid = "视" in lbl or fn.lower().endswith((".mp4", ".mov"))
            th_el = (
                f'<span class="row up-thumb-ph" aria-hidden="true">{_ICO_AUDIO}</span>' if is_aud
                else (f'<img class="up-thumb" data-thumb-ref="{_html_esc(anm)}" alt="">' if thumbs.get(anm, {}).get("uri")
                      else ('<span class="row up-thumb-ph" aria-hidden="true">视</span>' if is_vid else '<span class="row up-thumb-ph" aria-hidden="true">图</span>'))
            )
            h_td = f'<td class="handle-code">{_html_esc(tag)}</td>' if need_handle else ""
            c_sp = f'<span class="up-caution">{_html_esc(caut if re.match(r"^(?:操作员)?注意[：:]", caut) else "注意：" + caut)}</span>' if caut else ""
            file_cell = (
                f'<button type="button" class="file-chip mono" data-copy-text="{_html_esc(fn)}" title="点击复制精确文件名">{_html_esc(fn)}</button>'
                if fn else '<span class="muted">待绑定本地素材</span>'
            )
            trs.append(
                f'<tr><td style="width:28px;"><input type="checkbox" class="upload-chk" data-upload-key="{_html_esc(uid)}:{idx_r}" aria-label="已上传 {_html_esc(fn or tag)}"></td>'
                f'<td style="width:128px;"><div class="row up-slot-cell">{th_el}<span>{_html_esc(lbl if need_handle else tag)}</span></div></td>'
                f'{h_td}<td style="width:238px;">{file_cell}</td>'
                f'<td><span>{_html_esc(anm)}</span>{c_sp}</td></tr>'
            )
        h_th = '<th style="width:118px">模型句柄</th>' if need_handle else ""
        up_in = f'<table class="upload-table"><thead><tr><th></th><th>槽位</th>{h_th}<th>精确文件名（点击复制）</th><th>主体与操作注意</th></tr></thead><tbody>{"".join(trs)}</tbody></table>'
        up_prog = f'<div class="row upload-progress"><span class="up-count num">已传 0/{len(u_rows)}</span><button type="button" class="plain up-clear-btn">清空</button></div>'
        peek = f'<button type="button" class="btn-ghost dir-upload-peek" data-peek-upload="1" data-upload-count="{len(u_rows)}">上传清单 ({len(u_rows)})</button>'
    else:
        up_in, up_prog, peek = '<div class="upload-empty">纯文字提案，未绑定参考文件</div>', "", ""

    focus_btn = f'<button type="button" class="chapter-btn chapter-btn-focus focus-trigger" data-focus-unit="{_html_esc(uid)}" aria-pressed="false" title="仅查看本单元分镜并自动展开上传清单">{_ICO_FOCUS}<span>聚焦单元</span></button>' if multi else ""
    shots_h = "\n".join(_render_html_shot(uid, i, r, sc, beats, audio_by_spk) for i, r in enumerate(shots, 1))
    handoff_h = f'<p class="handoff-note"><strong>[下单元继承末态]（框外制片交接，不复制进视频模型）：</strong>{_html_esc(u["handoff_note"])}</p>' if u.get("handoff_note") else ""
    plan_b_h = f'<p class="unit-turn"><span class="turn-label">Plan B</span>{_html_esc(u["plan_b"])}</p>' if u.get("plan_b") else ""
    no_still_cls = "" if has_still else " no-still"
    if blocking:
        b_title, b_cap = f"{uid} · 俯视空间与光影调度图", blocking["caption"]
        ctx_h = (
            f'<details class="unit-context unit-blocking" data-blocking-unit="{_html_esc(uid)}" open>'
            f'<summary><span class="blocking-sum-left"><span>俯视空间与光影调度图</span>'
            f'<span class="blocking-sum-meta">（{_html_esc(b_cap)}）</span></span>'
            f'<span class="blocking-sum-right"><span class="blocking-sum-hint">内部工作蓝图 · 严禁上传视频模型</span>'
            f'<button type="button" class="btn-ghost blocking-zoom-btn" data-open-blocking="{_html_esc(uid)}">⤢ 全屏放大</button></span></summary>'
            f'<div class="unit-blocking-body"><div class="blocking-stage" role="button" tabindex="0" data-open-blocking="{_html_esc(uid)}" '
            f'data-blocking-title="{_html_esc(b_title)}" data-blocking-caption="{_html_esc(b_cap)}" aria-label="放大查看 {_html_esc(b_title)}">'
            f'<img src="{blocking["uri"]}" alt="{_html_esc(b_title)}"></div></div></details>'
        )
    elif open_d or exit_d:
        ctx_h = (
            f'<details class="unit-context"><summary>首尾态与轴线（{len(open_d) or len(exit_d)} 项主体 · {len(axes)} 条轴线）</summary>'
            f'<div class="reveal-box unit-context-body"><div><span class="ctx-k">开场首态</span><div class="stack ctx-state-list">{fmt_st(open_d)}</div></div>'
            f'<div><span class="ctx-k">收尾终态</span><div class="stack ctx-state-list">{fmt_st(exit_d)}</div></div>'
            f'<div class="ctx-axis"><span class="ctx-k">空间轴线</span><div>{_html_esc(" / ".join(axes) or "—")}</div></div></div></details>'
        )
    elif sc.get("look") or u.get("audio_global"):
        spec_parts = []
        if sc.get("look"):
            spec_parts.append(f'<div><span class="ctx-k">视觉锁定</span><div class="stack ctx-state-list"><div>{_html_esc(sc["look"])}</div></div></div>')
        if u.get("audio_global"):
            spec_parts.append(f'<div><span class="ctx-k">全局声场</span><div class="stack ctx-state-list"><div>{_html_esc(u["audio_global"])}</div></div></div>')
        ctx_h = f'<details class="unit-context"><summary>视觉锁定与全局声场</summary><div class="reveal-box unit-context-body">{"".join(spec_parts)}</div></details>'
    else:
        ctx_h = ""
    return (
        f'<section class="unit-block" id="unit-{_html_esc(uid)}" data-unit-id="{_html_esc(uid)}" data-scene="{_html_esc(sc_id)}">'
        f'<header class="chapter-head{no_still_cls}">{still_btn}'
        f'<div><div class="row wrap-row chapter-meta-row"><span class="chapter-uid">{_html_esc(uid)}</span><h2>{_html_esc(sc["where"])}</h2>'
        f'<span class="chapter-specs">场 {_html_esc(sc_id)} · {sec(u["seconds"])}s · {len(shots)} 镜</span></div>'
        f'{trans}<p class="unit-turn"><span class="turn-label">剧情概述</span>{_html_esc(turn or "—")}</p>{plan_b_h}</div>'
        f'<div class="stack chapter-right">{cast_h}<div class="row chapter-actions">'
        f'<button type="button" class="chapter-btn chapter-btn-prompt" data-jump-dock="{_html_esc(uid)}" title="直达本单元视频提示词并展开上传清单">{_ICO_DOCK}<span>直达提示词</span></button>{focus_btn}</div></div></header>'
        f'{ctx_h}'
        f'<div class="stack shots-stack" aria-label="分镜条目">{shots_h}</div>'
        f'<div class="delivery-dock" id="dock-{_html_esc(uid)}"><div class="upload-manifest" data-upload-unit="{_html_esc(uid)}" aria-label="上传清单">'
        f'<div class="between upload-head"><h3>上传清单</h3>{up_prog}</div>{up_in}</div>'
        f'<div class="prompt-panel is-collapsed" id="prompt-panel-{_html_esc(uid)}" aria-label="视频提示词">'
        f'<div class="between wrap-row prompt-bar"><div class="row" style="align-items:baseline;gap:10px;"><h3>视频提示词</h3>'
        f'<span class="prompt-meta num" data-char-target="{_html_esc(uid)}"></span><span class="copy-ts" data-copy-ts="{_html_esc(uid)}"></span></div>'
        f'<div class="row">{peek}<button type="button" class="btn-ghost" data-toggle-prompt="prompt-{_html_esc(uid)}">展开正文</button>'
        f'<button type="button" class="btn-klein" data-copy-target="prompt-{_html_esc(uid)}">{_ICO_COPY}<span class="btn-lbl">复制提示词</span></button></div></div>'
        f'<pre class="prompt-block" id="prompt-{_html_esc(uid)}" data-unit-prompt="{_html_esc(uid)}">{html_lib.escape(res["video"], quote=False)}</pre>{handoff_h}</div></div></section>'
    )


def render_html(plan, results, report, *, asset_dirs=(), svg_dirs=(), thumb_size=360):
    """Render a self-contained dual-theme offline HTML work order sharing §6 CSS & §7 JS verbatim with templates/HTML_TEMPLATE.md."""
    css, js = _load_html_assets()
    mode_cls, plat_code, plat_short = {
        "Seedance 2.0": ("mode-sd20", "sd20", "Seedance 2.0"),
        "Seedance 2.6": ("mode-sd26", "sd26", "Seedance 2.6"),
    }.get(plan["model"], ("mode-neutral", "neutral", "Neutral · HappyWan"))

    raw_title = str(plan["title"] or "").strip()
    m = re.match(r"^([A-Za-z]{1,4}\s*\d+)\s*[《「【(（](.+)[》」】)）]$", raw_title) or re.match(r"^([A-Za-z]{1,4}\s*\d+)\s*[·:\-—\s]+(.+)$", raw_title)
    ep_badge, ep_head = (m.group(1).replace(" ", ""), m.group(2).strip()) if m else ("MISE", raw_title)

    beats = {b["id"]: b for b in plan["beats"]}
    sids = list(dict.fromkeys(r["unit"]["scene"] for r in results))
    scope_txt = f"1 场 {sids[0]}" if len(sids) == 1 else f"{len(sids)} 场 {sids[0]}–{sids[-1]}"
    eff = (results[0].get("effective") if results else None) or {}
    if eff.get("assets"):
        plan = {**plan, "assets": eff["assets"]}
    fps = str(eff.get("fps", plan.get("fps", 24)))
    no_music = eff.get("no_music", plan.get("no_music", True))
    audio_txt = f"{fps if fps.lower().endswith('fps') else fps + 'fps'} {'无配乐' if no_music else '含配乐'}"

    audio_by_spk, file_role, file_name = collections.defaultdict(list), {}, {}
    for anm, o in plan["assets"].items():
        if o.get("kind") == "audio" and o.get("for"):
            audio_by_spk[o["for"]].append(anm)
        if fn := str(o.get("file") or "").strip():
            file_role[fn], file_name[fn] = str(o.get("role") or ""), anm

    asset_units = collections.defaultdict(list)
    for res in results:
        for anm in res["ref_meta"].get("active_names", ()):
            if res["unit"]["id"] not in asset_units[anm]:
                asset_units[anm].append(res["unit"]["id"])

    scan_dirs = list(asset_dirs or ())
    thumbs = _build_html_thumbs(plan, asset_dirs=scan_dirs, thumb_size=thumb_size)
    blocking_svgs = _build_html_blocking_svgs(plan, results, svg_dirs=list(dict.fromkeys([*(svg_dirs or ()), *scan_dirs])))
    covers = _pick_html_covers(plan, results, thumbs)
    where_cnt = collections.Counter(plan["scenes"][r["unit"]["scene"]]["where"] for r in results)
    state_chain, omitted = _derive_state_chain(results)
    visual = [(a, o) for a, o in plan["assets"].items() if str(o.get("kind") or "image").lower() != "audio"]
    audio = [(a, o) for a, o in plan["assets"].items() if str(o.get("kind") or "").lower() == "audio"]
    n_vid = sum(1 for _, o in visual if str(o.get("kind") or "").lower() == "video")
    n_img = len(visual) - n_vid
    badge_parts = ([f"{n_img}图"] if (n_img or not (n_vid or audio)) else []) + ([f"{n_vid}视"] if n_vid else []) + ([f"{len(audio)}音"] if audio else [])
    asset_badge = "·".join(badge_parts)

    nav_btns, optgroups, frames, rail_segs, rail_nodes = [], ['<option value="">镜号直达…</option>'], [], [], []
    tot_sec = sum(max(1.0, float(r["unit"].get("seconds") or 0)) for r in results) or 1.0
    cum_sec = 0.0
    has_any_cov = any(covers.get(r["unit"]["id"]) and thumbs.get(covers[r["unit"]["id"]], {}).get("uri") for r in results)
    for i, res in enumerate(results):
        u, uid = res["unit"], res["unit"]["id"]
        u_sec = max(1.0, float(u.get("seconds") or 0))
        where, ov = plan["scenes"][u["scene"]]["where"], str(u.get("plot_overview") or "").strip()
        sub = (re.split(r"[，。；、]", ov)[0].strip() or where) if (where_cnt[where] > 1 and ov) else where
        act = " is-active" if i == 0 else ""
        nav_btns.append(f'<button type="button" class="plain row unit-nav-btn{act}" data-nav-unit="{_html_esc(uid)}"><span class="tally-dot" data-tally-unit="{_html_esc(uid)}" data-state="idle"></span>{_html_esc(uid)}</button>')
        rail_segs.append(f'<span class="rail-seg{act}" data-rail-unit="{_html_esc(uid)}" data-tally-unit="{_html_esc(uid)}" data-state="idle" style="flex:{u_sec:.2f};"></span>')
        if i > 0:
            pos = cum_sec / tot_sec * 100.0
            rail_nodes.append(f'<span class="rail-node" data-rail-pos="{pos:.2f}" style="left:{pos:.2f}%;"></span>')
        cum_sec += u_sec
        nav_lbl = (where if len(where) <= 6 else where[-4:]) if where else f"场 {u['scene']}"
        opts_h = "".join(f'<option value="{_html_esc(r["id"])}">{_html_esc(r["id"].split("-")[-1])} · {sec(r["start"])}–{sec(r["stop"])}s {_html_esc(r["shot"]["size"])}</option>' for r in res["shots"])
        optgroups.append(f'<optgroup label="{_html_esc(uid)} · {_html_esc(nav_lbl)}">{opts_h}</optgroup>')
        cov = covers.get(uid)
        media = (f'<img data-thumb-ref="{_html_esc(cov)}" alt="{_html_esc(cov)}">' if cov and thumbs.get(cov, {}).get("uri")
                 else (f'<div class="row contact-media-ph">{_html_esc(uid)}</div>' if has_any_cov else ""))
        frames.append(
            f'<a class="stack contact-frame{act}" href="#unit-{_html_esc(uid)}" data-cover-unit="{_html_esc(uid)}"><div class="contact-media">{media}<div class="contact-scrim" aria-hidden="true"></div>'
            f'<button type="button" class="row contact-tally-btn" data-tally-unit="{_html_esc(uid)}" data-state="idle" title="{_html_esc(uid)}：未生成（点击切换状态）" aria-label="切换 {_html_esc(uid)} 制作状态"><span class="tally-dot"></span></button>'
            f'<span class="contact-uid">{_html_esc(uid)}</span><span class="contact-dur">{sec(u["seconds"])}s · {len(res["shots"])}镜</span></div>'
            f'<div class="contact-sub" title="{_html_esc(where)}">{_html_esc(sub)}</div></a>'
        )
    if len(results) == 1:
        rail_nodes = [f'<span class="rail-node" data-rail-pos="{p}" style="left:{p}%;"></span>' for p in (25, 50, 75)]
    rail_h = (
        '<div class="scroll-rail" id="scrollRail" data-scrolled="0" data-complete="0" aria-hidden="true">'
        f'<div class="rail-segs">{"".join(rail_segs)}</div>'
        '<div class="scroll-gauge" id="scrollGauge"></div>'
        f'<div class="rail-nodes">{"".join(rail_nodes)}</div></div>'
    )

    ledgers_h, modal_map = _render_html_ledgers(plan, visual, audio, thumbs, asset_units, state_chain, omitted)
    multi = len(results) > 1
    need_handle = plan["model"] == "Seedance 2.0" or eff.get("ref_syntax", plan.get("ref_syntax")) == "at"
    units_h = "\n".join(_render_html_unit(plan, r, multi, need_handle, beats, audio_by_spk, thumbs, covers.get(r["unit"]["id"]), file_role, file_name, blocking_svgs.get(r["unit"]["id"])) for r in results)
    af_w, af_h = _html_aspect_px(plan.get("ratio", "9:16"))
    ratio_disp = f"{plan['ratio']}（API 投放映 21:9）" if (plan["model"] == "neutral" and plan["ratio"] == "2.39:1") else plan["ratio"]
    state_btn = f'<button type="button" class="plain row util-btn" data-ledger-target="panel-state">状态链 <span class="u-cnt">{len(state_chain)}</span></button>' if state_chain else ""
    scope_sw = '<div class="seg-switch" role="group" aria-label="视图范围"><button type="button" data-scope-mode="all" class="is-active" aria-pressed="true">全集通览</button><button type="button" data-scope-mode="focus" aria-pressed="false">单元聚焦</button></div>' if multi else ""
    cols_css = f"repeat({min(5, len(results))}, minmax(0, 1fr))" if len(results) >= 5 else f"repeat({len(results)}, minmax(0, 260px))"
    strip_cls = "contact-strip" if has_any_cov else "contact-strip is-compact"
    strip_h = f'<div class="{strip_cls}" style="grid-template-columns:{cols_css};" aria-label="全集单元剧照总览">{"".join(frames)}</div>' if multi else ""
    thumb_json = json.dumps({k: v["uri"] for k, v in thumbs.items() if v.get("uri")}, ensure_ascii=False).replace("</", "<\\/")
    modal_json = json.dumps(modal_map, ensure_ascii=False).replace("</", "<\\/")

    return (
        '<!DOCTYPE html>\n<html lang="zh-Hans">\n<head>\n  <meta charset="UTF-8">\n  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f'  <meta name="author" content="{_html_esc(__author__)}">\n'
        f'  <meta name="generator" content="mise-director v{_html_esc(__version__)} ({_html_esc(__author__)})">\n'
        f'  <meta name="source" content="{_html_esc(__source__)}">\n'
        f'  <title>{_html_esc(plan["title"])} — 场度 · Mise 曜石克莱因制片台</title>\n  <style>\n{css}\n  </style>\n</head>\n'
        f'<body class="{mode_cls}" data-platform="{plat_code}">\n'
        '  <header class="topbar"><div class="between wrap-row topbar-in"><div class="row brand">'
        f'<span class="row ep-pill mono"><span class="ep-dot" aria-hidden="true"></span>{_html_esc(ep_badge)}</span>'
        f'<div class="brand-t"><h1>{_html_esc(ep_head)}</h1><div class="row wrap-row brand-sub mono">'
        f'<span class="row plat-spec"><span class="aspect-box" style="width:{af_w}px;height:{af_h}px;" aria-hidden="true"></span>{_html_esc(ratio_disp)} · {_html_esc(plat_short)}</span>'
        f'<span class="sep" aria-hidden="true">/</span><span>{_html_esc(scope_txt)}</span>'
        f'<span class="sep" aria-hidden="true">/</span><span>{len(results)} 单元 · {report["shots"]} 镜 · {sec(report["seconds"])}s</span>'
        f'<span class="sep" aria-hidden="true">/</span><span>{_html_esc(audio_txt)}</span></div></div></div>'
        '<div class="row wrap-row top-utils">'
        f'<button type="button" class="plain row util-btn" data-ledger-target="panel-assets">资产库 <span class="u-cnt">{_html_esc(asset_badge)}</span></button>'
        f'{state_btn}<button type="button" class="plain row util-btn" data-ledger-target="panel-qa">签核 <span class="u-cnt">4</span></button>'
        '<span class="u-div" aria-hidden="true"></span>'
        '<button type="button" class="plain row util-btn" onclick="window.print()">打印</button>'
        f'<button type="button" class="plain row util-btn" data-theme-toggle="1">{_ICO_SUN}{_ICO_MOON}<span class="theme-lbl">日间</span></button>'
        '</div></div></header>\n'
        f'  <nav class="cmdbar" aria-label="单元分镜导航与视图控制">{rail_h}<div class="row wrap-row cmd-in">'
        f'<div class="row unit-nav" role="navigation" aria-label="单元编号导航">{"".join(nav_btns)}</div>'
        f'<select class="shot-jump-select" id="shotJumpSelect" aria-label="镜号直达">{"".join(optgroups)}</select>'
        f'<label class="row search-wrap" aria-label="检索分镜">{_ICO_SEARCH}<input type="text" class="search-input" id="searchInput" placeholder="检索镜号、台词…"></label>'
        '<span class="row filter-status" id="filterStatus" hidden><span id="filterCount" class="num"></span><button type="button" class="btn-ghost" onclick="resetSearch()" style="height:26px;padding:0 8px;">重置</button></span>'
        f'<div class="row cmd-right"><span class="copy-progress" id="copyProgress" hidden>已复制 0/{len(results)}</span>{scope_sw}</div></div></nav>\n'
        f'  <div class="wrap">{strip_h}<div class="ledger-stage">{ledgers_h}</div>'
        '<div class="between focus-nav-bar" aria-label="单元聚焦切换栏"><button type="button" class="btn-ghost" id="focusBackAllBtn">← 返回全集通览</button>'
        '<span id="focusLabel" class="mono" style="font-size:13px;font-weight:600;color:var(--ink);"></span>'
        '<div class="row" style="gap:6px;"><button type="button" class="btn-ghost" id="focusPrevBtn">‹ 上一单元</button><button type="button" class="btn-ghost" id="focusNextBtn">下一单元 ›</button></div></div>'
        f'<main id="unitsContainer">{units_h}</main>'
        '<div class="empty-state" id="emptyState" hidden>未找到匹配镜头，请清空搜索关键词。</div>'
        f'<footer class="between wrap-row atelier-footer"><span>场度 · Mise · {_html_esc(ep_badge)} 离线电影制片工作台</span><span>视频提示词与源稿 100% 字节同源 · 纯离线零外链</span></footer></div>\n'
        '  <dialog class="asset-modal" id="assetModal" aria-labelledby="modalTitle">'
        '<div class="between modal-head"><h3 id="modalTitle"></h3><button type="button" class="btn-ghost" id="modalCloseBtn">关闭</button></div>'
        '<div class="modal-body"><div class="modal-img-wrap" id="modalImgWrap" hidden></div><div class="stack modal-kv" id="modalKv"></div></div></dialog>\n'
        f'  <script type="application/json" id="assetThumbData">{thumb_json}</script>\n'
        f'  <script type="application/json" id="assetDetailData">{modal_json}</script>\n'
        f'  <script>\n{js}\n  </script>\n</body>\n</html>\n'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--source", type=Path, required=True)
    for opt in ("profile", "style", "ledger", "out"):
        parser.add_argument("--" + opt, type=Path)
    for flag in ("force", "sapi"):
        parser.add_argument("--" + flag, action="store_true")
    parser.add_argument("--speech-norm", action="append", default=[], metavar="SRC=DST",
                        help="normalize spoken-digit pair when matching --source (e.g. 第90天=第九十天)")
    parser.add_argument("--check-files", action="store_true", help="verify every active reference file exists on disk")
    parser.add_argument("--assets-dir", type=Path, action="append", default=[],
                        help="directory to resolve relative reference files and embed HTML thumbnails (repeatable; implies --check-files)")
    parser.add_argument("--thumb-dir", type=Path, action="append", default=[],
                        help="directory to recursively scan for HTML thumbnails without failing on missing/unmatched files (repeatable)")
    parser.add_argument("--svg-dir", type=Path, action="append", default=[],
                        help="directory to resolve unit blocking_svg files for offline HTML embedding (repeatable)")
    parser.add_argument("--html-out", type=Path, help="write single-source offline HTML work order (neutral / Seedance 2.0)")
    parser.add_argument("--verify-html", type=Path, help="verify offline HTML workorder .prompt-block byte parity and zero external URLs")
    args = parser.parse_args()
    try:
        speech_norm = parse_speech_norm(args.speech_norm, strict=True)
        plan = json.loads(read(args.plan))
        asset_dirs = args.assets_dir or ([args.plan.parent] if args.check_files else [])
        thumb_dirs = list(dict.fromkeys([*asset_dirs, *args.thumb_dir]))
        svg_dirs = list(dict.fromkeys([args.plan.parent, *args.svg_dir, *thumb_dirs]))
        results, report = compile_board(
            plan, read(args.source),
            json.loads(read(args.profile)) if args.profile else None,
            read(args.style) if args.style else None, args.sapi,
            read(args.ledger) if args.ledger else None,
            assets_dir=asset_dirs or None,
            speech_norm=speech_norm,
            svg_dirs=svg_dirs,
        )
        same_html_target = bool(args.verify_html and args.html_out and args.verify_html.resolve() == args.html_out.resolve())
        if args.verify_html and not same_html_target and (h_errs := html_parity_check([r["video"] for r in results], read(args.verify_html))[0]):
            report["veto"].extend(f"HTML · 视频 · {e}" for e in h_errs)
            report["pass_text"] = False
        html_page = None
        if report["pass_text"] and args.html_out:
            html_page = render_html(plan, results, report, asset_dirs=thumb_dirs, svg_dirs=svg_dirs)
            if same_html_target and (h_errs := html_parity_check([r["video"] for r in results], html_page)[0]):
                report["veto"].extend(f"HTML · 视频 · {e}" for e in h_errs)
                report["pass_text"] = False
        if report["pass_text"] and args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("w" if args.force else "x", encoding="utf-8", newline="\n") as out:
                out.write(markdown(plan, results, report))
        if report["pass_text"] and args.html_out and html_page is not None:
            args.html_out.parent.mkdir(parents=True, exist_ok=True)
            with args.html_out.open("w" if args.force else "x", encoding="utf-8", newline="\n") as hout:
                hout.write(html_page)
            if same_html_target and (h_errs := html_parity_check([r["video"] for r in results], read(args.verify_html))[0]):
                report["veto"].extend(f"HTML · 视频 · {e}" for e in h_errs)
                report["pass_text"] = False
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return int(not report["pass_text"])
    except (ValueError, OSError, KeyError, TypeError, IndexError, ArithmeticError, AttributeError,
            StopIteration, subprocess.SubprocessError) as exc:
        print(f"BLOCKED · 检查输入、配置或测量条件 · {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
