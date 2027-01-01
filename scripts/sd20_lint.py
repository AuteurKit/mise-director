"""Audit the timed Seedance 2.0 / 2.6 Markdown dialect, offline HTML workorders, SVG blocking, and SAPI timing."""
# SPDX-License-Identifier: MIT
# Provenance: mise-director v1.3.0 | Author: AuteurKit | Source: https://github.com/AuteurKit/mise-director
__author__ = "AuteurKit"
__version__ = "1.3.0"
__license__ = "MIT"
__source__ = "https://github.com/AuteurKit/mise-director"

import argparse
import collections
import functools
import html
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from decimal import Decimal
from pathlib import Path

NUMBER = r"\d+(?:\.\d+)?"
SHOT = re.compile(rf"^\[({NUMBER})-({NUMBER})s\] 镜头(\d+)[ \t]*$", re.M)
FOOTER = re.compile(rf"^({NUMBER})秒。(\d+(?:\.\d+)?:\d+(?:\.\d+)?|adaptive)。$", re.I)
FENCE = re.compile(r"^" + chr(96) * 3 + r"text[ \t]*\n(.*?)\n" + chr(96) * 3 + r"[ \t]*$", re.M | re.S)
SPOKEN = re.compile(r"^>[ \t]*" + chr(96) + "([^" + chr(96) + r"\n]+)" + chr(96) + r"[ \t]*$", re.M)
SLOTS = re.compile(r"^[ \t]*(\d+)[.)、]\s*@([^\s]+)\s*←\s*(.+)$", re.M)
MEDIA = re.compile(r"([^\\/]+?)\.(png|jpe?g|webp|mp3|wav|m4a|mp4|mov)(?=\s|$|[（(])", re.I)
BRACED_RE = re.compile(r"\{[^{}\n]*\}")

STYLE_KEYS = "风格 灯光 色彩 镜头 皮肤 表演 技术与物理 环境活动 音频 音乐".split()
STYLE_KEYS_MATERIAL = [k if k != "皮肤" else "材质" for k in STYLE_KEYS]
STYLE_KEYS_NO_SKIN = [k for k in STYLE_KEYS if k != "皮肤"]
STYLE_KEYS_OBJECT_ONLY = [k for k in STYLE_KEYS if k not in ("皮肤", "表演")]
STYLE_KEYS_OBJECT_MATERIAL = [k for k in STYLE_KEYS_MATERIAL if k != "表演"]
LEGACY_STYLE_KEYS = "摄影 物理 构图 连续性 技术".split()
STYLE_FIELD_RE = re.compile(
    r"(?:^|[。\n])\s*(" + "|".join(sorted(set(STYLE_KEYS + ["材质"] + LEGACY_STYLE_KEYS), key=len, reverse=True)) + r")："
)
VALID_MEDIUMS = ("photoreal", "stylized3d", "2d", "stylized", "painterly")
VALID_RATIOS = ("9:16", "16:9", "21:9", "3:4", "4:3", "1:1")
FIELDS = ("机位", "摄影机运动", "背景与光影", "动作")

LEAK = re.compile(
    r"\[Shot \d|Ref2VA|H3_UNIT|【镜头|<Subject \d|<Audio \d|</?d>|\*\*|^#|^[>]|[A-Za-z]:[\\/]|"
    r"\.(?:png|jpe?g|mp3|mp4|wav|webp|m4a|mov)(?![A-Za-z0-9_])|LOC\d+|Cam\d+|四宫格|2×2(?:四视图|网格|多视图|拼格|设定卡)|白十字网格|"
    r"\[(?:参考主权声明|参考资产声明|防粘连守卫|多镜硬切声明|视觉锁定|下单元继承末态|全局声场与防脏字|多镜头时间轴(?:流水线)?)\]|"
    r"@(?:img|audio|image|video)\d+(?![A-Za-z0-9_])",
    re.M | re.I,
)
BRANCH_LEAK_RE = re.compile(
    r"（\s*(?:或按项目|若项目|默认[^）]{0,30}(?:改用|改为|替换)|若(?:需|需要|必须)[^）]{0,30}(?:改为|改用|替换)|按剧情视角需要可调整|纯外语剧按需)[^）]*）"
    r"|【\s*若(?:必须|需要|选|改)[^】]{0,60}(?:替换为|改为|改用)",
    re.I,
)
PHOTOREAL_CG_RE = re.compile(r"(?:3D\s*渲染|渲染|Unreal\s*Engine|Octane|V-Ray|游戏引擎|超写实|hyperrealistic)", re.I)
STYLIZED3D_SELF_BAN_RE = re.compile(r"3D\s*(?:立体建模)?渲染|游戏引擎|(?:游戏)?CG", re.I)
PINK_ELEPHANT_LIGHT_RE = re.compile(
    r"(?:无明显|无|绝不[用加]?|不[用加]?)白?雾感?"
    r"|(?:严?禁|无)(?:一切)?(?:虚假|人为|画面外)(?:(?:可见)?光束|人工补光|电影补光|补光|(?:人工)?光柱)"
    r"|无人工补光",
    re.I,
)
REDUNDANT_STYLE_NEG_RE = re.compile(r"无油光[、，,\s]*不泛油|拒绝网红磨皮感?|不强加伪景深", re.I)
COMPASS = re.compile(
    r"(?:(?:东南|西南|东北|西北)(?!话|口音|方言|腔|人|菜|亚|风|虎|雪|军|高原|沿海|季风|雨)"
    r"(?:侧(?!身|脸|头|过|目|倾|拍|光|立|影|眸)|角|端|墙|门|窗|方(?!言|向|面|法|式|案|文化|建筑|油画|古典|美学|风格|口音)|边|向|外|内|面(?!向|对|临|前|容|颊|孔|部)|偏)?|"
    r"(?:朝|向|往|靠|面朝|面向|偏|正)[东西南北](?![东西南北装服式餐瓜京欧美法陆亚风话腔人菜岸宋]|方(?:向|面|法|式|案|文化|建筑|油画|古典|美学|风格|口音|言)|面(?:向|对|临|前|容|颊|孔|部))|"
    r"(?:^|[\s，。、；：（(在位于靠朝向架于自往沿对距从至到近贴着了过开的这那进出入跨穿推拉开关望看拍斜照映扫旧新大高矮长宽窄厚薄暗冷红青白灰砖石木铁桌房厅室院廊楼街巷路床椅窗门])[东西南北]"
    r"(?:侧(?!身|脸|头|过|目|倾|拍|光|立|影|眸)|角|端|墙|门(?!吹雪|庆|氏|子)|窗(?!事发)|边|偏[东西南北]|"
    r"面(?!向|对|临|前|容|颊|孔|部)|向(?!前|后|左|右|中|内|外|着))|"
    r"(?<!东)[东西南北](?:侧(?!身|脸|头|过|目|倾|拍|光|立|影|眸)|偏[东西南北]))"
    r"|\b(?:north|south|east|west)(?:ern|ward|west|east)?\s+(?:side|wall|corner|door|window|end|of)\b"
    r"|\b(?:facing|looking|heading|moving|walking|running|turning|toward(?:s)?(?:\s+the)?|to\s+the|from\s+the)\s+(?:north|south|east|west)(?:ern|east|west)?\b",
    re.I,
)
ABSTRACT_POS = re.compile(r"(?:位置|站位|点位|区域)[A-G]\d?(?![A-Za-z0-9])")
RIGID_DIALOGUE_RULE = re.compile(r"听者(?:保持|须|全程)闭口|一句台词=一个镜头")
INTERRUPTION_OR_OVERLAP = re.compile(r"打断|抢话|插话|语音重叠|叠声|[—–]\}")
BAD_LIPSYNC_MIME = re.compile(r"听者跟读|无故跟读|默念跟读|跟着对口型")
KELVIN = re.compile(r"(?<!\d)(?:[1-9]\d{3}|1\d{4})K(?![A-Za-z])", re.I)
SCREEN_SIDE = re.compile(r"画[左右]")
DYNAMIC_SCREEN_VECTOR = re.compile(
    r"(?:自|从|由)画[左右]"
    r"|(?:冲|劈|掠|退|飞|滚|奔|跨|滑|甩|移|走|跑|驶|穿|扑|跃|砸|撞|摔|扫|瞥|瞟|睨|挥|步|迈|伸|探|推|拉"
    r"|倒|跌|坠|翻|转|进|出|入|撤|闪|指|摇|击|踢|刺|射|掷|躲|挡|格|举|抬|扬|打|切|投|落|够|抓|拿|递|抛|扔|扣|按|触|抽)"
    r"(?:起|出|落|上|下|入|过|向|至|到|往|进|回){0,2}画[左右]"
    r"|(?:(?:转|回|侧|甩|扭|偏|低|抬|仰|俯|垂)(?:过|起|下)?(?:头|身|脸|眼|眸)|急刹|骤停|突然|急|猛|骤|倏)"
    r"[^，。；\n]{0,6}(?:(?:望|盯|瞪|瞄|瞥|瞟|看|扫|凝视|注视|直视)(?:住|向|至|到|往|过){0,2}画[左右]"
    r"|(?:朝|向|往)画[左右][^，。；\n又再并]{0,4}(?:望|盯|瞪|瞄|瞥|瞟|看|扫|凝视|注视|直视))"
    r"|(?:朝|向|往)画[左右][^，。；\n又再并]{0,6}(?:冲|劈|掠|退|飞|滚|奔|跨|滑|甩|移|走|跑|驶|穿|扑|跃|砸|撞|摔"
    r"|扫|挥|步|迈|伸|探|推|拉|倒|跌|坠|翻|转|进|出|入|撤|闪|指|倾|靠|偏|侧|挪|击|踢|刺|射|掷|躲|挡|格|够|抓|递|抛|扔)"
    r"|画[左右][^，。；\n]{0,4}(?:传来|响起|涌入|涌出|射来|掠过|闪过|照来|透入|探出|伸出|冲出|闯入)"
)
VERTICAL_TILT_RE = re.compile(
    r"上摇|下摇|仰摇|俯摇|垂摇|竖摇|纵摇|跟摇|垂直上|垂直下|向上摇|向下摇|向上扫摇|向下扫摇"
    r"|升镜|降镜|抬镜|拉升|垂降|急降|下坠跟|坠落跟|垂直跟|俯冲|纵降|上攀|下攀"
    r"|摇臂升|摇臂降|由下向上|由上向下|自下而上|自上而下|由低到高|从低到高|由高到低|从高到低"
    r"|随[^，。；\n]{0,8}(?:起身|站起|蹲下|俯身|下坠|坠落)"
    r"|向上推摇|向下推摇|仰拍上跟|俯拍下跟|拉远|后拉|后撤至(?:中|全|远)景|急拉"
    r"|(?:从|自|由)[^，。；\n]{0,8}(?:鞋|脚|地|裙摆|膝|腰)[^，。；\n]{0,8}(?:摇|扫|升|抬|移|推|拉)(?:至|到|向|上)"
)
STIFF_WORDING_RE = re.compile(
    r"纹丝不动|死死(?:盯|瞪|看|望|注视|锁|钉)"
    r"|(?<!轮胎)(?<!刹车)(?<!车轮)(?<!制动)(?<!车门)(?<!门锁)(?<!锁扣)锁死(?:目光|眼神|视线|镜头|机位|焦[点面]|眉心|双眼|双眸)"
    r"|(?:目光|眼神|视线|镜头|机位|焦[点面]|表情|神色|红点|红光)[^，。；\n]{0,6}(?:锁死|死锁)"
)
CROSS_UNIT_REF = re.compile(
    r"承接上(?:一)?单元|承接前(?:一)?段|承接上(?:一)?段|沿用上(?:一)?单元|沿用前段|沿用上一条|同上单元|如前段|如上单元|与U-\d+一致"
)
SHOT1_PREV_REF = re.compile(r"(?:承接|延续|接|顺)上(?:一)?镜|(?:承接|延续|接|顺)前(?:一)?镜")
SVG_LEAK = re.compile(
    r"(?<![A-Za-z0-9._%+-])@[A-Za-z0-9_\u4e00-\u9fff]+|\.(?:png|jpe?g|webp|mp3|wav|m4a|mp4|mov)(?![A-Za-z0-9_])",
    re.I,
)
STEP_RE = re.compile(rf"([①-⑳])\s*({NUMBER})\s*(?:至|–|—|~|-|到)\s*({NUMBER})\s*秒([^①-⑳]+)")
REL_DUR_PREFIX = r"(?:停|顿|约|持|留|过|隔|短停|滞后|静默|停顿|再过|持续|延时|延迟|保持|长达|不足|小于|大于|约有|仅|前|最后|沉默|静止|凝视|维持|回神|片刻|停了|历时|耗时|经过|陷入)\s*"
SD20_TIME_PT_RE = re.compile(rf"(?<![\d.至到–—~-])({NUMBER})秒(?:时|处|起|末|左右)")
NEUTRAL_TIME_PT_RE = re.compile(rf"(?<![\d.至到–—~-])(?:于|在|第)\s*({NUMBER})秒(?![后内])")
SLOT_PATH = re.compile(r"^\s*([^\n(（]+?\.(?:png|jpe?g|webp|mp3|wav|m4a|mp4|mov))(?=\s|$|\(|（)", re.I)
MEDIA_ROOT_RE = re.compile(r"视觉资产根[：:]\s*`?([^`\r\n]+)`?")
AUDIO_ROOT_RE = re.compile(r"角色音色根[：:]\s*`?([^`\r\n]+)`?")
NO_MUSIC_RE = re.compile(r"(?:无|禁(?:止)?)(?:任何)?(?:背景)?\s*(?:配乐|音乐|BGM)", re.I)

