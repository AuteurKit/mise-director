#!/usr/bin/env python3
"""Deterministic linter for Mise Director Phase 2 character asset prompts (Track A & Track B)."""
# SPDX-License-Identifier: MIT
# Provenance: mise-director v1.3.0 | Author: AuteurKit | Source: https://github.com/AuteurKit/mise-director

from __future__ import annotations

__author__ = "AuteurKit"
__version__ = "1.3.0"
__license__ = "MIT"
__source__ = "https://github.com/AuteurKit/mise-director"

import argparse
import json
import re
import sys
from pathlib import Path

I = re.IGNORECASE
ZH_SKIN_LOCK_CANONICAL = "哑光皮肤质感，皮肤通透"
ZH_SKIN_OK_RE = re.compile(
    r"哑光皮肤质感[^。\n]{0,16}皮肤通透|自然哑光真实肤质|皮肤细腻光洁"
    r"|自然(?:真实)?肤质|真实(?:细腻)?毛孔|细(?:微|腻)皮纹|(?:皮肤|肤色)[^，。\n]{0,12}(?:柔和)?(?:镜面)?高光|柔和(?:镜面)?高光滚落"
)
EN_SKIN_OK_RE = re.compile(
    r"\b(?:matte\s+skin|natural\s+skin(?:\s+texture)?|realistic\s+skin|authentic\s+skin|subtle\s+(?:skin\s+)?pores)\b", I
)
PHOTOREAL_SKIN_LEAK_RE = re.compile(r"哑光皮肤质感|(?<![禁无非])毛孔|subtle\s+pores", I)
NEGATED_SKIN_LEAK_RE = re.compile(
    r"(?:严?禁(?:止)?|无(?:可见)?|非|避免|不含|没有|拒绝|排除)[^，。；;\n]{0,10}(?:哑光皮肤质感|真实?毛孔|毛孔|subtle\s+pores)", I
)
NEGATED_CINEMATIC_RE = re.compile(r"(?:严?禁(?:止)?|无|非|不要|避免|拒绝|去除|摒弃|排除)[^，。；;\n]{0,10}电影感", I)
NEG_HDR_RE = re.compile(r"^(?:[-*•]\s*)?(?:负面清单|禁止项|避免|NEGATIVE|AVOID)\b", I)
NEG_STOP_RE = re.compile(
    r"^(?:#+|核心视觉设定|四格逐格构图|统一影棚呈现|统一平面呈现|统一呈现|参考图指认|格\s*[1-4]|PANEL\s*[1-4]|CORE\s+DESIGN|CORE\s+VISUAL\s+SPECIFICATION|STUDIO\s+SETUP|STUDIO\s+PRESENTATION)\b", I
)
CG_TERM = r"3D\s*渲染|渲染|3D\s*render|Octane|Unreal\s+Engine|V-Ray|游戏引擎|超写实|hyperrealistic"
CG_TRIGGER_RE = re.compile(CG_TERM, I)
NEGATED_CG_RE = re.compile(
    rf"(?:严?禁(?:止)?|无|非|零|拒绝|排除|避免|不含|没有)[^，。；;\n]*?(?:{CG_TERM})"
    r"|\b(?:no|not|without|avoid|never|non-?)\s*(?:any\s+)?(?:3D\s*render(?:ing)?|render(?:ing)?|Octane|Unreal\s+Engine|V-Ray|hyperrealistic)\b", I
)
SKIP_FENCE_RE = re.compile(
    r"^(?:TRACK_A_HANDOVER|character_lock_|scene_lock_|prop_lock_|PROJECT_CULTURE_PROFILE|PROJECT_VISUAL_STYLE_PROFILE|CAST_DIFFERENTIATION_MATRIX)"
)
SPECULAR_EN_RE = re.compile(
    r"no\s+gloss|specular\s+rolloff|soft\s+specular|(?:healthy|natural)[^,.\n]{0,18}specular", I
)
BULLET_RE = re.compile(r"^(?:[-*•·]|\d+[.)、])\s*")

