# Prompt Patterns — Timed Seedance 2.0

Authoritative specification for **timed Seedance 2.0** `multi-shot` and `one-shot` prompts (paired with [STYLE_BLOCK.md](STYLE_BLOCK.md) and [SHOTLIST.md](../templates/SHOTLIST.md)). Platform-neutral (`neutral`) syntax differences are summarized in [SKILL.md](../SKILL.md) and [SHOTLIST.md](../templates/SHOTLIST.md); Seedance 2.6 uses [SEEDANCE_26_PRODUCTION_SPEC.md](SEEDANCE_26_PRODUCTION_SPEC.md).

> **Specification vs. Output Language**: Normative prose and headings below are in English; all inline backticked Chinese literals (e.g., `机位：`, `⚠️空间布局`, `双唇闭合静听`) and `text` code blocks represent required target-output Chinese prompt syntax. Never leak English meta-labels or placeholders into copyable Chinese prompts.

- **Platform hard limits (official)**: `4–15s`, `9:16` / `16:9` / `21:9` (`2.39:1` maps to `21:9`), up to `9 images + 3 videos + 3 audios` **with combined total `≤12` files** (audio requires image or video input); platform parses uploaded media slots (`@图片1` / slot bindings).
- **Skill structural conventions (not platform syntax mandates)**: `@文件名去后缀` top declarations, `⚠️` section anchors, 4-field per-shot layout, 10-field style tail, `<时长>秒。<画幅>。` footer, and `≤5,000` chars lint budget (official guidance favors concise phrasing to avoid dilution; exploratory or single-shot clips may relax structure per [SKILL.md](../SKILL.md) Tier 1).

---

## 1. Seven-Part Structural Order

1. **Handle declarations**: `@文件名去后缀` lines matching Operator Upload Checklist order.
2. **Format mode**: `多机位剪辑（multi-shot）。` or `单镜头（one-shot，无剪辑）。`
3. **Spatial layout & shot count**: `⚠️空间布局（...）：` followed by `⚠️本视频严格只有N个镜头，镜间清晰硬切。` (or `⚠️本视频严格只有1个镜头。` for `one-shot`).
4. **Timed per-shot blocks**: `[0-2.4s] 镜头1`, `[2.4-6.0s] 镜头2`, etc.
5. **Locked visual style block** *(fields 1–7 of the 10-field tail)*: `风格：` → `技术与物理：`, including independent `表演：` and project-chassis inheritance per [STYLE_BLOCK.md](STYLE_BLOCK.md).
6. **Ambient & audio tail** *(fields 8–10 of the 10-field tail)*: `[环境活动：...。]音频：...。音乐：...。画面纯净，无字幕、水印与乱码。`
7. **Closing footer**: `<时长>秒。<画幅>。`

> **No plot synopses inside copyable prompts**: Never prepend `剧情概述：` to the copyable block (previewing late-unit shifts triggers temporal bleed); keep synopses strictly in human-facing HTML headers.

---

## 2. Handle Declarations (Single-Point Static Lock)

Declare active references at the top using exact `@stem` (keep file paths, crop/panel notes, and asset IDs strictly in the separate Operator Upload Checklist):

- **Characters**: Rely on the image for age, build, ethnicity, and gender; state hairstyle, facial marks, head-to-toe wardrobe, and opening dynamic state (wet hair, coat removed, ring hand, held prop). **Do not repeat unchanged wardrobe in every shot** — restate only on state change or framing-critical close-ups. In text-only proposals, invent zero `@` slots and weave concise appearance into `⚠️空间布局` + Shot 1.
- **Scenes**: Anchor architectural shell, materials, and key permanent fixtures; leave framing to per-shot `机位：` and character blocking to `⚠️空间布局`.
- **Props & Multi-Angle Pairing**: State scale (`掌心大小`), exact visible text, finish, and **ownership** (`归[角色名]持有`) when multiple characters share the frame. Merge appearance + scale refs onto one line (`@外观图 @比例图 (道具名) — 同属唯一一件实物...`); describe the complete physical object positively without mentioning grids.
- **Audio Voices**: `@音色句柄 (角色名音色) — 绑定[角色名]，仅参考音色与共鸣，不复述原音频台词，排除原底噪。`
- **Pose References** *(if used)*: State clearly that the handle supplies body posture only.