_CAM_STRIP_RES = (
    (re.compile(r"前景[^，。；]*?(?:虚化|虚焦|轻虚)[^，。；]*"), lambda m: m.group(0) if re.search("背景|后景", m.group(0)) else ""),
    (re.compile(r"(?:近景|画[左右]|极窄|窄幅)[^，。；]*?(?:(?:虚化|虚焦|轻虚)[^，。；]*?(?:肩|背|框|门|柱|缘|侧)|(?:肩|背|框|门|柱|缘|侧)[^，。；]*?(?:虚化|虚焦|轻虚))"), ""),
    (re.compile(r"(?:椭圆|椭圆形|柔和|奶油|细腻|旋焦|物理|自然|浅景深带?)(?:散景|bokeh)", re.I), ""),
    (re.compile(r"(?:画[左右中]?)?后景(?!虚化|虚焦|散景|柔化|压暗|沉入|模糊)"), ""),
)
_HTML_PROMPT_RE = re.compile(
    r'<(div|pre)\b[^>]*class=["\'][^"\']*(?<![A-Za-z0-9_-])prompt-block(?![A-Za-z0-9_-])[^"\']*["\'][^>]*>(.*?)</\1>',
    re.S | re.I,
)
_HTML_EXT_RE = re.compile(
    r"""<(?:script|link|img|iframe|source|video|audio|embed|object)\b[^>]*\b(?:src|href|data|poster|srcset)\s*=\s*["']?[^"'>]*(?:https?:)?//|(?:url\(\s*|@import\s+)['"]?\s*(?:https?:)?//""",
    re.I,
)
_HTML_PLACEHOLDER_RE = re.compile(r"\{[A-Z][A-Z0-9_]{2,}\}")
SD26_VALID_RATIOS = (*VALID_RATIOS, "adaptive")
SD26_CANCELLED_RE = re.compile(
    r"first_frame|last_frame|首尾帧|多参考[^，。\n]{0,8}互斥"
    r"|多轮(?:再)?编辑|多轮延长|(?<![的在向到进出])(?:视频编辑|局部编辑|再编辑)(?!台|室|师|软件|机|员|间|部)"
    r"|前向延长|后向延长|Seedance\s*2\.5|SD2\.5|@img\d+|(?-i:@(?:audio|image|video)\d+)",
    re.I,
)
SD26_SD20_LEAK_RE = re.compile(r"⚠️|^(?:机位|摄影机运动|背景与光影|动作|风格)：", re.M)
SD26_EN_HDR_RE = re.compile(r"\b(?:Master intent|Environment|Audio globals|Dialogue language|Voice baseline):", re.I)
SD26_SHOT_RE = re.compile(rf"^\[({NUMBER})-({NUMBER})(?:s|秒)\]\s*镜头\s*(\d+)", re.M)
SD26_PHASE_RE = re.compile(rf"^\[({NUMBER})-({NUMBER})(?:s|秒)\]", re.M)
SD26_SINGLE_SHOT_RE = re.compile(rf"^\[0-({NUMBER})(?:s|秒)\]", re.M)
SD26_NO_MUSIC_PARENS_RE = re.compile(r"\((?:全片|本片|本段)?(?:无|禁)(?:任何)?(?:背景)?(?:配乐|音乐|BGM)\)", re.I)
_SD26_TECH_TOK = r"(?:\d+(?:\.\d+)?\s*(?:mm|s|fps)|[FT]/?\d+(?:\.\d+)?|VO|OS|POV|OTS|CU|MCU|MS|WS|EWS|ECU|MACRO|L-cut|J-cut|one-shot|Handles|SFX)"
_SD26_TECH_PARENS_RE = re.compile(rf"^\(\s*{_SD26_TECH_TOK}(?:[\s,/·]+{_SD26_TECH_TOK})*\s*\)$", re.I)
SD26_REF_RE = re.compile(r"@(图片|视频|音频|Image|Video|Audio)(\d+)")


def read(path):
    return Path(path).read_text(encoding="utf-8-sig")


def collect_svg_files(svg_paths=(), svg_dirs=()):
    """Collect deduplicated local .svg files and a filename index across explicit paths and directories."""
    pool, seen, by_base = [], set(), {}
    cands = [
        *(Path(p) for p in (svg_paths or ()) if p and Path(p).is_file()),
        *(fp for d in (svg_dirs or ()) if d and Path(d).is_dir() for fp in Path(d).rglob("*.svg") if fp.is_file()),
    ]
    for fp in cands:
        rk = str(fp.resolve())
        if rk not in seen:
            seen.add(rk)
            pool.append(fp)
            by_base.setdefault(fp.name, fp)
            by_base.setdefault(fp.name.lower(), fp)
    return pool, by_base


def resolve_svg_file(raw_file, base_dirs=(), by_base=None):
    """Resolve a blocking SVG path by absolute path, relative path under base_dirs, or indexed basename."""
    p = Path(raw_file)
    if p.is_absolute() and p.is_file():
        return p
    dirs = [Path(d) for d in (base_dirs or ()) if d and Path(d).is_dir()]
    for d in dirs:
        for cand in (d / p, d / p.name):
            if cand.is_file():
                return cand
    idx = by_base if by_base is not None else collect_svg_files(svg_dirs=dirs)[1]
    return idx.get(p.name) or idx.get(p.name.lower())


def parse_speech_norm(raw, *, strict=False):
    """Normalize speech_norm config accepting dict {'90': '九十'} or list [['90', '九十'], '90=九十']."""
    if not raw:
        return []
    if isinstance(raw, dict):
        return [(str(s), str(d)) for s, d in raw.items() if str(s)]
    pairs = []
    for item in raw if isinstance(raw, (list, tuple)) else ():
        if isinstance(item, (list, tuple)) and len(item) == 2 and str(item[0]):
            pairs.append((str(item[0]), str(item[1])))
        elif isinstance(item, str) and "=" in item and (s := item.partition("=")[0]):
            pairs.append((s, item.partition("=")[2]))
        elif strict:
            raise ValueError(f"invalid --speech-norm value {item!r}, expected SRC=DST")
    return pairs


def apply_speech_norm(text, speech_norm):
    for src, dst in speech_norm or ():
        text = text.replace(src, dst)
    return text


def run_speech_probe(lines):
    """Invoke sibling speech_probe.ps1 and return parsed timing records."""
    if not lines:
        return []
    if sys.platform != "win32":
        raise RuntimeError("SAPI 测速仅支持 Windows（非 Windows 环境请省略 --sapi）")
    probe = Path(__file__).with_name("speech_probe.ps1")
    shell = shutil.which("pwsh.exe") or shutil.which("pwsh") or shutil.which("powershell.exe") or "powershell.exe"
    completed = subprocess.run(
        [shell, "-NoProfile", "-NonInteractive", "-File", str(probe)],
        input=json.dumps(lines, ensure_ascii=False), capture_output=True, encoding="utf-8", timeout=120,
    )
    if completed.returncode != 0:
        raise RuntimeError(f"SAPI 未完成：{(completed.stderr or completed.stdout or '').strip()[:350]}")
    res = json.loads(completed.stdout)
    res = [res] if isinstance(res, dict) else res
    if len(res) != len(lines):
        raise RuntimeError(f"SAPI 返回条数不符（期望 {len(lines)}，实际 {len(res)}）")
    return res


def classify_sapi_margin(window, active, *, pace="normal"):
    """Shared SAPI active-speech margin classifier used by both sd20_lint and shotlist."""
    margin = window - active
    if margin < 0:
        return "overrun", margin
    if margin < Decimal("0.2"):
        return "tight_02", margin
    if pace == "fast":
        return "fast", margin
    if (active >= Decimal("2.0") and margin < Decimal("0.5")) or margin < Decimal("0.35"):
        return "tight_soft", margin
    return "ok", margin


def joins_line(lines, parts):
    """Allow a cut to consume a source space, never other punctuation or internal spaces."""
    pos = boundary = 0
    for part in parts:
        if not part.strip():
            return False
        while pos < len(lines) and boundary == len(lines[pos]):
            pos, boundary = pos + 1, 0
        if pos >= len(lines):
            return False
        line = lines[pos]
        if boundary and line[boundary:boundary + 1] == " " and not part.startswith(" "):
            boundary += 1
        if not line.startswith(part, boundary):
            return False
        boundary += len(part)
    return (not lines and not parts) or (pos == len(lines) - 1 and boundary == len(lines[pos]))


def _montage_joins(locked, parts):
    """Verify parts partition into ordered subsequences whose joins_line equals the locked multiset."""
    if any(not p.strip() for p in parts):
        return False
    if collections.Counter(locked) == collections.Counter(parts):
        return True
    if not locked or not parts or sum(len(p) for p in parts) > sum(len(ln) for ln in locked):
        return False
    if any(not any(p in ln for ln in locked) for p in parts):
        return False

    @functools.lru_cache(maxsize=4096)
    def _dfs(idx, rem, opened):
        if idx == len(parts):
            return not rem and not opened
        p = parts[idx]
        seen_open = set()
        for oi, suf in enumerate(opened):
            if suf in seen_open:
                continue
            seen_open.add(suf)
            cand = suf[1:] if (suf.startswith(" ") and not p.startswith(" ")) else suf
            if cand.startswith(p):
                rest = cand[len(p):]
                nxt_open = opened[:oi] + opened[oi + 1:] + ((rest,) if rest else ())
                if _dfs(idx + 1, rem, tuple(sorted(nxt_open))):
                    return True
        seen_rem = set()
        for ri, ln in enumerate(rem):
            if ln in seen_rem:
                continue
            seen_rem.add(ln)
            if ln.startswith(p):
                rest = ln[len(p):]
                nxt_rem = rem[:ri] + rem[ri + 1:]
                nxt_open = opened + ((rest,) if rest else ())
                if _dfs(idx + 1, nxt_rem, tuple(sorted(nxt_open))):
                    return True
        return False

    return _dfs(0, tuple(sorted(locked)), ())


def _check_script_alignment(script, parts, speech_norm, errors, msg, *, montage_order=False):
    if script is not None:
        norm = parse_speech_norm(speech_norm)
        locked = [apply_speech_norm(ln, norm) for ln in SPOKEN.findall(script)]
        part_norm = [apply_speech_norm(p, norm) for p in parts]
        ok = _montage_joins(locked, part_norm) if montage_order else joins_line(locked, part_norm)
        if not ok:
            errors.append(msg)


def _check_timeline_shots(shots, errors, prefix=""):
    """Validate contiguous 0-based shot timing and 1-based numbering across SD2.0 & SD2.6."""
    end = Decimal(0)
    for i, m in enumerate(shots, 1):
        start, stop = Decimal(m.group(1)), Decimal(m.group(2))
        if start != end or start >= stop or int(m.group(3)) != i:
            errors.append(f"{prefix}S{i} 镜号或时间{'轴' if prefix else ''}断裂")
        end = stop
    return end


def scan_shot_common(light, action_texts, body_ns, start, stop, *, is_first, neutral=False, acting_texts=()):
    """Shared per-shot semantic checks returning uniform (kind, value, extra) tuples independent of caller routing."""
    hits, time_re = [], NEUTRAL_TIME_PT_RE if neutral else SD20_TIME_PT_RE
    if m := PINK_ELEPHANT_LIGHT_RE.search(light):
        hits.append(("pink_light", m[0], None))
    for act_ns in action_texts:
        if m := SCREEN_SIDE.search(DYNAMIC_SCREEN_VECTOR.sub("", act_ns)):
            hits.append(("screen_side", m[0], None))
            break
    for perf in acting_texts:
        if m := SCREEN_SIDE.search(DYNAMIC_SCREEN_VECTOR.sub("", perf)):
            hits.append(("acting_screen_side", m[0], None))
            break
    if is_first and (m := SHOT1_PREV_REF.search(body_ns)):
        hits.append(("shot1_prev", m[0], None))
    if stiff := list(dict.fromkeys(STIFF_WORDING_RE.findall(body_ns))):
        hits.append(("stiff", "/".join(stiff), None))
    for mt in time_re.finditer(body_ns):
        if not re.search(REL_DUR_PREFIX + r"$", body_ns[max(0, mt.start() - 6):mt.start()]):
            pt = Decimal(mt.group(1))
            if pt < start or pt > stop:
                hits.append(("time_pt", mt.group(0), pt))
    return hits