COMMON_META_ERRORS = (
    (r"TRACK_A_HANDOVER|CAST_DIFFERENTIATION_MATRIX|固定设计特征|本图可变项|Plate\s+[AB]|策略[①②③]|A级维护|B级旧化",
     "contains internal workflow meta-labels."),
    (r"【\s*若(?:必须|需要|选|改)[^】]{0,60}替换为|（\s*默认[^）]{0,40}改用[^）]{0,40}）|\[\s*默认[：:]|（\s*若需[^）]{0,30}改为",
     "contains unresolved conditional/replacement instructions; keep branch notes outside the prompt."),
)
COMMON_BUZZWORD_ERRORS = (
    (r"高级感|氛围感|史诗感|极具美感|绝世容颜|倾国倾城|ultra\s+detailed|hyper\s+detailed|insanely\s+detailed|\b8k\b|\bmasterpiece\b",
     "contains banned vague cliché/buzzword adjectives (e.g. 高级感/氛围感/ultra detailed/8K)."),
)
TRACK_A_ERRORS = (
    (r"2\s*[×xX]\s*2|四视图|四宫格|FACE\s+FRONT|FACE\s+SIDE|BODY\s+FRONT|PANEL\s*1|格\s*1（左上",
     "Track A contains 2x2 / four-view panel terminology."),
    (r"负面清单|禁止项|NEGATIVE\s*:|AVOID\s*:", "Track A must not include an AVOID / NEGATIVE block."),
)
TRACK_A_MISSING = {
    True: (
        (r"3\s*[:：]\s*4|1\s*[:：]\s*1|9\s*[:：]\s*16|2\s*[:：]\s*3", "Track A (ZH) omits explicit aspect ratio (default 3:4 recommended)."),
        (r"脸|颧|下颌|下巴|眉|眼|鼻|唇", "Track A (ZH) lacks concrete facial bone/feature anchors."),
        (r"领|袖|扣|织|呢|棉|麻|羊毛|针织|皮革|缝|滚边|褶|叠|衬|甲|袍|布|外套|大衣|西装|衬衫|连衣裙|夹克|风衣",
         "Track A (ZH) lacks concrete garment construction/fabric anchors."),
        (r"发缝|发际|短发|长发|卷发|直发|盘发|低髻|发髻|马尾|编发|寸头|碎发|齐肩|波浪|背头|刘海|光头|头巾|脏辫|贴头辫|麻花辫|辫子|爆炸头|丸子头|自然卷|贴头卷|发尾|发型",
         "Track A (ZH) lacks concrete hair structure/grooming cues."),
    ),
    False: (
        (r"3\s*:\s*4|1\s*:\s*1|9\s*:\s*16|2\s*:\s*3", "Track A (EN) omits explicit aspect ratio (default 3:4 recommended)."),
        (r"\b(?:cheekbone|jaw|chin|brow|nose|lip|forehead)\b", "Track A (EN) lacks concrete facial bone/feature anchors."),
        (r"\b(?:collar|lapel|seam|stitch|weave|knit|wool|cotton|linen|leather|button|clasp|drape|armor|cloak)\b",
         "Track A (EN) lacks concrete garment construction/fabric anchors."),
        (r"\b(?:hair|parting|ponytail|bun|braids?|buzzcut|bald|bangs|curls|waves|locks|locs|coils?|dreadlocks?|afro|fade|cornrows?|twists?|headscarf)\b",
         "Track A (EN) lacks concrete hair structure/grooming cues."),
    ),
}
TRACK_B_FORBIDDEN = (
    (r"(?:侧面|正侧|profile)[^。\n.;]{0,24}(?:75|80|85|90)\s*°|(?:75|80|85|90)\s*°[^。\n.;]{0,16}(?:近正侧|正侧|侧面|profile)",
     "Track B Panel 2 must not hardcode numeric profile degrees (e.g. 80°–90°)."),
    (r"鞋底基准线|鞋底大致齐平|鞋底齐平|aligned\s+sole\s+baseline|sole\s+baseline.*align",
     "Track B contains deprecated sole-baseline alignment constraint ('鞋底基准线齐平 / aligned sole baseline')."),
    (r"身高比例变化|跨格改变身高|height\s+change|no\s+height\s+or\s+proportion",
     "Track B contains deprecated ambiguous height-change constraint ('身高比例变化 / height change')."),
    (r"为填满画格拉长躯干或四肢|解剖比例失调|躯干或四肢拉长|distorted\s+anatomy|elongated\s+torso\s+or\s+limbs|no\s+stretched\s+torso",
     "Track B re-introduces removed redundant anatomy/stretch negative wording."),
)
TRACK_B_LOCALE = {
    True: dict(
        lang="ZH", panel="Panel", miss_lbl="panel", p_pat=r"格\s*{idx}(?!\d)|PANEL\s*{idx}\b",
        hands=r"空手|手空|空着双手|无握持(?:任何)?(?:物|道具|器)|双手[^。\n]{0,10}(?:空|无握持|未握持|无手持)",
        crop=(r"(?:齐颈|颈部|下巴下方|锁骨上方|颈下|肩颈以下|领口以下)[^。\n]{0,16}(?:裁切|截断|切起|起幅|立姿|站姿|全身)|(?:齐颈|颈部)裁切",
              r"完全出框|画框(?:上方)?(?:之)?外|移出画[面外]|画面(?:上方)?(?:之)?外|不出镜|不入画|不含(?:人物)?头脸|无(?:人物)?头脸"),
        scale=(r"等比缩放|完整缩放|保持真实(?:身材|身形|躯干与四肢)?比例|按(?:真实|统一|原)(?:身材|身形|比例)[^。\n]{0,6}缩放|(?:统一|原始)比例",
               r"留白|边距|空边|余白|呼吸空间"),
        indep=r"显示大小各自独立|独立等比|各自独立缩放|比例各自独立",
        full_leak=r"颈部裁切|格3出现头脸", stiff=r"标准正侧面", stiff_alt="放松自然正侧面",
    ),
    False: dict(
        lang="EN", panel="PANEL", miss_lbl="PANEL", p_pat=r"PANEL\s*{idx}\b",
        hands=r"empty\s+hands|hands\s+(?:free|empty)|holding\s+nothing",
        crop=(r"cropped\s+at\s+the\s+neck|cut\s+below\s+the\s+chin|neck[- ]cropped|from\s+(?:the\s+)?neck\s+down",
              r"out\s+of\s+frame|outside\s+the\s+frame|excluded\s+from\s+frame"),
        scale=(r"uniformly\s+scaled|preserve\s+true\s+proportions|proportional\s+scale", r"margins?|breathing\s+space"),
        indep=r"independent\s+display\s+scale|independently\s+scaled",
        full_leak=r"cropped\s+at\s+the\s+neck|head\s+or\s+face\s+in\s+panel\s*3",
        stiff=r"clean\s+profile\s+view", stiff_alt="natural relaxed side profile",
    ),
}
TRACK_B_PAIR_WARNINGS = (
    (r"皮甲|铠甲|油布|黑铁|泥炭褐|深棕.*(?:革|牛皮)|深色重工|dark\s+layered|oiled\s+leather|waxed\s+canvas",
     r"无辅光|NO\s+fill\s+light",
     "Track B pairs dark/heavy layered wardrobe with zero fill light; consider restrained shadow-side fill to preserve dark structural readability."),
    (r"(?:腰带|背带|铁环|胯)[^。\n]{0,18}(?:挂|佩|扣|悬)", r"(?<!手持)无道具",
     "Track B combines belt/harness-mounted worn rig with bare '无道具'; clarify '无手持道具' to avoid erasing worn occupational gear."),
)
DUPLICATE_POS_NEG_PAIRS = (
    (r"无手持道具|no\s+hand-?held\s+props", r"手持道具|hand-?held\s+props", "手持道具 / hand-held props"),
    (r"无环境溢色|no\s+ambient\s+color\s+spill", r"环境溢色|ambient\s+color\s+spill", "环境溢色 / ambient color spill"),
    (r"无戏剧(?:化)?轮廓光|no\s+dramatic\s+rim\s+light", r"戏剧(?:化)?轮廓光|dramatic\s+rim\s+light", "戏剧轮廓光 / dramatic rim light"),
    (r"绝不镜像|不镜像互换", r"镜像错位|mirrored", "左右镜像 / mirrored"),
)
STYLE_NEG_CONFLICTS = {
    "2d": {"插画", "illustration", "anime", "二次元", "2d"},
    "painterly": {"插画", "illustration", "厚涂", "概念插画"},
    "stylized3d": {"cg", "3d渲染", "3drender"},
    "stylized": {"cg", "插画", "3d渲染", "illustration", "3drender", "anime", "二次元"},
}
BARE_HEAD_TOKENS = {"head", "face", "heads", "faces", "head and face", "头", "头部", "脸", "人脸", "头脸", "禁止头脸", "无头脸"}
BLANKET_TEXT_TOKENS = {"text", "文字", "任何文字", "all text", "no text"}