---

## 3. Spatial Layout & Shot Count

Establish the physical stage once before Shot 1 per [SPATIAL_BLOCKING.md](SPATIAL_BLOCKING.md) (**~150–260 chars**; choose from 4 morphologies: single space, multi-space isolation, compact stationary, or continuous path). Focus purely on visible landmarks, character positions/facing, human-scale cues (`齐胯高` / `隔一臂宽` / `两三步远`), and cross-shot paths; leave lighting to `背景与光影：` and tail `灯光：`.

```text
⚠️空间布局（以主视角面向[核心实景舞台]为统一舞台）：
- 舞台格局：[核心物体相对位置、人体尺度高度与永久建筑地标]。
- 站位与静物：[在场人物位置、朝向、彼此间距与核心静物归属]。
- 动线与构图边界：[关键移动起止点与收束范围，按剧情景别自然界定]。
⚠️本视频严格只有N个镜头，镜间清晰硬切。
```

---

## 4. Per-Shot Blocks & Field Responsibilities

Use contiguous timestamps from `0` to unit duration with four core fields (`机位：`, `摄影机运动：`, `背景与光影：`, `动作：`), plus optional `⚠️⚠️⚠️微表演细节：` when a readable close or medium-close performance adds micro-channel nuance beyond `动作：` (`neutral` uses clean `微表演细节：` without `⚠️`).

```text
[0-5.4s] 镜头1
机位：35mm广角，F4，架于自动贩卖机斜前方齐胸平拍双人中景；明亮采光走廊向画右深处延伸，宋岚居画左靠自动贩卖机面向画右取水，值班主任程牧立于画中偏右面向画左停步搭话，两人隔着两步走廊空隙保持距离。
摄影机运动：固定机位稳框，焦点覆盖宋岚按下的出货键与中景双人关系。
背景与光影：正午清澈天光穿过整排玻璃窗将浅灰地面与两人白大褂照得通透明朗，自动贩卖机灯箱在宋岚手背映出一点冷白光斑，走廊深处偶有虚焦脚步掠过。
动作：①0至0.8秒宋岚神色平静按下取水键，矿泉水瓶滚落取物槽 <塑料瓶落槽闷响>；②0.8至4.6秒程牧（参考音色）语气轻快自然地开口：{昨晚那张急诊单，科里帮你压下了。}，宋岚弯腰探手取瓶的动作丝毫未停；③4.6至5.4秒宋岚直起身拧开瓶盖半圈 <瓶盖轻拧脆响>，目光仍落在瓶口未抬眼。
⚠️拧开瓶盖声刚落，硬切镜头2。

[5.4-10.0s] 镜头2
机位：85mm长焦，F2.0，守同侧轴线架于程牧左肩外侧齐眼过肩拍宋岚紧致近景；前景画右极窄虚焦白大褂肩缘轻压画边，宋岚居画中偏右面向画右，视线紧逼前景肩缘形成右侧窄边压迫感，画左留出冷白空廊负空间。
摄影机运动：开场静稳半拍后沿滑轨极缓前推半步收紧至眉眼，焦点稳落在宋岚抬起的双眸。
背景与光影：清亮窗光从宋岚远侧侧后方勾出清晰发丝与侧颊亮边，近镜半颊在走廊立柱负补光下自然过渡出立体明暗，后景浅灰墙面柔化孤立主体。
动作：①5.4至6.4秒宋岚停下拧瓶盖的手，抬眼直锁程牧双眼；②6.4至8.6秒宋岚（参考音色）语调平淡干脆：{我没签过那张单子。}；③8.6至10.0秒她稳稳持瓶定目注视对手，走廊陷入片刻静默。
⚠️⚠️⚠️微表演细节：
- 宋岚：抬眼瞬间下颌极轻一收、胸腔静吸半拍稳住声线；说完后唇线平直不移视线，尾拍缓眨一次。
```

### 4.1 Field Responsibilities