def declarations(prompt):
    result = []
    for line in prompt.splitlines():
        if not (stripped := line.strip()):
            continue
        if not stripped.startswith("@"):
            break
        result.extend(re.findall(r"@([^\s(（、+,，:：]+)", re.split(r"[（(—–：:]", stripped, maxsplit=1)[0]))
    return result


def check_ref_caps(counts_3, max_slots, max_total, *, prefix="", variant="",
                   require_visual_for_audio=True, compact_slot_msg=False):
    """Unified multimodal reference slot-cap validator across SD2.0, SD2.6, and neutral."""
    issues, total = [], sum(counts_3)
    if require_visual_for_audio and counts_3[2] and not (counts_3[0] or counts_3[1]):
        issues.append(f"{prefix}音频参考缺少图像或视频输入")
    if compact_slot_msg:
        if any(c > cap for c, cap in zip(counts_3, max_slots)):
            issues.append(f"{prefix}参考槽超限")
        if max_total and total > max_total:
            issues.append(f"{prefix}参考总文件数 {total} 超出上限 {max_total}")
    else:
        v_tag = f" {variant} " if variant else ""
        for cn, c, cap in zip(("图片", "视频", "音频"), counts_3, max_slots):
            if c > cap:
                issues.append(f"{prefix}{cn}参考数 {c} 超出{v_tag}上限 {cap}")
        if max_total and total > max_total:
            issues.append(f"{prefix}全模态参考总数 {total} 超出{v_tag}上限 {max_total}")
    return issues


def slot_checks(operator, prompt, pairs, max_slots=(9, 3, 3), max_total_slots=12):
    slots, handles, issues, previous = [0, 0, 0], [], [], 0
    for index, name, rest in SLOTS.findall(operator):
        if not (match := MEDIA.search(rest)):
            issues.append("清单缺少文件 " + name)
            continue
        stem, ext = match.groups()
        kind = 1 if ext.lower() in ("mp4", "mov") else 2 if ext.lower() in ("mp3", "wav", "m4a") else 0
        slots[kind] += 1
        handles.append(name)
        if index != str(slots[kind]) or kind < previous or stem != name:
            issues.append("上传序号、类型或文件名不符 " + name)
        previous = kind
    issues.extend(check_ref_caps(slots, max_slots, max_total_slots, compact_slot_msg=True))
    if len(handles) != len(set(handles)) or handles != declarations(prompt):
        issues.append("顶部句柄与上传顺序不一致或重复")
    issues.extend("成对参考不全 " + " + ".join(g) for g in pairs if set(g).intersection(handles) and not set(g).issubset(handles))
    return issues


def collapse(framing):
    positive = re.sub(r"[^，。；）]*?(?:自然)?(?:(?:留在|落在|落于|落至|处于|出|置于)画外|(?:不入画|未入画))", "", framing)
    positive = re.sub(r"(?:不含|不带|不见|不拍|不收|无任何|画外)[^，。；）]*", "", positive)
    return (
        re.search("近景|特写|微距", positive)
        and re.search("眼眸|面容|人脸|冷眸|面庞|双眸|脸部", positive)
        and re.search("鞋跟|鞋面|鞋底|帆布鞋|地毯膝前|脚边地面", positive)
        and not re.search("蹲|趴|俯身贴|坐地|躺", positive)
    )


def _style_fields_ok(fields, medium="photoreal", object_only=False):
    if object_only:
        bases = (STYLE_KEYS_OBJECT_ONLY, STYLE_KEYS_OBJECT_MATERIAL, STYLE_KEYS, STYLE_KEYS_MATERIAL, STYLE_KEYS_NO_SKIN)
    else:
        bases = (STYLE_KEYS,) if medium == "photoreal" else (STYLE_KEYS, STYLE_KEYS_MATERIAL, STYLE_KEYS_NO_SKIN)
    return any(fields == base or fields == [k for k in base if k != "环境活动"] for base in bases)


def _style_segment(tail, key):
    matches = list(STYLE_FIELD_RE.finditer(tail))
    for idx, m in enumerate(matches):
        if m.group(1) == key:
            return tail[m.end():matches[idx + 1].start() if idx + 1 < len(matches) else len(tail)]
    return ""


def check_style_policy(tail, *, medium="photoreal", object_only=False, fps="24fps", no_music=True,
                       require_fields=True, mode="sd20", style_count=1):
    """Single source of truth for style-lock field order, FPS, music policy, and semantic checks across SD2.0 & neutral."""
    errors, warnings, fields = [], [], STYLE_FIELD_RE.findall(tail)
    fps_s = "" if not fps else str(fps).strip()
    fps_tok = "" if not fps_s else (fps_s if fps_s.lower().endswith("fps") else fps_s + "fps")
    fps_ok = bool(re.search(rf"(?<!\d){re.escape(fps_tok)}(?![A-Za-z0-9])", tail, re.I)) if fps_tok else bool(re.search(r"(?<!\d)\d+fps", tail, re.I))
    has_no_music = bool(NO_MUSIC_RE.search(_style_segment(tail, "音乐")))
    is_sd20 = mode == "sd20"
    if is_sd20:
        if require_fields:
            if not _style_fields_ok(fields, medium=medium, object_only=object_only) or style_count != 1 or not fps_ok:
                errors.append("风格锁字段、次序或帧率不符")
            if no_music != has_no_music:
                errors.append("无配乐约束缺失" if no_music else "配乐策略与音乐字段冲突")
    else:
        if require_fields:
            if not _style_fields_ok(fields, medium=medium, object_only=object_only):
                errors.append("风格锁字段或次序不符（须遵循10字段正交规范）")
            if fps_tok and not re.search(rf"(?<!\d){re.escape(fps_tok)}", tail, re.I):
                errors.append(f"风格锁缺少预期帧率 {fps_tok}")
        if "音频" not in fields or "音乐" not in fields:
            errors.append("neutral 须显式包含音频与音乐声明（避免自动配乐）")
        elif no_music != has_no_music:
            errors.append("未按无配乐策略声明无配乐" if no_music else "配乐策略与音乐字段冲突")
    if not tail:
        return errors, warnings
    if is_sd20:
        if KELVIN.search(_style_segment(tail, "色彩")):
            warnings.append(("kelvin", "尾段色彩占比含色温刻度（色温归灯光字段）"))
        if pe := PINK_ELEPHANT_LIGHT_RE.search(_style_segment(tail, "灯光")):
            warnings.append(("pink", "尾段灯光含负向排雾或排补光词（易反向引入非预期元素），改用正向光衰与空气通透描述：" + pe[0]))
        for ban_m in re.finditer(r"禁([^。；;\n]+)", _style_segment(tail, "风格")):
            seen = set()
            for item in (re.sub(r"\s+", "", x).lower() for x in re.split(r"[、，,与及和]+", ban_m.group(1)) if x.strip()):
                if item in seen:
                    warnings.append(("dup_ban", "尾段风格禁词存在重复项：" + item))
                    break
                seen.add(item)
    elif pe := PINK_ELEPHANT_LIGHT_RE.search(tail):
        warnings.append(("pink", "含白象式冗余光影/雾感负向词：" + pe[0]))
    if red_neg := REDUNDANT_STYLE_NEG_RE.search(tail):
        warnings.append(("redundant", ("尾段含同义冗余负向词，正向表述已清晰时请精简：" if is_sd20 else "尾段含同义冗余负向词：") + red_neg[0]))
    if (perf := _style_segment(tail, "表演").strip().rstrip("。")) and (len(perf) > 60 or perf.count("。") >= 1):
        warnings.append(("perf_len", f"尾段表演字段偏长或含多句（当前 {len(perf)} 字；建议凝练为 1 句全剧表演美学基调，勿复述单镜剧情）（软提示）"))
    if medium == "photoreal":
        pos_style = re.sub(r"(?:严?禁(?:止)?|无|非|避免|拒绝|排除)[^。；;\n]*", "", _style_segment(tail, "风格"))
        if cg := PHOTOREAL_CG_RE.search(pos_style):
            warnings.append(("cg", "真人实拍风格锁正向描述含 CG/渲染触发词，建议改为物理实拍光学表述：" + cg[0]))
    elif medium == "stylized3d":
        for neg_m in re.finditer(r"(?:严?禁(?:止)?|无|排除)[^。；;\n]*", tail):
            if ban := STYLIZED3D_SELF_BAN_RE.search(neg_m.group(0)):
                errors.append("风格化 3D 媒介下风格锁含冲突禁词：" + ban[0])
                break
    return errors, warnings


def _extract_shot_fields(body):
    """Extract the four per-shot fields, preserving multiline continuation lines on 动作：."""
    fields, cur_key, cur_lines = [], None, []
    for line in body.splitlines():
        if m := re.match(r"^(机位|摄影机运动|背景与光影|动作)：(.*)$", line):
            if cur_key is not None:
                fields.append((cur_key, "\n".join(cur_lines).strip()))
            cur_key, cur_lines = m.group(1), [m.group(2)]
        elif line.startswith("⚠️"):
            if cur_key is not None:
                fields.append((cur_key, "\n".join(cur_lines).strip()))
                cur_key, cur_lines = None, []
        elif cur_key == "动作" and line.strip():
            cur_lines.append(line.strip())
    if cur_key is not None:
        fields.append((cur_key, "\n".join(cur_lines).strip()))
    return fields