def is_zh(text: str) -> bool:
    return len(re.findall(r"[\u4e00-\u9fff]", text)) >= len(re.findall(r"[A-Za-z]", text)) * 0.25


def _has(pat: str, text: str, flags: int = I) -> bool:
    return bool(re.search(pat, text, flags))


def _check_rules(text: str, rules, out: list[str], *, expect: bool = False, prefix: str = "") -> None:
    out.extend(f"{prefix}{msg}" for pat, msg in rules if _has(pat, text) != expect)


def _extract_negative_tokens(text: str) -> tuple[str, list[str]]:
    collected, in_neg, need_bullet = [], False, False
    for raw in text.splitlines():
        ln = raw.strip()
        if ln and NEG_HDR_RE.match(ln):
            parts = re.split(r"[:：]", ln, maxsplit=1)
            payload = parts[1].strip() if len(parts) > 1 else ""
            if payload:
                collected.append(payload)
            in_neg, need_bullet = True, bool(payload)
        elif in_neg:
            if not ln or NEG_STOP_RE.match(ln) or (need_bullet and not BULLET_RE.match(ln)):
                in_neg = False
            elif item := BULLET_RE.sub("", ln).strip():
                collected.append(item)
    neg_line = "，".join(collected)
    tokens = [tok for raw in re.split(r"[,，、;；]+", neg_line) if (tok := raw.strip().strip("。.!！?？").strip().lower())]
    return neg_line, tokens