- **`机位：` (Optics, Physical Camera Position & Static Framing)**: State focal length and aperture for live-action/3D (prime, zoom, anamorphic, tilt-shift, or fisheye; use shot size + layered hand-drawn perspective for 2D/painterly). Verify real focal coverage in tight spaces ([CINEMATOGRAPHY_AND_LIGHTING.md §一](CINEMATOGRAPHY_AND_LIGHTING.md)). Anchor camera placement with physical set landmarks (no compass terms), and centralize subject crop, screen side, initial facing, and narrow foreground shoulder edges per Rule A/B, short-siding, and motivated axis crosses ([SPATIAL_BLOCKING.md §2](SPATIAL_BLOCKING.md)). Defer background environment atmosphere to `背景与光影：`; describe tight framing positively by what enters frame without naming off-frame clutter.
- **`摄影机运动：` (Dominant / Phased Movement & Focus)**: Establish one dominant movement for short shots (static camera with optical zoom is permitted); for `8–15s` `one-shot` units, sequence 2–3 clear movement phases sequentially (bound to `①`/`②`/`③`) without concurrent conflicting vectors. Express camera displacement through visible start/end framing shifts and parallax ([CINEMATOGRAPHY_AND_LIGHTING.md](CINEMATOGRAPHY_AND_LIGHTING.md)).
- **`背景与光影：` (Key-Light Direction & Spatial Atmosphere)**: Lead directly with the shot's **primary light direction, lit subject surfaces, and spatial depth** (screen glow, refracted light, wet reflections, mirror/surface bounce). Mention bokeh separation only when it performs an explicit narrative isolation function — **do not mechanically open every shot with depth-of-field boilerplate** (e.g., `极浅/浅/中深景深下…`). When reverse angles flip the key-light side or an in-shot practical light moves, state the actual surface lighting shift ([ACTION_PHYSICS_AND_TRANSITIONS.md](ACTION_PHYSICS_AND_TRANSITIONS.md)).
- **`动作：` (Timed Steps, Observable Action & Selective SFX)**: Write contiguous numbered steps (`①0至1.2秒...`; aim for `≥0.8s` per physical action) structured as *trigger → response → landing*, embedding verbatim dialogue in `{...}` and motivated transient SFX in `<...>` (omit SFX on silent shots). **Static-vs-Dynamic Split**: keep static placement and initial facing in `机位：`; write visible actions aimed at physical set landmarks and anatomical left/right in `动作：`. For steady gazes, name the physical target or write `目光未移`; use directional screen vectors only according to actual motion amplitude for eye shifts, head/body turns, frame entries/exits, or off-screen sound/light cues, and never fabricate head turns or redundant motion merely to silence screen-side advisories ([SHOTLIST.md §三](../templates/SHOTLIST.md)).
- **Independent Micro-Acting Block (`⚠️⚠️⚠️微表演细节：` / `微表演细节：`)**: Enforce single-owner shot information — `动作：` owns primary body displacement, prop manipulation, speech delivery, and broad visible expressions; the independent block adds only micro-channel increments for in-focus readable faces not already stated in `动作：`. Use `⚠️⚠️⚠️微表演细节：` for Seedance 2.0 (`微表演细节：` without `⚠️` for `neutral`), sharing one header per shot with one bullet per registered character short name (`- 角色简称：触发，反应。`). Placement criteria, `inline` acting, and omission boundaries follow [ACTING_CRAFT.md](ACTING_CRAFT.md) and [SHOTLIST.md](../templates/SHOTLIST.md).
  - **Two-Path Lint Semantics (Medium-Shot Dialogue)**: In Shot 1 above (`双人中景`), omitting `⚠️⚠️⚠️微表演细节：` is valid when observable speaker/listener behavior is carried inline in `动作：`. Under `shotlist.py` compilation (`acting_shots` passed to `sd20_lint.audit_unit()`), this produces **0 errors and 0 warnings**. Under standalone `sd20_lint.py` (raw Markdown without `plan.json`, `acting_shots=None`), non-wide on-screen dialogue shots lacking `⚠️⚠️⚠️微表演细节：` emit a non-blocking human-review warning (`rc=0`) so the reviewer verifies speaker/listener acting is covered in `动作：` — retain as-is when inline medium-shot acting is intentional (wide shots `大远景` / `远景` / `全景` are exempt).

### 4.2 `one-shot` Variant