def audit_unit(op, prompt, ratio="9:16", pairs=(), strict_style=True, *,
               acting_shots=None, fps="24fps", no_music=True, medium="photoreal", object_only=False,
               max_seconds=15, max_chars=5000, max_slots=(9, 3, 3), max_total_slots=12):
    errors, warnings = slot_checks(op, prompt, pairs, max_slots=max_slots, max_total_slots=max_total_slots), []
    shots = list(SHOT.finditer(prompt))
    non_empty = [ln.strip() for ln in prompt.splitlines() if ln.strip()]
    footer = FOOTER.fullmatch(non_empty[-1]) if non_empty else None
    duration = Decimal(footer[1]) if footer else Decimal(0)
    style_pos = prompt.rfind("\n风格：")
    body_before_style = prompt[:style_pos] if style_pos >= 0 else prompt
    body_no_speech = BRACED_RE.sub("", body_before_style)

    for cond, out, msg in (
        (medium not in VALID_MEDIUMS, errors, "不支持的媒介类型 " + str(medium)),
        (ratio not in VALID_RATIOS, errors, "不支持的画幅"),
        (not footer or footer[2] != ratio or not 4 <= duration <= Decimal(str(max_seconds)), errors, "时长或画幅尾注错误"),
        (len(prompt) > max_chars, errors, f"超过 {max_chars} 字符"),
        (max_chars - 200 < len(prompt) <= max_chars, warnings, "字符余量不足 200"),
        (bool(re.search(r"\{[^}]*\{", prompt)), errors, "对白括号嵌套"),
        (not shots or len(re.findall(r"^\[.*?\].*镜头", prompt, re.M)) != len(shots), errors, "缺失或损坏镜标"),
        (any(int(n) != len(shots) for n in re.findall("本视频严格(?:只有|由)([0-9]+)个", prompt)), errors, "镜数声明不符"),
        (prompt.count("{") != prompt.count("}") or prompt.count("{") != len(re.findall(r"\{[^{}\n]+\}", prompt)), errors, "对白括号错误"),
        (strict_style and not re.search(r"^⚠️空间布局", prompt, re.M), errors, "缺少空间布局"),
        (strict_style and not re.search(r"本视频严格(?:只有|由)\d+个", prompt), errors, "缺少镜数声明"),
        (strict_style and bool(re.search(r"\{[^}]*\d", prompt)), errors, "口播含数字"),
        (bool(BAD_LIPSYNC_MIME.search(body_before_style)), errors, "未发声角色出现跟读或错误对口型描写"),
    ):
        if cond:
            out.append(msg)
    for pat, txt, out, msg in (
        (LEAK, BRACED_RE.sub("", prompt), errors, "语法或元信息泄漏 "),
        (BRANCH_LEAK_RE, prompt, warnings, "正文或风格锁残留未收束的条件分支说明，应移出复制区："),
        (COMPASS, re.sub(r"^@[^\n]+", "", body_no_speech, flags=re.M), errors, "视频提示词含俯视图罗盘方位词，须改用具体实景空间位置："),
        (ABSTRACT_POS, body_no_speech, errors, "正文含抽象位置代号，须换为具体实景空间位置名："),
        (CROSS_UNIT_REF, body_no_speech, errors, "含跨单元相对指代，独立片段无跨段记忆，须自洽写出开场状态："),
    ):
        if m := pat.search(txt):
            out.append(msg + m[0])

    tail = prompt[style_pos:] if style_pos >= 0 else ""
    st_err, st_warn = check_style_policy(
        tail, medium=medium, object_only=object_only or bool(re.search(r"纯器物|纯空镜|无人物单元", op)),
        fps=fps, no_music=no_music, require_fields=strict_style, mode="sd20", style_count=prompt.count("\n风格："),
    )
    errors.extend(st_err)
    warnings.extend(msg for _, msg in st_warn)

    if (dlg := re.search(r"^⚠️对白规则：([^\n]+)", prompt, re.M)) and RIGID_DIALOGUE_RULE.search(dlg[1]):
        has_int = bool(INTERRUPTION_OR_OVERLAP.search(body_before_style))
        (errors if has_int else warnings).append(
            "对白规则过于绝对，与本单元打断/抢话/未完成句冲突" if has_int
            else "对白规则含绝对闭口或单镜限制，建议改为允许自然情绪反应与打断抢话的动态口型规则"
        )

    end = _check_timeline_shots(shots, errors)
    for i, marker in enumerate(shots):
        start, stop = map(Decimal, marker.groups()[:2])
        label = f"S{i + 1} "
        body = prompt[marker.end():shots[i + 1].start() if i + 1 < len(shots) else len(prompt)].split("\n风格：")[0]
        shot_fields = _extract_shot_fields(body)
        if [k for k, _ in shot_fields] != list(FIELDS) or any(not v.strip() for _, v in shot_fields):
            errors.append(label + "四字段缺失、重复或乱序")
            continue
        camera, motion, light, action = [v for _, v in shot_fields]
        cam_chk = camera
        for pat, repl in _CAM_STRIP_RES:
            cam_chk = pat.sub(repl, cam_chk)
        act_ns, body_ns = BRACED_RE.sub("", action), BRACED_RE.sub("", body)
        acting = re.findall(r"^⚠️⚠️⚠️微表演细节：[ \t]*([^\n]*(?:\n- [^\n]+)*)", body, re.M)
        for cond, out, msg in (
            (bool(re.search("背景|后景|虚化|散景|bokeh", cam_chk, re.I)), warnings, "机位提及背景或散景，确认仅用于交代主体构图参照（软提示）"),
            (bool(re.search(r"(?<!禁写)(?<!禁用)(?<!严禁)(?<!不要)(?<!不可)(?<!勿写)(?<!非)左右镜像", camera)), errors, "规则 B 反向回拍严禁写「左右镜像」，请改写为沿纵轴反向回拍画面左右旋转对调"),
            (bool(collapse(camera)) and not VERTICAL_TILT_RE.search(motion), errors, "近景同时要求读脸与地面，按视线拆插镜"),
            (bool(KELVIN.search(light)), warnings, "单镜背景与光影含色温刻度（色温通常归尾段全局灯光，局部特种灯可保留）（软提示）"),
            (bool(re.search(r"(?:全镜无对白|连戏|伏笔)", body_ns)), warnings, "复核元语言、抽象或冗余描述"),
            (len(acting) > 1 or any(not e.strip() for e in acting), errors, "微表演重复或内容为空"),
            (acting_shots is not None and ((i + 1 in acting_shots) != bool(acting)), errors, "微表演与镜头记录不一致"),
            (acting_shots is None and "{" in action and not acting and "画外" not in action and not re.search(r"大远景|远景|(?<!中)全景", camera), warnings, "对白镜缺微表演，核对画内演员与听者（中景顺时融演可留存）"),
        ):
            if cond:
                out.append(label + msg)
        for kind, val, extra in scan_shot_common(light, (act_ns,), body_ns, start, stop, is_first=(i == 0), neutral=False, acting_texts=acting):
            if kind == "pink_light":
                warnings.append(f"{label}单镜背景与光影含负向排雾或排补光词，改用正向光影描述：{val}")
            elif kind == "screen_side":
                warnings.append(f"{label}动作栏含画面方位词（静态站位归机位栏；静止凝视宜写实景目标或「目光未移」，发生视线转移时按实际眼动或转头幅度描写，确有叙事需要可留存）（软提示）")
            elif kind == "acting_screen_side":
                warnings.append(f"{label}微表演含画面方位词（静态朝向归机位栏；静止凝视宜写实景目标或「目光未移」，发生视线转移时按实际眼动或转头幅度描写，确有叙事需要可留存）（软提示）")
            elif kind == "shot1_prev":
                errors.append("S1 单元首镜含跨片段相对指代，首镜须自洽写出开场状态：" + val)
            elif kind == "stiff":
                warnings.append(f"{label}含过度僵硬措辞「{val}」（软提示）")
            elif kind == "time_pt":
                errors.append(f"{label}触发点越界 {extra}")
        ranges = [(sm.group(2), sm.group(3)) for sm in STEP_RE.finditer(act_ns)]
        for mr in re.finditer(rf"({NUMBER})(?:至|–|—|~|-|到)({NUMBER})秒", body_ns):
            pre = body_ns[max(0, mr.start() - 6):mr.start()]
            if not (re.search(REL_DUR_PREFIX + r"$", pre) or re.search(r"[①-⑳]\s*$", pre) or re.match(r"^(?:后|内)", body_ns[mr.end():mr.end() + 2])):
                ranges.append((mr.group(1), mr.group(2)))
        errors.extend(f"{label}内部时间越界 {a}–{b}" for a, b in ranges if not start <= Decimal(a) < Decimal(b) <= stop)
    if end != duration:
        errors.append("镜尾与单元时长不符")
    return errors, warnings, len(shots), duration


def _extract_unit_pairs(blocks):
    unit_indices = [idx for idx, blk in enumerate(blocks) if blk.startswith("【Unit ")]
    if unit_indices:
        if any(idx + 1 >= len(blocks) or blocks[idx + 1].startswith("【Unit ") for idx in unit_indices):
            return None
        return [(blocks[idx], blocks[idx + 1]) for idx in unit_indices]
    return list(zip(blocks[::2], blocks[1::2])) if blocks and len(blocks) % 2 == 0 else None


def audit(text, script=None, page=None, pairs=(), frozen=None, first=1, *,
          ratio="9:16", fps="24fps", no_music=True, speech_norm=(), medium="photoreal", object_only=False,
          max_seconds=15, max_chars=5000, max_slots=(9, 3, 3), max_total_slots=12, strict_style=True,
          montage_order=False):
    blocks = FENCE.findall(text)
    errors, notes, videos, count, seconds = [], [], [], 0, Decimal(0)
    unit_pairs = _extract_unit_pairs(blocks)
    if not unit_pairs or len(re.findall(r"^" + chr(96) * 3 + "text", text, re.M)) != len(blocks):
        errors.append("清单和视频必须成对且围栏完整")
        unit_pairs = []
    for op, video in unit_pairs:
        uid = f"U-{len(videos) + first:02}"
        if not op.startswith("【Unit " + uid):
            errors.append(uid + " 清单编号断裂")
        bad, warn, n, duration = audit_unit(
            op, video, ratio=ratio, pairs=pairs, strict_style=strict_style, fps=fps, no_music=no_music,
            medium=medium, object_only=object_only, max_seconds=max_seconds, max_chars=max_chars,
            max_slots=max_slots, max_total_slots=max_total_slots,
        )
        errors.extend(f"{uid} {msg}" for msg in bad)
        notes.extend(f"{uid} {msg}" for msg in warn)
        count += n
        seconds += duration
        videos.append(video)
    parts = re.findall(r"\{([^{}\n]+)\}", "\n".join(videos))
    _check_script_alignment(script, parts, speech_norm, errors, "对白分片与定稿原文不符，核查顺序、字词、空格和标点", montage_order=montage_order)
    if frozen is not None and (first != 1 or not videos or videos[0] not in FENCE.findall(frozen)):
        errors.append("U-01 与冻结稿不符")
    if page is not None:
        errors.extend(html_parity_check(videos, page)[0])
    return dict(units=len(videos), shots=count, seconds=float(seconds), fragments=len(parts),
                max_chars=max(map(len, videos), default=0), errors=errors, review=notes)


def html_parity_check(expected_prompts, page_html):
    """Cross-platform HTML workorder check: byte-identical .prompt-block, zero external URLs, zero template placeholders."""
    errors = []
    page_clean = re.sub(r"<!--.*?-->", "", page_html, flags=re.S)
    actual_prompts = [html.unescape(body) for _, body in _HTML_PROMPT_RE.findall(page_clean)]
    if expected_prompts is not None and actual_prompts != list(expected_prompts):
        if len(actual_prompts) != len(expected_prompts):
            errors.append(f"HTML 复制区数量不符（期望 {len(expected_prompts)}，实际 {len(actual_prompts)}）")
        else:
            for idx, (exp, act) in enumerate(zip(expected_prompts, actual_prompts), 1):
                if exp != act:
                    pos = next((k for k, (a, b) in enumerate(zip(exp, act)) if a != b), min(len(exp), len(act)))
                    errors.append(f"HTML 复制区与 Markdown 正文不一致（U-{idx:02} 首处差异 @char {pos}，期望 {len(exp)} 字 / 实际 {len(act)} 字）")
                    break
    if m_ext := _HTML_EXT_RE.search(page_clean):
        errors.append("HTML 引用外网资源：" + m_ext.group(0)[:60])
    if m_ph := _HTML_PLACEHOLDER_RE.search(re.sub(r"<script\b[^>]*>.*?</script>", "", page_clean, flags=re.S | re.I)):
        errors.append("HTML 残留未替换模板占位符：" + m_ph.group(0))
    return errors, actual_prompts


def _sd26_ref_kind(tok):
    return "img" if tok in ("图片", "Image") else "vid" if tok in ("视频", "Video") else "aud"