def _check_common(track: str, cleaned: str, pos_body: str, zh: bool, style: str,
                  errors: list[str], warnings: list[str]) -> None:
    _check_rules(cleaned, COMMON_META_ERRORS, errors, prefix=f"{track} ")
    _check_rules(pos_body, COMMON_BUZZWORD_ERRORS, errors, prefix=f"{track} ")
    if _has(r"电影感", NEGATED_CINEMATIC_RE.sub("", pos_body)):
        warnings.append(f"{track} positive body uses vague buzzword '电影感'; describe concrete camera/lighting/film stock qualities instead.")
    if style == "photoreal":
        if zh and not ZH_SKIN_OK_RE.search(cleaned):
            warnings.append(
                f"{track} (ZH photoreal) missing locked skin phrase: {ZH_SKIN_LOCK_CANONICAL}（深肤色可用「皮肤柔和镜面高光」或「皮肤镜面高光」）"
            )
        if not zh:
            if not (EN_SKIN_OK_RE.search(cleaned) or SPECULAR_EN_RE.search(cleaned)):
                warnings.append(f"{track} (EN photoreal) missing 'matte skin' or natural skin texture anchor.")
            if not SPECULAR_EN_RE.search(cleaned):
                warnings.append(f"{track} (EN photoreal) missing specular rolloff / no-gloss control.")
        if CG_TRIGGER_RE.search(NEGATED_CG_RE.sub("", pos_body)):
            warnings.append(f"{track} (photoreal) positive body contains CG/render trigger term (e.g. 渲染/Octane/Unreal/超写实); use physical photography phrasing instead.")
    elif PHOTOREAL_SKIN_LEAK_RE.search(NEGATED_SKIN_LEAK_RE.sub("", pos_body)):
        warnings.append(f"{track} ({style}) positive body contains photoreal skin/pore phrasing; omit photoreal skin lock for non-photoreal mediums.")