Keep a single `[0-Xs] 镜头1` block with no cut line; describe start-to-end framing evolution in `机位：` and sequence phased camera motion across `①`/`②`/`③` in `摄影机运动：`.

---

## 5. Dialogue Engineering (4 Minimal Rules)

Omit the standalone `⚠️对白规则：` header by default; declare spoken language inside the tail `音频：` field instead.

1. **Verbatim Closure & Spoken Digits**: Preserve exact screenplay wording and punctuation inside `{...}` (including short emotional lines and interrupted `—`/`——` dashes). Under strict Seedance 2.0 mode, avoid raw Arabic numerals inside `{...}` to prevent lip-sync misreads — transcribe numerals into spoken words in the target language and reconcile with the source script via top-level `speech_norm` or CLI `--speech-norm 90=九十` (`neutral` supports raw digits natively).
2. **Actable Delivery Windows**: Verify emotional speech rates per [ACTING_CRAFT.md §五](ACTING_CRAFT.md). Interruptions, turn-steals, and `≤1.2s` voice overlaps are supported (verify dual lip-sync clarity on generated footage for `0.5–1.2s` overlaps); bind each speaker's mouth movement strictly to their own speaking window.
3. **Single Speaker & Audio Split**: Identify the on-screen or off-screen speaker plus one consistent voice anchor (`（参考音色）` or one fixed physical voice descriptor). Place transient SFX in `<...>` and continuous ambience in the tail `音频：` field.
4. **Targeted Lip-Closure & L-cut / J-cut Sound Bridges**: Mark listeners `双唇闭合静听` only where lip-bleed risk is high (tight two-shots with one active speaker, or off-screen speech over a clear readable face; skip on wide shots, back views, or solo on-screen speech). Use L-cuts and J-cuts to break mechanical ping-pong coverage:
   - **L-cut (audio trails past the cut onto listener reaction)**:
     ```text
     [0-2.4s] 镜头1 ... 动作：①0至2.4秒程牧（参考音色）压声开口：{你以为科里会替你}
     ⚠️话音未落切听者反应（L-cut 声桥），硬切镜头2。
     [2.4-5.4s] 镜头2（宋岚近景）... 动作：①2.4至4.0秒画外程牧（参考音色）续说：{拦住那份问责？}，画内宋岚双唇闭合静听；②4.0至5.4秒宋岚拧紧瓶盖，抬眼迎向对手。
     ```
   - **J-cut (next shot's audio pre-laps before the visual cut)**:
     ```text
     [0-3.2s] 镜头1（走廊空镜 / 宋岚停步手部）... 动作：①0至1.2秒铁门外静寂无声；②1.2至3.2秒画外程牧（参考音色）声音先入：{那份记录，}
     ⚠️声音先入未落即切说话人（J-cut），硬切镜头2。
     [3.2-6.2s] 镜头2（程牧近景）... 动作：①3.2至4.8秒画内程牧续完后半句：{别往上报。}；②4.8至6.2秒他将折叠病历推过桌面并稳视对手。
     ```

---

## 6. Live-Action Continuity Guardrails

1. **Cross-Unit Self-Containment vs. Intra-Unit Flow**: Follow the universal continuity and static-vs-dynamic rules in [SHOTLIST.md §三](../templates/SHOTLIST.md). Shot 1 of every standalone unit must restate opening placement, posture, prop states, and emotional carry-over self-sufficiently; subsequent shots within the same unit (Shot 2+) flow naturally from the preceding shot's momentum. Both `sd20_lint.py` and `shotlist.py` hard-reject cross-unit relative references.
2. **1:1 Asset Isolation & Wardrobe-Removal Continuity**: Keep unrelated cross-scene subjects isolated 1:1. For extended scenes after removing outer coats where the source reference pulls the outer garment back, prefer an outer-layer-free variant reference; if unavailable, positively anchor the exposed shoulders, collar, and inner sleeves.
3. **Spatial Flip Prevention & Plate Alignment**: Avoid pairing a large foreground back-of-head silhouette with deep rack-focus; use a front-side 3/4 staggered depth angle or keep only a narrow foreground shoulder edge. Verify furniture left/right orientation and practical lamp states against approved scene plates before drafting, and leave clean blank surfaces for dense on-screen text delegated to `POST`.