def audit_sd26(source_text, *, is_html=False, script=None, page=None, variant="flagship", speech_norm=None, montage_order=False):
    """Lightweight deterministic linter for Seedance 2.6 Omni Reference prompts & HTML workorders."""
    errors, caps = [], {"flagship": (30, 10, 10, 50), "flash": (10, 5, 5, 20)}.get(variant, (30, 10, 10, 50))
    if is_html:
        page_errs, prompts = html_parity_check(None, source_text)
        errors.extend(page_errs)
        if not prompts:
            errors.append("HTML 工单未找到 Seedance 2.6 .prompt-block 提示词块")
    else:
        prompts = [b for b in FENCE.findall(source_text) if any(h in b for h in ("[视觉锁定]", "[多镜头时间轴]", "[单镜时间轴]", "[全局声场与防脏字]"))]
        if not prompts:
            errors.append("未找到 Seedance 2.6 全模态参考提示词代码块")
        if page is not None:
            errors.extend(html_parity_check(prompts, page)[0])

    total_shots, total_sec, all_spoken = 0, Decimal(0), []
    for idx, blk in enumerate(prompts, 1):
        uid = f"U-{idx:02}"
        blk_ns = BRACED_RE.sub("", blk)
        if "[下单元继承末态]" in blk:
            errors.append(f"{uid} [下单元继承末态] 必须置于可复制提示词块之外")
        for pat, txt, msg in (
            (SD26_CANCELLED_RE, blk_ns, "超出本技能 Seedance 2.6 全模态参考范围的语法或旧版 2.5 残留："),
            (SD26_SD20_LEAK_RE, blk, "混入 Seedance 2.0 专用语法："),
            (SD26_EN_HDR_RE, blk, "混入英文段落头："),
            (CROSS_UNIT_REF, blk_ns, "含跨单元相对指代，独立片段须自洽写出开场状态："),
            (COMPASS, blk_ns, "含俯视图罗盘方位词，须改用具体实景空间位置："),
        ):
            if m := pat.search(txt):
                errors.append(f"{uid} {msg}{m.group(0)}")
        errors.extend(f"{uid} 缺少必备段落 {req}" for req in ("[视觉锁定]", "[全局声场与防脏字]") if req not in blk)
        if "[多镜头时间轴]" not in blk and "[单镜时间轴]" not in blk:
            errors.append(f"{uid} 缺少 [多镜头时间轴] 或 [单镜时间轴]")

        has_ref_hdr = "[参考主权声明]" in blk
        ref_sec = _sd26_extract_section(blk, "[参考主权声明]")
        decl_refs = {(_sd26_ref_kind(k), int(n)) for k, n in SD26_REF_RE.findall(ref_sec)} if ref_sec else set()
        by_kind, undeclared = {"img": set(), "vid": set(), "aud": set()}, []
        for kind_tok, num_s in SD26_REF_RE.findall(blk):
            k_key, num_i = _sd26_ref_kind(kind_tok), int(num_s)
            by_kind[k_key].add(num_i)
            if has_ref_hdr and (k_key, num_i) not in decl_refs and f"@{kind_tok}{num_s}" not in undeclared:
                undeclared.append(f"@{kind_tok}{num_s}")
        counts_3 = [len(by_kind["img"]), len(by_kind["vid"]), len(by_kind["aud"])]
        if sum(counts_3) > 0 and not has_ref_hdr:
            errors.append(f"{uid} 引用了全模态句柄但缺少 [参考主权声明]")
        if undeclared:
            errors.append(f"{uid} 正文引用了未在 [参考主权声明] 登记的句柄：{'、'.join(undeclared)}")
        for k, cn in (("img", "图片"), ("vid", "视频"), ("aud", "音频")):
            if by_kind[k] and (max(by_kind[k]) != len(by_kind[k]) or min(by_kind[k]) != 1):
                errors.append(f"{uid} {cn}参考句柄编号未从 1 连续递增")
        errors.extend(check_ref_caps(counts_3, caps[:3], caps[3], prefix=f"{uid} ", variant=variant, require_visual_for_audio=False))

        tl_multi = _sd26_extract_section(blk, "[多镜头时间轴]")
        tl_single = _sd26_extract_section(blk, "[单镜时间轴]")
        shots, end_t = list(SD26_SHOT_RE.finditer(tl_multi or blk)), Decimal(0)
        if tl_multi or shots:
            if tl_multi and not shots:
                errors.append(f"{uid} [多镜头时间轴] 缺少有效的「镜头N」分段")
            else:
                if tl_multi and len(list(SD26_PHASE_RE.finditer(tl_multi))) != len(shots):
                    errors.append(f"{uid} [多镜头时间轴] 含未按「镜头N」编号的时间段")
                end_t = _check_timeline_shots(shots, errors, prefix=f"{uid} ")
                if any(int(n) != len(shots) for n in re.findall(r"本视频严格由\s*(\d+)\s*个不同机位", blk)):
                    errors.append(f"{uid} [多镜硬切声明] 镜数与时间轴不符")
                total_shots += len(shots)
        elif tl_single and (phases := list(SD26_PHASE_RE.finditer(tl_single))):
            cur = Decimal(0)
            for pi, pm in enumerate(phases, 1):
                ps, pe = Decimal(pm.group(1)), Decimal(pm.group(2))
                if ps != cur or ps >= pe:
                    errors.append(f"{uid} 单镜时间轴第 {pi} 段 [{pm.group(1)}-{pm.group(2)}s] 时间断裂")
                cur = pe
            end_t, total_shots = cur, total_shots + 1
        elif not tl_multi and (m_one := SD26_SINGLE_SHOT_RE.search(blk)):
            end_t, total_shots = Decimal(m_one.group(1)), total_shots + 1
        else:
            errors.append(f"{uid} 缺少有效时间轴分段")
        if end_t > 0:
            if end_t != int(end_t) or not Decimal(4) <= end_t <= Decimal(30):
                errors.append(f"{uid} 单元时长 {end_t}s 不符合 Seedance 2.6 4–30s 整数规范")
            total_sec += end_t

        non_empty = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        if non_empty and (mf := FOOTER.fullmatch(non_empty[-1])):
            if end_t > 0 and Decimal(mf.group(1)) != end_t:
                errors.append(f"{uid} 末行时长尾注 {mf.group(1)}s 与时间轴 {end_t}s 不符")
            if mf.group(2).lower() not in SD26_VALID_RATIOS:
                errors.append(f"{uid} 末行画幅 {mf.group(2)} 不在 Seedance 2.6 枚举内")
        if re.search(r"\{[^}]*\{", blk) or blk.count("{") != blk.count("}"):
            errors.append(f"{uid} 对白大括号嵌套或不闭合")
        aud_sec = _sd26_extract_section(blk, "[全局声场与防脏字]")
        if aud_sec and NO_MUSIC_RE.search(aud_sec):
            tl_body = re.sub(r"^\[[^\]]+\](?:\s*镜头\s*\d+(?:[（(][^）)\n]*[）)])?[:：]?)?", "", tl_multi or tl_single, flags=re.M)
            scan_parens_txt = BRACED_RE.sub("", tl_body + "\n" + aud_sec)
            bad_parens = [pm.group(0) for pm in re.finditer(r"\([^()\n]{2,}\)", scan_parens_txt) if not _SD26_TECH_PARENS_RE.fullmatch(pm.group(0))]
            if SD26_NO_MUSIC_PARENS_RE.search(blk_ns) or bad_parens:
                errors.append(f"{uid} 无配乐策略下禁止写配乐圆括号" + (f"：{bad_parens[0]}" if bad_parens else ""))
        all_spoken.extend(re.findall(r"\{([^{}\n]+)\}", blk))

    _check_script_alignment(script, all_spoken, speech_norm, errors, "Seedance 2.6 对白分片与定稿原文不符", montage_order=montage_order)
    return {
        "mode": "sd26", "variant": variant, "units": len(prompts), "shots": total_shots,
        "seconds": float(total_sec), "fragments": len(all_spoken),
        "max_chars": max(map(len, prompts), default=0), "errors": errors, "review": [],
    }


_SVG_CROSS_REF_RE = re.compile(
    r"(?:承接|衔接|接续|回切|硬切(?:入夜|至|向)?|切(?:出|入|至|回|向)?|转入|转至|通往|见|同|续|至)\s*U-\d{2,}\b"
)
_SVG_MERGED_SUM_RE = re.compile(
    rf"(?:(?:=|总计|合计|共|总长|全[集场图]?|速览)\s*{NUMBER}s\s*[·|]\s*\d+\s*镜"
    rf"|{NUMBER}s\s*[·|]\s*\d+\s*镜\s*(?:·\s*)?U-\d{{2,}}\s*[&/／+＋]\s*U-\d{{2,}}"
    rf"|U-\d{{2,}}\s*(?:[&/／+＋、]|与|和|及)\s*U-\d{{2,}}[^\n]{{0,24}}?(?<![\d.\-–—~至到]){NUMBER}s\s*[·|]\s*\d+\s*镜)"
)


def cross_check_svg(svg_info, *, plan=None, md_text=None, warnings_out=None):
    """Cross-check SVG declared unit IDs, shot numbers, and duration/shot-count summary against plan.json or episode Markdown."""
    errors, joined = [], svg_info.get("joined_text", "")
    if not joined:
        return errors
    unit_map = {}
    if isinstance(plan, dict) and plan.get("units"):
        unit_map = {u["id"]: (Decimal(str(u["seconds"])), len(u.get("shots", []))) for u in plan["units"]}
    elif md_text:
        blocks = FENCE.findall(md_text)
        if any(any(h in b for h in _SD26_HDR_KEYS) for b in blocks):
            _, sd26_res, _ = _parse_sd26_units(md_text)
            unit_map = {r["unit"]["id"]: (Decimal(str(r["unit"]["seconds"])), len(r["shots"])) for r in sd26_res}
        else:
            for idx, (op, vid) in enumerate(_extract_unit_pairs(blocks) or [], 1):
                uid = m_u.group(1) if (m_u := re.search(r"【Unit\s+(U-\d{2,})", op)) else f"U-{idx:02}"
                shots = list(SHOT.finditer(vid))
                unit_map[uid] = (Decimal(shots[-1].group(2)) if shots else Decimal(0), len(shots))
    if not unit_map:
        return errors

    fname = svg_info.get("file", "svg")
    all_svg_units = list(dict.fromkeys(re.findall(r"\bU-\d{2,}\b", joined)))
    errors.extend(f"SVG {fname} 引用了分镜中不存在的单元 {uid}" for uid in all_svg_units if uid not in unit_map)

    # Always validate explicit prefixed shot IDs (U-xx-Syy) regardless of single/multi-unit layout
    for u_num, s_num in dict.fromkeys(re.findall(r"\b(U-\d{2,})-S(\d{2})\b", joined)):
        if u_num in unit_map and int(s_num) > unit_map[u_num][1]:
            errors.append(f"SVG {fname} 标注了 {u_num}-S{int(s_num):02d}，超出 {u_num} 实际镜数 {unit_map[u_num][1]}")

    # Strip cross-unit transition notes (e.g. 承接 U-01 / 衔接 U-02 / 硬切入夜 U-05) before classifying primary units
    primary_text = _SVG_CROSS_REF_RE.sub("", joined)
    primary_units = list(dict.fromkeys(re.findall(r"\bU-\d{2,}\b", primary_text)))
    clean_sum_text = _SVG_MERGED_SUM_RE.sub("", primary_text)

    if not primary_units:
        if warnings_out is not None:
            warnings_out.append(f"SVG {fname} 未标注单元编号（U-xx），无法自动对账镜数与时长")
    elif len(primary_units) == 1 and primary_units[0] in unit_map:
        uid = primary_units[0]
        exp_dur, exp_shots = unit_map[uid]
        svg_shots = sorted({int(n) for n in re.findall(r"(?<!U-\d{2}-)\bS(\d{2})\b", primary_text)})
        pref_shots = {int(s_num) for u_num, s_num in re.findall(r"\b(U-\d{2,})-S(\d{2})\b", primary_text) if u_num == uid}
        if svg_shots and max(svg_shots) > exp_shots:
            errors.append(f"SVG {fname} 标注了 S{max(svg_shots):02d}，超出 {uid} 实际镜数 {exp_shots}")
        if warnings_out is not None and exp_shots > 0:
            covered = set(svg_shots) | pref_shots
            if missing_shots := sorted(set(range(1, exp_shots + 1)) - covered):
                warnings_out.append(f"SVG {fname} 未覆盖 {uid} 全部镜号（缺少 {'、'.join(f'S{n:02d}' for n in missing_shots[:5])}）")
        for m_sum in re.finditer(rf"(?<![\d.\-–—~至到])({NUMBER})s\s*[·|]\s*(\d+)\s*镜", clean_sum_text):
            if Decimal(m_sum.group(1)) != exp_dur or int(m_sum.group(2)) != exp_shots:
                errors.append(f"SVG {fname} 声明 {m_sum.group(1)}s·{m_sum.group(2)}镜，与 {uid} 实际 {exp_dur}s·{exp_shots}镜 不符")
    elif len(primary_units) > 1:
        if warnings_out is not None:
            warnings_out.append(
                f"SVG {fname} 包含多个主单元（{'、'.join(primary_units)}），默认建议一单元一独立 SVG（仅同实景完全共享固定站位与机位组时复用），多单元图请以 U-xx-Syy 显式标镜保障完整对账"
            )
        # Validate explicit per-unit summaries while avoiding combined header totals (e.g. "U-01 & U-02 · 39s·12镜" or "= 44s·13镜")
        for m_us in re.finditer(
            rf"(?<![&/／+＋、])\b(U-\d{{2,}})(?!\s*(?:[&/／+＋、]|与|和|及)\s*U-\d{{2,}})[^U\n=]{{0,28}}?(?<![\d.\-–—~至到])({NUMBER})s\s*[·|]\s*(\d+)\s*镜",
            clean_sum_text,
        ):
            uid = m_us.group(1)
            if uid in unit_map:
                exp_dur, exp_shots = unit_map[uid]
                if Decimal(m_us.group(2)) != exp_dur or int(m_us.group(3)) != exp_shots:
                    errors.append(f"SVG {fname} 声明 {uid} {m_us.group(2)}s·{m_us.group(3)}镜，与 {uid} 实际 {exp_dur}s·{exp_shots}镜 不符")
    return errors


_SVG_FONT_PX_RE = re.compile(r"(\d+(?:\.\d+)?(?:px|pt|rem|em|%))", re.I)


def _svg_num(val, default=0.0):
    m = re.search(r"[+-]?\d+(?:\.\d+)?", str(val)) if val is not None else None
    return float(m.group(0)) if m else default


def _svg_prop_css(elem, prop, css):
    if prop in elem.attrib:
        return elem.attrib[prop]
    style = elem.attrib.get("style", "")
    if m := re.search(rf"(?:^|;)\s*{prop}\s*:\s*([^;]+)", style):
        return m.group(1).strip()
    if prop == "font-size" and (mf := re.search(r"(?:^|;)\s*font\s*:\s*([^;]+)", style)) and (px := _SVG_FONT_PX_RE.search(mf.group(1))):
        return px.group(1)
    for sel in [f".{c}" for c in elem.attrib.get("class", "").split()] + [elem.tag.split("}")[-1]]:
        if prop in css.get(sel, {}):
            return css[sel][prop]
    return None


def _has_nonzero_rot(tstr):
    if re.search(r"\b(?:matrix|skew[XY])\s*\(", tstr):
        return True
    for m in re.finditer(r"\brotate\(\s*([+-]?\d+(?:\.\d+)?)", tstr):
        ang = float(m.group(1)) % 360.0
        if min(ang, 360.0 - ang) > 1e-6:
            return True
    return False