def _strip_track_a_studio_tail(text: str) -> str:
    core = re.split(
        r"(?:中浅灰|浅灰|中灰|中深灰)无缝(?:棚|背景)|(?:纯色)?(?:极浅|浅)?(?:米白|浅?灰|米灰)无透视平底"
        r"|Seamless\s+(?:mid-light|light|mid-dark|mid)-gray\s+studio|flat\s+(?:light-gray|off-white|neutral)[^,.\n]*backdrop",
        text, maxsplit=1, flags=I,
    )[0]
    for pat in (
        r"3\s*[:：]\s*4\s*竖版(?:(?:单人|角色)定妆(?:艺术照|肖像|立绘)|写实定装全身照)[，,]?\s*平视(?:近正面|自然透视)[，,]?\s*"
        r"(?:取景从完整发顶到(?:上胸|膝下|鞋底)|从头顶到鞋底完整入画)[，,]?",
        r"3\s*[:：]\s*4\s+vertical\s+single-subject\s+(?:character\s+)?casting\s+(?:portrait|three-quarter|full-body)\s+"
        r"(?:photograph|study),?\s*eye-level\s+near-front\s+view\s+framed\s+from\s+full\s+(?:crown(?:\s+of\s+head)?|head)\s+"
        r"to\s+(?:upper\s+chest|below\s+knees|(?:shoe\s+)?soles),?",
    ):
        core = re.sub(pat, "", core, flags=I)
    return re.sub(r"\s+", " ", core).strip()


def _trigrams(text: str) -> set[str]:
    compact = re.sub(r"[\s，。、；：,.!?;:\"'“”‘’()（）\[\]【】\-—]+", "", text.lower())
    return {compact[i:i + 3] for i in range(len(compact) - 2)} if len(compact) >= 3 else ({compact} if compact else set())


def lint_track_a(text: str, style: str = "photoreal") -> tuple[list[str], list[str]]:
    if not (cleaned := text.strip()):
        return ["Track A prompt is empty."], []
    errors, warnings, zh = [], [], is_zh(cleaned)
    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
    if len(lines) > 1:
        errors.append(f"Track A must be a single paragraph (found {len(lines)} non-empty lines).")
    if any(re.match(r"^(?:[-*•]|\d+[.)、])\s*", ln) for ln in lines):
        errors.append("Track A must not contain bullet or numbered list items.")
    _check_rules(cleaned, TRACK_A_ERRORS, errors)
    _check_common("Track A", cleaned, cleaned, zh, style, errors, warnings)
    if zh:
        if _has(r"\b(?:PANEL|STUDIO\s+SETUP|OUTPUT\s+FORMAT|CRITICAL\s+PRESERVATION)\b", cleaned, 0):
            errors.append("Track A (ZH) mixes English template section headers.")
        if len(cleaned) < 120:
            warnings.append(f"Track A (ZH) is very short ({len(cleaned)} chars); verify bone structure and 4 costume anchors.")
    elif (words := len(re.findall(r"[A-Za-z0-9'-]+", cleaned))) < 65:
        warnings.append(f"Track A (EN) is very short ({words} words); verify bone structure and 4 costume anchors.")
    _check_rules(cleaned, TRACK_A_MISSING[zh], warnings, expect=True)
    return errors, warnings


def _extract_panel_section(text: str, idx: int) -> str:
    m = re.search(
        rf"(?im)^[ \t]*(?:[-*•]\s*)?(?:格\s*{idx}(?!\d)|PANEL\s*{idx}\b).*?(?=^[ \t]*(?:[-*•]\s*)?(?:格\s*[1-4](?!\d)|PANEL\s*[1-4]\b|统一(?:影棚|平面)?呈现|统一影棚|负面清单|禁止项|避免|(?:STUDIO\s+(?:PRESENTATION|SETUP)|NEGATIVE|AVOID)\b)|\Z)",
        text, re.S,
    )
    return m.group(0) if m else ""


def lint_track_b(text: str, expect_ref: bool = False, style: str = "photoreal",
                 layout: str = "headless") -> tuple[list[str], list[str]]:
    if not (cleaned := text.strip()):
        return ["Track B prompt is empty."], []
    errors, warnings, zh = [], [], is_zh(cleaned)
    loc = TRACK_B_LOCALE[zh]
    lang, p_word = loc["lang"], loc["panel"]
    if not _has(r"2\s*[×xX]\s*2", cleaned, 0):
        errors.append("Track B missing 2x2 grid specification.")
    errors.extend(
        f"Track B ({lang}) missing {loc['miss_lbl']} {idx} definition."
        for idx in ("1", "2", "3", "4") if not _has(loc["p_pat"].format(idx=idx), cleaned, 0 if zh else I)
    )
    p3_scope = _extract_panel_section(cleaned, 3) or cleaned
    p4_scope = _extract_panel_section(cleaned, 4) or cleaned
    for bad, out, msg in (
        (not _has(loc["hands"], p3_scope),
         errors, f"Track B ({lang}) {p_word} 3 must specify empty hands."),
        (layout == "headless" and not all(_has(p, p3_scope) for p in loc["crop"]), errors,
         f"Track B ({lang} headless) {p_word} 3 must specify neck crop with head and face completely out of frame."),
        (layout == "headless" and not all(_has(p, p3_scope) for p in loc["scale"]), errors,
         f"Track B ({lang} headless) {p_word} 3 must specify uniform scaling with flexible margins."),
        (layout == "headless" and not (_has(loc["indep"], p4_scope) or _has(loc["indep"], cleaned)), warnings,
         f"Track B ({lang} headless) {p_word} 4 should state independent display scale across Panels 3 and 4."),
        (layout != "headless" and _has(loc["full_leak"], cleaned), warnings,
         f"Track B ({lang} full layout) still mentions headless neck-crop; clean up conflicting cues."),
        (_has(loc["stiff"], cleaned), warnings,
         f"Track B ({lang}) {p_word} 2 uses stiff profile phrasing; prefer '{loc['stiff_alt']}'."),
        (expect_ref and not _has(r"图\s*1|Image\s*1|REFERENCE\s*:", cleaned), errors,
         "Track B in reference/handover mode must explicitly bind 图1 / REFERENCE at the top."),
        (not _has(r"3\s*[:：]\s*4|1\s*[:：]\s*1|9\s*[:：]\s*16", cleaned, 0), warnings,
         "Track B omits explicit aspect ratio (default 3:4 vertical recommended)."),
    ):
        if bad:
            out.append(msg)
    _check_rules(cleaned, TRACK_B_FORBIDDEN, errors)
    pos_body = re.split(r"(?im)^[ \t]*(?:[-*•]\s*)?(?:负面清单|NEGATIVE|禁止项|避免|AVOID)\b", cleaned, maxsplit=1)[0]
    _check_common("Track B", cleaned, pos_body, zh, style, errors, warnings)
    warnings.extend(msg for pa, pb, msg in TRACK_B_PAIR_WARNINGS if _has(pa, cleaned) and _has(pb, cleaned))
    neg_line, tokens = _extract_negative_tokens(cleaned)
    if neg_line:
        if layout == "headless" and (bare := [t for t in tokens if t in BARE_HEAD_TOKENS]):
            errors.append(f"Track B global negative list contains bare head/face token(s) {bare}, risking Panels 1/2/4.")
        if (conflict := STYLE_NEG_CONFLICTS.get(style)) and (bad_neg := [
            t for t in tokens if (nt := re.sub(r"\s+", "", t)) in conflict or any(c in nt for c in conflict if len(c) >= 2)
        ]):
            warnings.append(f"Track B in {style} mode still bans conflicting non-photoreal terms {bad_neg} in NEGATIVE; align negatives with project medium.")
        if _has(r"FACE\s+FRONT\s*[/|]\s*FACE\s+SIDE|角落极小号格标", cleaned) and (blanket := [t for t in tokens if t in BLANKET_TEXT_TOKENS]):
            errors.append(f"Track B requests corner panel labels but global negative list bans all text ({blanket}); use '多余文字 / extra text'.")
        warnings.extend(
            f"Track B duplicates exclusion in both positive body and NEGATIVE list ({lbl}); keep each exclusion once in NEGATIVE."
            for pp, np, lbl in DUPLICATE_POS_NEG_PAIRS if _has(pp, pos_body) and _has(np, neg_line)
        )
    return errors, warnings


def _lint_many(targets, prefix: str, fn) -> tuple[list[str], list[str]]:
    if len(targets) == 1 and prefix == "Block":
        return fn(targets[0])
    errors, warnings = [], []
    for idx, item in enumerate(targets, 1):
        e, w = fn(item)
        errors.extend(f"[{prefix} {idx}] {msg}" for msg in e)
        warnings.extend(f"[{prefix} {idx}] {msg}" for msg in w)
    return errors, warnings