def audit_svg(path, *, strict=False):
    """Audit SVG root, viewBox, visible @handle/filename leaks, canvas overflow, text overlaps, and unused <defs>."""
    path = Path(path)
    errors, warnings = [], []
    try:
        raw_svg = path.read_text(encoding="utf-8-sig", errors="replace")
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        return [f"{path.name}: {exc}"], [], {"file": path.name, "error": str(exc)}
    if root.tag.split("}")[-1] != "svg":
        return ["非 SVG " + path.name], [], {"file": path.name, "error": "not svg"}

    vb = [float(v) for v in re.findall(r"[+-]?\d+(?:\.\d+)?", root.attrib.get("viewBox", ""))]
    vx, vy, vw, vh = vb if len(vb) == 4 else (0.0, 0.0, _svg_num(root.attrib.get("width")), _svg_num(root.attrib.get("height")))
    css, id_map, defs_ids = {}, {}, []
    for elem in root.iter():
        if elem.attrib.get("id"):
            id_map[elem.attrib["id"]] = elem
        tag_nm = elem.tag.split("}")[-1]
        if tag_nm == "defs":
            for ch in elem:
                if ch.attrib.get("id"):
                    defs_ids.append(ch.attrib["id"])
        if tag_nm == "style" and elem.text:
            for m in re.finditer(r"([^{}]+)\{([^}]+)\}", elem.text):
                parsed = {k.strip(): v.strip() for item in m.group(2).split(";") if ":" in item for k, v in [item.split(":", 1)]}
                if "font-size" not in parsed and "font" in parsed and (px := _SVG_FONT_PX_RE.search(parsed["font"])):
                    parsed["font-size"] = px.group(1)
                for sel in (s.strip() for s in m.group(1).split(",")):
                    if re.fullmatch(r"[.#]?[A-Za-z0-9_-]+", sel):
                        css.setdefault(sel, {}).update(parsed)

    boxes, leaks, skip_tags = [], [], {"defs", "style", "title", "desc", "metadata", "script"}

    def delta(attr, key, fs, scale):
        d = attr.get(key)
        return 0.0 if d is None else (_svg_num(d) * fs if "em" in d else _svg_num(d)) * scale

    def resolve_fs(raw, parent_fs):
        if raw is None:
            return parent_fs
        s = str(raw).strip().lower()
        for suf, fac, dft in (("rem", 10.0, 1.0), ("em", parent_fs, 1.0), ("%", parent_fs / 100.0, 100.0), ("pt", 4.0 / 3.0, parent_fs)):
            if s.endswith(suf):
                return _svg_num(s, dft) * fac
        return _svg_num(s, parent_fs)

    def add_box(x, y, fs, anchor, text, is_rot, sx, sy):
        w, h = sum(fs if ord(ch) > 127 else fs * 0.56 for ch in text) * abs(sx), fs * 1.15 * abs(sy)
        x1 = x - w / 2.0 if anchor == "middle" else x - w if anchor == "end" else x
        boxes.append(dict(x1=x1, y1=y - h * 0.85, x2=x1 + w, y2=y + h * 0.15, text=text, is_rot=is_rot))

    def walk(elem, ox, oy, osx, osy, in_rot, p_fs, p_anchor, use_stack=()):
        tag = elem.tag.split("}")[-1]
        if tag in skip_tags or _svg_prop_css(elem, "display", css) == "none" or _svg_prop_css(elem, "visibility", css) == "hidden" or _svg_prop_css(elem, "opacity", css) == "0":
            return
        tstr = elem.attrib.get("transform", "")
        tx, ty, sx, sy = 0.0, 0.0, 1.0, 1.0
        for m in re.finditer(r"translate\(\s*([+-]?[\d.]+)(?:[\s,]+([+-]?[\d.]+))?\s*\)", tstr):
            tx, ty = tx + float(m.group(1)), ty + float(m.group(2) or "0")
        for m in re.finditer(r"scale\(\s*([+-]?[\d.]+)(?:[\s,]+([+-]?[\d.]+))?\s*\)", tstr):
            sx, sy = sx * float(m.group(1)), sy * float(m.group(2) if m.group(2) is not None else m.group(1))
        nx, ny, nsx, nsy = ox + tx * osx, oy + ty * osy, osx * sx, osy * sy
        nrot = in_rot or _has_nonzero_rot(tstr)
        fs, anchor = resolve_fs(_svg_prop_css(elem, "font-size", css), p_fs), _svg_prop_css(elem, "text-anchor", css) or p_anchor
        if tag == "use":
            href = (elem.attrib.get("href") or elem.attrib.get("{http://www.w3.org/1999/xlink}href") or "").strip()
            if href.startswith("#") and (ref_id := href[1:]) not in use_stack and (target := id_map.get(ref_id)) is not None:
                walk(target, nx + _svg_num(elem.attrib.get("x")) * nsx, ny + _svg_num(elem.attrib.get("y")) * nsy, nsx, nsy, nrot, fs, anchor, use_stack + (ref_id,))
            return
        if tag == "text":
            if raw_joined := " ".join(s.strip() for s in elem.itertext() if s and s.strip()):
                leaks.extend(SVG_LEAK.findall(raw_joined))
            bx = _svg_num(elem.attrib.get("x")) * nsx + nx + delta(elem.attrib, "dx", fs, nsx)
            by = _svg_num(elem.attrib.get("y")) * nsy + ny + delta(elem.attrib, "dy", fs, nsy)
            tspans = [c for c in elem if c.tag.split("}")[-1] == "tspan"]
            cx, cy, grouped = bx, by, []
            if tspans:
                if lead := (elem.text or "").strip():
                    grouped.append((bx, by, fs, anchor, lead))
            elif raw_full := "".join(elem.itertext()).strip():
                grouped.append((bx, by, fs, anchor, raw_full))
            for ts in tspans:
                tfs, tanc = resolve_fs(_svg_prop_css(ts, "font-size", css), fs), _svg_prop_css(ts, "text-anchor", css) or anchor
                cx = (_svg_num(ts.attrib["x"]) * nsx + nx if "x" in ts.attrib else cx) + delta(ts.attrib, "dx", tfs, nsx)
                cy = (_svg_num(ts.attrib["y"]) * nsy + ny if "y" in ts.attrib else cy) + delta(ts.attrib, "dy", tfs, nsy)
                if t := "".join(ts.itertext()).strip():
                    if grouped and not any(k in ts.attrib for k in ("x", "y", "dy")) and abs(cy - grouped[-1][1]) < 0.5:
                        gx, gy, gfs, ganc, gtxt = grouped[-1]
                        grouped[-1] = (gx, gy, max(gfs, tfs), ganc, gtxt + t)
                    else:
                        grouped.append((cx, cy, tfs, tanc, t))
                if tail := (ts.tail or "").strip():
                    if grouped and abs(cy - grouped[-1][1]) < 0.5:
                        gx, gy, gfs, ganc, gtxt = grouped[-1]
                        grouped[-1] = (gx, gy, max(gfs, fs), ganc, gtxt + tail)
                    else:
                        grouped.append((cx, cy, fs, anchor, tail))
            for gx, gy, gfs, ganc, gtxt in grouped:
                add_box(gx, gy, gfs, ganc, gtxt, nrot, nsx, nsy)
            return
        for child in elem:
            walk(child, nx, ny, nsx, nsy, nrot, fs, anchor, use_stack)

    walk(root, 0.0, 0.0, 1.0, 1.0, False, 10.0, "start")
    if uniq_leaks := list(dict.fromkeys(leaks)):
        errors.append(f"SVG 含底层句柄或文件名泄漏 {path.name}：{'、'.join(uniq_leaks[:5])}")

    raw_nc = re.sub(r"<!--.*?-->", "", raw_svg, flags=re.S)
    used_ids = set(re.findall(r"(?:url\(\s*['\"]?#|href\s*=\s*['\"]#)([A-Za-z0-9_.:-]+)", raw_nc))
    unused_defs = [i for i in dict.fromkeys(defs_ids) if i not in used_ids]

    non_rot = [b for b in boxes if not b["is_rot"]]
    overflows = [b["text"] for b in non_rot if vw > 0 and vh > 0 and (b["x1"] < vx - 12 or b["x2"] > vx + vw + 12 or b["y1"] < vy - 12 or b["y2"] > vy + vh + 12)]
    overlaps = []
    for idx, b1 in enumerate(non_rot):
        a1 = (b1["x2"] - b1["x1"]) * (b1["y2"] - b1["y1"])
        for b2 in non_rot[idx + 1:]:
            ix = min(b1["x2"], b2["x2"]) - max(b1["x1"], b2["x1"])
            iy = min(b1["y2"], b2["y2"]) - max(b1["y1"], b2["y1"])
            if ix <= 0 or iy <= 0:
                continue
            min_a = min(a1, (b2["x2"] - b2["x1"]) * (b2["y2"] - b2["y1"]))
            if min_a > 0 and (ix * iy) / min_a > 0.25:
                overlaps.append((b1["text"], b2["text"], round((ix * iy) / min_a, 2)))
    geom_out = errors if strict else warnings
    if overflows:
        geom_out.append(f"SVG {path.name} 有 {len(overflows)} 处文字超出画布（>12px）：{'；'.join(overflows[:3])}")
    if overlaps:
        geom_out.append(f"SVG {path.name} 有 {len(overlaps)} 处文字重叠（>25%）：{'；'.join(f'{a} ↔ {b}' for a, b, _ in overlaps[:3])}")
    if unused_defs:
        geom_out.append(f"SVG {path.name} 有 {len(unused_defs)} 处未引用的 <defs> 定义：{'、'.join(unused_defs[:5])}")
    return errors, warnings, {
        "file": path.name, "viewBox": [vx, vy, vw, vh] if vw > 0 and vh > 0 else None,
        "texts": len(boxes), "leaks": uniq_leaks[:5], "overflows": len(overflows),
        "overlaps": len(overlaps), "overlap_samples": [f"{a} ↔ {b}" for a, b, _ in overlaps[:5]],
        "unused_defs": unused_defs, "joined_text": " ".join(b["text"] for b in boxes),
    }


def check_operator_files(ops, first=1, media_root=None, audio_root=None, base_dir=None):
    """Verify every media/audio file listed in operator checklists exists on disk."""
    errors, missing, unique_paths, checked = [], [], set(), 0
    for idx, op in enumerate(ops):
        uid = f"U-{idx + first:02}"
        m_media, m_audio = MEDIA_ROOT_RE.search(op), AUDIO_ROOT_RE.search(op)
        u_media = Path(media_root) if media_root else (Path(m_media.group(1).strip()) if m_media else base_dir)
        u_audio = Path(audio_root) if audio_root else (Path(m_audio.group(1).strip()) if m_audio else u_media)
        for _, name, rest in SLOTS.findall(op):
            if not (m := SLOT_PATH.search(rest) or re.search(r"([^\s(（]+?\.(?:png|jpe?g|webp|mp3|wav|m4a|mp4|mov))(?=\s|$|\(|（)", rest, re.I)):
                continue
            rel_path = Path(m.group(1).strip().replace("\\", "/"))
            root = u_audio if rel_path.suffix.lower() in (".mp3", ".wav", ".m4a") else u_media
            full = rel_path if rel_path.is_absolute() else ((root / rel_path) if root else rel_path)
            checked += 1
            unique_paths.add(str(full))
            if not full.is_file():
                missing.append(f"{uid} @{name} -> {full}")
                errors.append(f"{uid} 缺失参考文件 @{name} -> {full}")
    return errors, {"checked": checked, "unique": len(unique_paths), "missing": missing}


def audit_sapi(videos, first=1, *, pace="normal"):
    """Invoke sibling speech_probe.ps1 on every spoken fragment inside timed steps."""
    pace = "fast" if pace == "fast" else "normal"
    entries, step_groups, errors, warnings = [], [], [], []
    for ui, vid in enumerate(videos):
        uid, shots = f"U-{ui + first:02}", list(SHOT.finditer(vid))
        for si, m in enumerate(shots, 1):
            sid, shot_win = f"{uid}-S{si:02}", float(Decimal(m.group(2)) - Decimal(m.group(1)))
            body = vid[m.end():shots[si].start() if si < len(shots) else len(vid)].split("\n风格：")[0]
            act = dict(_extract_shot_fields(body)).get("动作", "")
            if not (all_frags := re.findall(r"\{([^{}\n]+)\}", act) if act else []):
                continue
            matched = []
            for sm in STEP_RE.finditer(act):
                win, grp = float(Decimal(sm.group(3)) - Decimal(sm.group(2))), []
                for dm in re.finditer(r"\{([^{}\n]+)\}", sm.group(4)):
                    grp.append(len(entries))
                    entries.append((sid, sm.group(1), win, dm.group(1)))
                    matched.append((sm.start(4) + dm.start(), sm.start(4) + dm.end()))
                if len(grp) > 1:
                    step_groups.append((sid, sm.group(1), win, grp))
            if len(matched) != len(all_frags):
                warnings.append(f"{sid} 有 {len(all_frags) - len(matched)} 处对白未归入编号计时步窗，按整镜时长估算 SAPI")
                for dm in re.finditer(r"\{([^{}\n]+)\}", act):
                    if not any(s <= dm.start() and dm.end() <= e for s, e in matched):
                        entries.append((sid, "", shot_win, dm.group(1)))
    if not entries:
        return [], warnings, {"spans": 0, "overruns": 0, "tight": 0, "min_margin": None, "pace": pace, "details": []}
    try:
        probe_items = [{"text": e[3], "pace": pace} if pace == "fast" else e[3] for e in entries]
        res = run_speech_probe(probe_items)
    except (OSError, subprocess.SubprocessError, RuntimeError, ValueError) as exc:
        return [f"SAPI 测量失败：{exc}"], warnings, {"spans": len(entries), "pace": pace, "error": str(exc)}

    details, margins, counters = [], [], [0, 0]  # [overruns, tight]

    def _record_margin(tag, active, win, *, multi=False):
        status, m_dec = classify_sapi_margin(Decimal(str(win)), Decimal(str(active)), pace=pace)
        margin = round(float(m_dec), 3)
        margins.append(margin)
        prefix, act_lbl = ("同步多句合并 SAPI ", "合计 active") if multi else ("SAPI ", "active")
        if status == "overrun":
            counters[0] += 1
            errors.append(f"{tag} {prefix}{'超窗' if multi else '净发声超窗'}（{act_lbl}={active:.3f}s > 步窗={win:.2f}s，margin={margin:+.3f}s）")
        elif status == "tight_02":
            counters[1] += 1
            warnings.append(f"{tag} {prefix}{'余量' if multi else '表演余量'}不足 0.2s（{act_lbl}={active:.3f}s，步窗={win:.2f}s，margin={margin:+.3f}s）")
        elif status == "fast" and not multi:
            warnings.append(f"{tag} 启用 fast 快语速（Rate=2 active={active:.3f}s，步窗={win:.2f}s，margin={margin:+.3f}s），实片请重点复核口型与咬字清晰度（软提示）")
        elif status == "tight_soft" and not multi:
            warnings.append(f"{tag} SAPI 净声余量偏紧（active={active:.3f}s，步窗={win:.2f}s，margin={margin:+.3f}s）（软提示）")
        return margin

    for (sid, step_sym, win, frag), row in zip(entries, res):
        tag = f"{sid}{step_sym}"
        if row.get("status") == "unmeasured" or row.get("active") is None:
            reason = row.get("reason", "unmeasured")
            warnings.append(f"{tag} SAPI 未实测（{reason}），请人工或按语速复核：{frag[:20]}")
            details.append(dict(shot=sid, step=step_sym, window=round(win, 3), active=None, raw=0.0, margin=None, pace=pace, status="unmeasured", reason=reason, text=frag))
        else:
            active, raw = float(row["active"]), float(row["raw"])
            margin = _record_margin(tag, active, win)
            details.append(dict(shot=sid, step=step_sym, window=round(win, 3), active=active, raw=raw, margin=margin, pace=pace, status="ok", text=frag))
    for sid, step_sym, win, indices in step_groups:
        if all(details[i]["active"] is not None for i in indices):
            _record_margin(f"{sid}{step_sym}", round(sum(details[i]["active"] for i in indices), 3), win, multi=True)
    return errors, warnings, {"spans": len(details), "overruns": counters[0], "tight": counters[1], "min_margin": min(margins, default=None), "pace": pace, "details": details}