def lint_batch_track_a(prompts, style: str = "photoreal") -> tuple[list[str], list[str]]:
    errors, warnings = _lint_many(prompts, "Char", lambda p: lint_track_a(p, style=style))
    cores = [_strip_track_a_studio_tail(p) for p in prompts]
    tris = [_trigrams(c) for c in cores]
    for i in range(len(cores)):
        for j in range(i + 1, len(cores)):
            if (union := tris[i] | tris[j]) and (sim := len(tris[i] & tris[j]) / len(union)) >= 0.42:
                warnings.append(f"Batch homogenization risk: Char {i + 1} vs Char {j + 1} core character/costume trigram overlap is {sim:.0%} (>=42%).")
    if len(cores) >= 3:
        lens = [len(c) for c in cores]
        ref_len = max(lens[0], sorted(lens)[len(lens) // 2])
        if ref_len > 0:
            for idx_c, clen in enumerate(lens, 1):
                if clen < ref_len * 0.55:
                    warnings.append(
                        f"Batch richness decay warning: Char {idx_c} core length ({clen}) is <55% of batch reference ({ref_len})."
                    )
    return errors, warnings


def extract_prompt_blocks(raw: str, mode: str | None = None) -> list[str]:
    tagged, generic, buf, fence_len, lang = [], [], [], 0, ""
    want_tag = "track_a" if mode in ("track_a", "batch") else "track_b" if mode == "track_b" else None
    for line in raw.splitlines():
        if not fence_len:
            if m := re.match(r"^[ \t]*(`{3,})([^\r\n]*)$", line):
                fence_len = len(m.group(1))
                lang = m.group(2).strip().lower()
                buf = []
        elif re.match(rf"^[ \t]*`{{{fence_len},}}[ \t]*$", line):
            body = "\n".join(buf).strip()
            if body and not SKIP_FENCE_RE.match(body):
                if want_tag and lang == want_tag:
                    tagged.append(body)
                elif lang in ("", "text", "txt"):
                    generic.append(body)
            fence_len, lang = 0, ""
        elif (want_tag and lang == want_tag) or lang in ("", "text", "txt"):
            buf.append(line)
    if tagged:
        return tagged
    if generic:
        return generic
    return [p.strip() for p in re.split(r"\n\s*---+\s*\n", raw) if p.strip()] or ([raw.strip()] if raw.strip() else [])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Lint Mise Director character asset prompts (Track A / Track B / Batch).")
    parser.add_argument("--mode", choices=("track_a", "track_b", "batch"), required=True)
    parser.add_argument("--ref", action="store_true", help="Require 图1 / REFERENCE binding in Track B mode.")
    parser.add_argument("--style", choices=("photoreal", "stylized3d", "2d", "painterly", "stylized"), default="photoreal")
    parser.add_argument("--layout", choices=("headless", "full"), default="headless")
    parser.add_argument("--json", action="store_true", help="Output JSON summary.")
    parser.add_argument("path", help="Input text/markdown file path, or '-' for stdin.")
    args = parser.parse_args(argv)
    raw = sys.stdin.read() if args.path == "-" else Path(args.path).read_text(encoding="utf-8-sig")
    blocks = extract_prompt_blocks(raw, mode=args.mode)
    if args.mode == "batch":
        errors, warnings = lint_batch_track_a(blocks or [raw], style=args.style)
    elif args.mode == "track_a":
        errors, warnings = _lint_many(blocks or [raw], "Block", lambda b: lint_track_a(b, style=args.style))
    else:
        errors, warnings = _lint_many(
            blocks or [raw], "Block", lambda b: lint_track_b(b, expect_ref=args.ref, style=args.style, layout=args.layout)
        )
    block_count = len(blocks) or 1
    if args.json:
        print(json.dumps({"ok": not errors, "blocks": block_count, "errors": errors, "warnings": warnings}, ensure_ascii=False, indent=2))
    else:
        print(f"[{'PASS' if not errors else 'FAIL'}] mode={args.mode} style={args.style} layout={args.layout} blocks={block_count} errors={len(errors)} warnings={len(warnings)}")
        for tag, items in (("ERROR:", errors), ("WARN: ", warnings)):
            for msg in items:
                print(f"  {tag} {msg}")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