_SD26_HDR_KEYS = ("[视觉锁定]", "[多镜头时间轴]", "[单镜时间轴]", "[全局声场与防脏字]")
_SD26_REF_LINE_RE = re.compile(
    r"(?:^[ \t]*|[；;][ \t]*)(?:[-*•][ \t]*)?@(图片|视频|音频|Image|Video|Audio)(\d+)[ \t]*[—–\-:：][ \t]*(.+?)"
    r"(?=[ \t]*[；;][ \t]*@(?:图片|视频|音频|Image|Video|Audio)\d+[ \t]*[—–\-:：]|[ \t]*$)",
    re.M,
)
_SD26_EXT_MAP_RE = re.compile(
    r"@(图片|视频|音频|Image|Video|Audio)(\d+)\s*(?:←|<-|:|：|\|)\s*`?([^\s`|()（）]+\.(?:png|jpe?g|webp|mp4|mov|mp3|wav|m4a))`?",
    re.I,
)
_SD26_SIZE_RE = re.compile(r"(大特写|大远景|中全景|中近景|特写|微距|远景|全景|中景|近景)")
_SD26_LENS_RE = re.compile(r"(\d+(?:\.\d+)?mm(?:\s*[FT]/?\d+(?:\.\d+)?)?)")
_SD26_HANDOFF_RE = re.compile(r"(?:`|\*{0,2})\[下单元继承末态\](?:`|\*{0,2})(?:（[^）\n]*）)?(?:[：:]\s*|\s+)(.+)")
_SD26_SHOT_LINE_RE = re.compile(rf"{SD26_SHOT_RE.pattern}(.*)$", re.M)
_SD26_PHASE_LINE_RE = re.compile(rf"{SD26_PHASE_RE.pattern}(.*)$", re.M)
_SD26_KIND_META = {
    "图片": (0, "image", "图"), "Image": (0, "image", "图"),
    "视频": (1, "video", "视"), "Video": (1, "video", "视"),
    "音频": (2, "audio", "音"), "Audio": (2, "audio", "音"),
}
_SD26_CHAR_DESC_RE = re.compile(
    r"^(?:锁定|绑定)?([\u4e00-\u9fff]{2,4}?)(?:面部|造型|外形|外貌|形象|服装|衣着|微哑|低沉|清亮|低哑|温润|沙哑|音色|声线|的|，|。)"
)
_SD26_SPEAKER_RE = re.compile(
    r"([\u4e00-\u9fff]{2,4})(?:[^\n，。；]{0,16}?)(?:说道|回应|低声道|冷声道|问道|答道|开口|轻声道|喊道|接话|呢喃|低语|冷笑道|反问)"
)
_SD26_NON_SPEAKERS = {"双唇", "自然", "同步", "开合", "镜头", "前景", "后景", "声音", "对白", "语种", "声线", "基线", "画面"}


def _sd26_extract_section(blk, header):
    stop = r"(?=^\[[^\]\n]+\][ \t]*$|^本视频为单一连续长镜头|^This video is a single continuous|\Z)" if header == "[视觉锁定]" else r"(?=^\[[^\]\n]+\][ \t]*$|\Z)"
    m = re.search(rf"^{re.escape(header)}[ \t]*\n(.*?){stop}", blk, re.M | re.S)
    return m.group(1).strip() if m else ""


def _parse_sd26_refs(blk, ext_files, uid, assets):
    ref_sec = _sd26_extract_section(blk, "[参考主权声明]")
    ref_items, seen_tags = [], set()
    for k_tok, num_s, desc in _SD26_REF_LINE_RE.findall(ref_sec):
        tag = f"@{k_tok}{num_s}"
        if tag not in seen_tags:
            seen_tags.add(tag)
            ref_items.append((_SD26_KIND_META[k_tok][0], int(num_s), k_tok, num_s, tag, desc.strip()))
    for k_tok, num_s in SD26_REF_RE.findall(blk):
        tag = f"@{k_tok}{num_s}"
        if tag not in seen_tags:
            seen_tags.add(tag)
            ref_items.append((_SD26_KIND_META[k_tok][0], int(num_s), k_tok, num_s, tag, f"{tag} 全模态参考"))
    ref_items.sort(key=lambda x: (x[0], x[1]))

    active_names, upload_rows, known_chars = [], [], []
    for _, num_i, k_tok, num_s, tag, desc in ref_items:
        _, kind, cn = _SD26_KIND_META[k_tok]
        fn = ext_files.get((k_tok, num_s), "")
        if (m_ch := _SD26_CHAR_DESC_RE.match(desc)) and m_ch.group(1) not in known_chars:
            known_chars.append(m_ch.group(1))
        short = re.split(r"[，。；、—–\s]", re.sub(r"^(?:锁定|绑定|仅参考(?:镜头\s*\d+\s*中)?)", "", desc).strip())[0][:14] or f"{cn}{num_i}"
        if fn:
            anm = Path(fn).stem
        else:
            reused = next(
                (k for k, v in assets.items()
                 if v.get("kind") == kind and not v.get("file")
                 and (v.get("lock") == desc or k == short or k.endswith(f" · {short}"))),
                None,
            )
            anm = reused or short
            if anm in assets and assets[anm].get("kind") != kind:
                anm = f"{cn}{num_i} · {short}"
            if anm in assets and assets[anm].get("lock") != desc and not reused:
                anm = f"{uid} {cn}{num_i} · {short}"
        assets.setdefault(anm, {"kind": kind, "role": f"{cn}{num_i} {tag}", "lock": desc, **({"file": fn} if fn else {})})
        active_names.append(anm)
        upload_rows.append((f"{cn}{num_i}", tag, fn, desc))
    return active_names, upload_rows, known_chars


def _parse_sd26_shots(blk, uid, active_names, known_chars, beats, beat_seq):
    tl_multi, tl_single = _sd26_extract_section(blk, "[多镜头时间轴]"), _sd26_extract_section(blk, "[单镜时间轴]")
    raw_shots = []
    if tl_multi:
        s_ms = list(_SD26_SHOT_LINE_RE.finditer(tl_multi))
        for si, sm in enumerate(s_ms):
            s_end = s_ms[si + 1].start() if si + 1 < len(s_ms) else len(tl_multi)
            raw_shots.append((Decimal(sm.group(1)), Decimal(sm.group(2)), sm.group(4).strip(), tl_multi[sm.end():s_end].strip()))
    elif tl_single and (p_ms := list(_SD26_PHASE_LINE_RE.finditer(tl_single))):
        if len(p_ms) == 1:
            raw_shots.append((Decimal(p_ms[0].group(1)), Decimal(p_ms[0].group(2)), p_ms[0].group(3).strip(), tl_single[p_ms[0].end():].strip()))
        else:
            phase_lines = []
            for pi, pm in enumerate(p_ms):
                p_end = p_ms[pi + 1].start() if pi + 1 < len(p_ms) else len(tl_single)
                seg_txt = (pm.group(3).strip() + "\n" + tl_single[pm.end():p_end].strip()).strip()
                phase_lines.append(f"[{pm.group(1)}-{pm.group(2)}s] {seg_txt}" if seg_txt else f"[{pm.group(1)}-{pm.group(2)}s]")
            raw_shots.append((Decimal(p_ms[0].group(1)), Decimal(p_ms[-1].group(2)), "", "\n".join(phase_lines)))
    else:
        raw_shots.append((Decimal(0), Decimal(4), "", blk))

    shot_rows, end_t = [], Decimal(0)
    for si, (st_t, sp_t, hdr_tail, body) in enumerate(raw_shots, 1):
        end_t = max(end_t, sp_t)
        meta_txt = re.sub(r"^[（(]|[）)][:：]?$|[:：]$", "", hdr_tail).strip()
        first_ln = body.splitlines()[0] if (len(raw_shots) == 1 and body) else ""
        sz_m = _SD26_SIZE_RE.search(meta_txt) or _SD26_SIZE_RE.search(first_ln)
        ln_m = _SD26_LENS_RE.search(meta_txt) or _SD26_LENS_RE.search(first_ln)
        sz = sz_m.group(1) if sz_m else ("单镜" if len(raw_shots) == 1 else "多镜")
        lens = ln_m.group(1) if ln_m else ""
        cut_m = re.search(r"^(?:末态与切点|切点|末态)[：:]\s*(.+)$", body, re.M)
        cut_txt = cut_m.group(1).strip() if cut_m else ""
        prose = re.sub(r"^(?:末态与切点|切点|末态)[：:].*$", "", body, flags=re.M).strip()
        steps = []
        for seg in (p.strip() for p in re.split(r"\n+", prose) if p.strip()):
            d_ms = list(re.finditer(r"\{([^{}\n]+)\}", seg))
            if not d_ms:
                steps.append({"until": sp_t - st_t, "action": seg})
                continue
            cursor = 0
            for dm in d_ms:
                beat_seq += 1
                bid, line_txt, pre_seg = f"D{beat_seq:02d}", dm.group(1).strip(), seg[cursor:dm.start()].strip()
                hit_chars = [(pre_seg.rfind(ch), ch) for ch in known_chars if ch in pre_seg]
                spk = max(hit_chars)[1] if hit_chars else ""
                if not spk and (m_sp := list(_SD26_SPEAKER_RE.finditer(pre_seg))) and m_sp[-1].group(1) not in _SD26_NON_SPEAKERS:
                    spk = m_sp[-1].group(1)
                beats.append({"id": bid, "scene": uid, "quote": line_txt, "speaker": spk, "line": line_txt})
                steps.append({"until": sp_t - st_t, "action": f"{pre_seg}{{speech}}", "speech": [bid, line_txt]})
                cursor = dm.end()
            if tail_seg := seg[cursor:].strip().lstrip("，,。；; "):
                steps.append({"until": sp_t - st_t, "action": tail_seg})
        shot_rows.append({
            "id": f"{uid}-S{si:02d}", "start": st_t, "stop": sp_t,
            "shot": {
                "seconds": sp_t - st_t, "size": sz, "lens": lens, "angle": meta_txt,
                "composition": "", "move": "", "focus": "", "light": "",
                "cut": cut_txt, "visible": active_names,
                "steps": steps or [{"until": sp_t - st_t, "action": prose or "—"}],
                "owns": [], "continues": [], "in": {}, "out": {}, "axis": "", "reason": "", "purpose": "",
            },
        })
    return shot_rows, end_t, beat_seq


def _parse_sd26_units(source_text, *, title=None, ratio=None, svg_paths=(), svg_dirs=()):
    """Parse Seedance 2.6 Omni Reference Markdown into shotlist.render_html()-compatible (plan, results, report)."""
    m_title = re.search(r"^#\s+(.+)$", source_text, re.M)
    doc_title = (title or (m_title.group(1).strip() if m_title else "") or "Seedance 2.6 全模态参考工单").strip()
    matches = [m for m in FENCE.finditer(source_text) if any(h in m.group(1) for h in _SD26_HDR_KEYS)]
    if not matches:
        raise ValueError("未找到 Seedance 2.6 全模态参考提示词代码块，无法生成离线 HTML 工单")

    svg_pool, _ = collect_svg_files(svg_paths=svg_paths, svg_dirs=svg_dirs)

    def _match_svg(uid):
        pat = re.compile(rf"(?<![a-z0-9])(?:{re.escape(uid.lower())}|{re.escape(uid.replace('-', '').lower())})(?![0-9])")
        for fp in svg_pool:
            if pat.search(fp.stem.lower()):
                return str(fp.resolve())
        return str(svg_pool[0].resolve()) if (len(matches) == 1 and len(svg_pool) == 1) else None

    assets, scenes, beats, results = {}, {}, [], []
    detected_ratio, no_music_all, total_shots, total_sec, beat_seq = ratio, True, 0, Decimal(0), 0
    for idx, m in enumerate(matches, 1):
        blk = m.group(1)
        prev_end = matches[idx - 2].end() if idx > 1 else 0
        next_start = matches[idx].start() if idx < len(matches) else len(source_text)
        pre_txt, post_txt = source_text[prev_end:m.start()], source_text[m.end():next_start]

        hdrs = re.findall(r"^#{2,3}\s+(.+)$", pre_txt, re.M)
        raw_hdr = hdrs[-1].strip() if hdrs else ""
        bold_hdrs = re.findall(r"^\*\*([^\n*]+示范[^\n*]*)\*\*[：:]?[ \t]*$", pre_txt, re.M)
        uid = m_u.group(1) if (m_u := re.search(r"\b(U-\d{2,})\b", raw_hdr)) else f"U-{idx:02d}"
        title_src = bold_hdrs[-1].strip() if (bold_hdrs and not re.search(r"\bU-\d{2,}\b", raw_hdr)) else raw_hdr
        where = re.sub(r"（[^）]*）|\([^)]*\)", "", re.sub(r"\bU-\d{2,}\b", "", title_src)).strip(" ·—-：:") or f"{uid} 全模态参考单元"
        if not detected_ratio:
            non_empty = [ln.strip() for ln in blk.splitlines() if ln.strip()]
            if non_empty and (mf := FOOTER.fullmatch(non_empty[-1])):
                detected_ratio = mf.group(2)
            elif mr := re.search(r"\b(21:9|16:9|9:16|4:3|3:4|1:1)\b", raw_hdr):
                detected_ratio = mr.group(1)

        ext_files = {(k_tok, num_s): fn.strip() for k_tok, num_s, fn in _SD26_EXT_MAP_RE.findall(pre_txt)}
        m_ho = _SD26_HANDOFF_RE.search(re.split(r"^#{2,3}\s+", post_txt, maxsplit=1, flags=re.M)[0])
        handoff_note = m_ho.group(1).strip() if m_ho else ""

        vis_lock = _sd26_extract_section(blk, "[视觉锁定]")
        aud_global = _sd26_extract_section(blk, "[全局声场与防脏字]")
        if aud_global and not NO_MUSIC_RE.search(aud_global):
            no_music_all = False

        active_names, upload_rows, known_chars = _parse_sd26_refs(blk, ext_files, uid, assets)
        shot_rows, end_t, beat_seq = _parse_sd26_shots(blk, uid, active_names, known_chars, beats, beat_seq)
        total_shots, total_sec = total_shots + len(shot_rows), total_sec + end_t

        m_ov = re.search(r"^\s*>?\s*(?:\*{0,2}剧情概述\*{0,2})[：:]\s*(.+)$", pre_txt, re.M)
        ov_txt = m_ov.group(1).strip() if m_ov else (vis_lock.split("。", 1)[0] + "。" if vis_lock else where)
        scenes[uid] = {"where": where, "look": vis_lock}
        unit_obj = {
            "id": uid, "scene": uid, "seconds": end_t, "plot_overview": ov_txt,
            **({"audio_global": aud_global} if aud_global else {}),
            **({"handoff_note": handoff_note} if handoff_note else {}),
            **({"blocking_svg": matched_svg} if (matched_svg := _match_svg(uid)) else {}),
        }
        results.append({"unit": unit_obj, "shots": shot_rows, "video": blk, "ref_meta": {"active_names": active_names, "upload_rows": upload_rows}})

    plan = {
        "title": doc_title, "model": "Seedance 2.6", "ratio": detected_ratio or "16:9",
        "fps": "24fps", "no_music": no_music_all, "ref_syntax": "at",
        "scenes": scenes, "assets": assets, "voices": {}, "beats": beats,
    }
    return plan, results, {"shots": total_shots, "seconds": total_sec}


def render_sd26_html(source_text, *, title=None, ratio=None, asset_dirs=(), svg_paths=(), svg_dirs=()):
    """Render a self-contained offline HTML workorder for Seedance 2.6 Markdown reusing shotlist.render_html() verbatim."""
    scripts_dir = str(Path(__file__).resolve().parent)
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    if "sd20_lint" not in sys.modules:
        sys.modules["sd20_lint"] = sys.modules[__name__]
    import shotlist as _sl

    plan, results, report = _parse_sd26_units(source_text, title=title, ratio=ratio, svg_paths=svg_paths, svg_dirs=svg_dirs)
    return _sl.render_html(plan, results, report, asset_dirs=asset_dirs, svg_dirs=svg_dirs)


def _run_svg_checks(paths, *, plan=None, md_text=None, strict_svg=False):
    errors, review, checks = [], [], []
    for path in paths:
        s_err, s_warn, s_info = audit_svg(path, strict=strict_svg)
        if plan is not None or md_text is not None:
            s_err.extend(cross_check_svg(s_info, plan=plan, md_text=md_text, warnings_out=s_warn))
        s_info.pop("joined_text", None)
        errors.extend(s_err)
        review.extend(s_warn)
        checks.append(s_info)
    return errors, review, checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("markdown", nargs="?", type=Path)
    parser.add_argument("--mode", choices=("sd20", "sd26"), default="sd20", help="audit dialect: sd20 (default) or sd26 (Omni Reference)")
    parser.add_argument("--variant", choices=("flagship", "flash"), default="flagship", help="Seedance 2.6 model variant caps for --mode sd26")
    for opt in ("script", "html", "html-out", "frozen", "profile", "plan", "media-root", "audio-root"):
        parser.add_argument("--" + opt, type=Path)
    parser.add_argument("--thumb-dir", type=Path, action="append", default=[], help="embed compressed local thumbnails into --html-out")
    parser.add_argument("--svg-dir", type=Path, action="append", default=[], help="resolve unit blocking SVGs for --html-out")
    parser.add_argument("--title", default=None, help="custom page title for --mode sd26 --html-out")
    parser.add_argument("--svg", action="extend", nargs="+", type=Path)
    parser.add_argument("--first", type=int, default=1, help="first unit of an excerpt")
    parser.add_argument("--speech-norm", action="append", default=[], metavar="SRC=DST", help="normalize spoken-digit pair when matching --script")
    for flag in ("check-files", "sapi", "object-only", "allow-music", "loose", "force", "montage-order", "strict-svg"):
        parser.add_argument("--" + flag, action="store_true")
    parser.add_argument("--pace", choices=("normal", "fast"), default=None, help="speech pace for --sapi (default: profile.pace or normal)")
    parser.add_argument("--medium", choices=VALID_MEDIUMS, default=None)
    parser.add_argument("--ratio", default=None)
    parser.add_argument("--fps", default=None)
    args = parser.parse_args()

    def read_opt(path):
        return read(path) if path else None

    plan_obj = json.loads(read(args.plan)) if args.plan else None
    md_text, src_md, cli_norm = None, None, ()
    if args.html_out and (args.mode != "sd26" or args.markdown is None):
        parser.error("--html-out 仅用于 --mode sd26 且需提供 Seedance 2.6 Markdown 源稿（Seedance 2.0 请使用 scripts/shotlist.py --html-out）")
    if args.markdown is None:
        if not args.svg:
            parser.error("需要提供 markdown 文件或 --svg 路径")
        result = {"errors": [], "review": []}
    else:
        try:
            cli_norm = parse_speech_norm(args.speech_norm, strict=True)
        except ValueError as exc:
            parser.error(str(exc))
        script_txt, html_txt = read_opt(args.script), read_opt(args.html)
        if args.mode == "sd26":
            src_md = read(args.markdown)
            is_html_in = args.markdown.suffix.lower() in (".html", ".htm")
            if is_html_in:
                _, html_blks = html_parity_check(None, src_md)
                md_text = "\n\n".join(f"```text\n{b}\n```" for b in html_blks) if html_blks else None
            else:
                md_text = src_md
            result = audit_sd26(
                src_md, is_html=is_html_in,
                script=script_txt, page=html_txt, variant=args.variant, speech_norm=cli_norm,
                montage_order=args.montage_order,
            )
            ignored = [f"--{k.replace('_', '-')}" for k in ("sapi", "check_files", "profile", "frozen", "pace", "object_only", "allow_music", "loose", "medium", "fps") if getattr(args, k)]
            if ignored:
                result["review"].append(f"--mode sd26 未执行仅限 SD2.0 的参数：{'、'.join(ignored)}（已忽略）")
        else:
            profile = json.loads(read(args.profile)) if args.profile else {}
            md_text = read(args.markdown)
            result = audit(
                md_text, script_txt, html_txt,
                profile.get("pairs", []), read_opt(args.frozen), args.first,
                ratio=args.ratio or profile.get("ratio", "9:16"),
                fps=args.fps if args.fps is not None else profile.get("fps", "24fps"),
                no_music=False if args.allow_music else profile.get("no_music", True),
                speech_norm=parse_speech_norm(profile.get("speech_norm")) + cli_norm,
                medium=args.medium or profile.get("medium", "photoreal"),
                object_only=args.object_only or bool(profile.get("object_only", False)),
                max_seconds=profile.get("max_seconds", 15), max_chars=profile.get("max_chars", 5000),
                max_slots=tuple(profile.get("max_slots", (9, 3, 3))), max_total_slots=profile.get("max_total_slots", 12),
                strict_style=(not args.loose) and bool(profile.get("strict_style", True)),
                montage_order=args.montage_order,
            )
            unit_pairs = _extract_unit_pairs(FENCE.findall(md_text)) or []
            if args.check_files:
                f_err, result["files"] = check_operator_files(
                    [p[0] for p in unit_pairs], first=args.first,
                    media_root=args.media_root, audio_root=args.audio_root, base_dir=args.markdown.resolve().parent,
                )
                result["errors"].extend(f_err)
            if args.sapi:
                sp_err, sp_warn, result["sapi"] = audit_sapi(
                    [p[1] for p in unit_pairs], first=args.first,
                    pace=args.pace or profile.get("pace") or (plan_obj or {}).get("pace") or "normal",
                )
                result["errors"].extend(sp_err)
                result["review"].extend(sp_warn)

    if args.svg:
        s_err, s_warn, result["svg_checks"] = _run_svg_checks(args.svg, plan=plan_obj, md_text=md_text, strict_svg=args.strict_svg)
        result["errors"].extend(s_err)
        result["review"].extend(s_warn)

    if args.mode == "sd26" and args.html_out:
        if args.markdown.suffix.lower() in (".html", ".htm"):
            result["errors"].append("--html-out 需要以 Seedance 2.6 Markdown 源稿作为输入")
        elif args.html_out.exists() and not args.force:
            result["errors"].append(f"拒绝覆盖已有 HTML 文件（请加 --force）：{args.html_out}")
        elif not result["errors"]:
            scan_dirs = [d for d in (args.media_root, args.audio_root, *(args.thumb_dir or ())) if d]
            page = render_sd26_html(
                src_md, title=args.title, ratio=args.ratio,
                asset_dirs=scan_dirs, svg_paths=args.svg or (), svg_dirs=args.svg_dir or (),
            )
            recheck = audit_sd26(src_md, page=page, variant=args.variant, speech_norm=cli_norm, montage_order=args.montage_order)
            if recheck["errors"]:
                result["errors"].extend(recheck["errors"])
            else:
                args.html_out.parent.mkdir(parents=True, exist_ok=True)
                args.html_out.write_text(page, encoding="utf-8")
                result["html_out"] = str(args.html_out)
    if args.mode == "sd26":
        unexecuted = {"sapi", "check_files", "profile", "frozen", "object_only", "allow_music", "loose", "medium", "fps", "first", "pace"}
        if not args.html_out:
            unexecuted |= {"ratio", "media_root", "audio_root", "title", "thumb_dir", "svg_dir"}
    else:
        unexecuted = {"variant", "title", "thumb_dir", "svg_dir", "html_out"}
        if not args.sapi:
            unexecuted.add("pace")
        if not args.check_files:
            unexecuted |= {"media_root", "audio_root"}
    if not args.svg:
        unexecuted.add("strict_svg")
    result["checked"] = [k for k, v in vars(args).items() if v and k not in unexecuted]
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(result["errors"]))


if __name__ == "__main__":
    sys.exit(main())
