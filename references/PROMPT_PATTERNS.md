# Prompt Patterns (Timed Seedance 2.0)

Authoritative specification for **timed Seedance 2.0** multi-shot and one-shot prompts (paired with [STYLE_BLOCK.md](STYLE_BLOCK.md) and [SHOTLIST.md](../templates/SHOTLIST.md)). Platform-neutral (`neutral`) syntax differences are summarized in [SKILL.md](../SKILL.md) and [SHOTLIST.md](../templates/SHOTLIST.md); Seedance 2.6 uses [SEEDANCE_26_PRODUCTION_SPEC.md](SEEDANCE_26_PRODUCTION_SPEC.md).

- **Platform hard limits**: `4–15s`, `9:16` / `16:9` / `21:9` (`2.39:1` maps to `21:9`), up to `9 images + 3 videos + 3 audios` **with combined total `≤12` files** (audio requires image or video input). Bind handles strictly to uploaded files.
- **Skill structural conventions**: `@文件名去后缀` top declarations, `⚠️` section anchors, 4-field per-shot layout, 10-field style tail, `<时长>秒。<画幅>。` footer, and `≤5,000` chars lint budget (official guidance favors concise phrasing to avoid dilution).

---

## 1. Seven-Part Structural Order

1. **Handle declarations** (`@文件名去后缀`, matching Operator Upload Checklist order)
2. **Format mode** (`多机位剪辑（multi-shot）。` or `单镜头（one-shot，无剪辑）。`)
3. **Spatial layout & shot count** (`⚠️空间布局（...）：` + `⚠️本视频严格只有N个镜头，镜间清晰硬切。`)
4. **Timed per-shot blocks** (`[0-2.4s] 镜头1`, `[2.4-6.0s] 镜头2`, ...)
5. **Locked 10-field style block** (`风格：` → `技术与物理：`，含独立 `表演：` 与项目底盘继承，per [STYLE_BLOCK.md](STYLE_BLOCK.md))
6. **Ambient & audio tail** (`[环境活动：...。]音频：...。音乐：...。画面纯净，无字幕、水印与乱码。`)
7. **Closing footer** (`<时长>秒。<画幅>。`)

> **No plot synopses inside copyable prompts**: Never prepend `剧情概述：` to the copyable block (previewing late-unit shifts triggers temporal bleed); keep synopses in human-facing HTML headers.

---

## 2. Handle Declarations (Single-Point Static Lock)

Declare active refs at top using exact `@stem` (keep file paths, crop/panel notes, and asset IDs strictly in the separate Operator Upload Checklist):

- **Characters**: Rely on the image for age/build/ethnicity/gender; state hairstyle, facial marks, head-to-toe wardrobe, and opening dynamic state (wet hair, coat removed, ring hand, held prop). **Do not repeat unchanged wardrobe in every shot** — restate only on state change or framing-critical close-ups. In text-only proposals, invent zero `@` slots and weave concise appearance into `⚠️空间布局` + Shot 1.
- **Scenes**: Anchor architectural shell, materials, and key permanent fixtures; leave framing to per-shot `机位：` and character blocking to `⚠️空间布局`.
- **Props & multi-angle pairing**: State scale (`掌心大小`), exact visible text, finish, and **ownership** (`归[角色名]持有`) when multiple characters share frame. Merge appearance + scale refs onto one line (`@外观图 @比例图 (道具名) — 同属唯一一件实物...`); describe the complete physical object positively without mentioning grids.
- **Audio voices**: `@音色句柄 (角色名音色) — 绑定[角色名]，仅参考音色与共鸣，不复述原音频台词，排除原底噪。`
- **Pose references** (if used): state clearly that the handle supplies body posture only.

---

## 3. Spatial Layout & Shot Count

Establish the physical stage once before Shot 1 per [SPATIAL_BLOCKING.md](SPATIAL_BLOCKING.md) (**~150–260 chars**; choose from 4 morphologies: single space / multi-space isolation / compact stationary / continuous path). Focus purely on visible landmarks, character positions/facing, human-scale cues (`齐胯高`/`隔一臂宽`/`两三步远`), and cross-shot paths; leave lighting to `背景与光影：` and tail `灯光：`.

```text
⚠️空间布局（以主视角面向[核心实景舞台]为统一舞台）：
- 舞台格局：[核心物体相对位置、人体尺度高度与永久建筑地标]。
- 站位与静物：[在场人物位置、朝向、彼此间距与核心静物归属]。
- **动线与构图边界**：[关键移动起止点与收束范围，按剧情景别自然界定]。
⚠️本视频严格只有N个镜头，镜间清晰硬切。
```

---

## 4. Per-Shot Blocks & Field Craft

Contiguous timestamps from `0` to unit duration; four core fields (`机位`、`摄影机运动`、`背景与光影`、`动作`), plus optional `⚠️⚠️⚠️微表演细节：` when a readable close/medium-close performance adds micro-channel nuance beyond `动作：` (`neutral` uses clean `微表演细节：` without `⚠️`):

```text
[0-3.2s] 镜头1
机位：50mm标准定焦，F2.0，架于长桌外侧微俯拍双人中景；角色甲居画左面向画右，角色乙居画右面向画左，下缘带出长桌与文件。
摄影机运动：平稳缓推，构图收紧至桌面与角色甲双眸，焦点由文件夹顺抬至角色甲双眼。
背景与光影：冷暗窗光斜掠深木护墙与百叶窗，桌面暖黄台灯照亮摊开纸面，在角色甲眼底映出一点微暖眼神光。
动作：①0至0.8秒角色甲右手食指轻推文件夹滑停桌心 <纸页轻滑木面声>；②0.8至2.9秒角色甲（参考音色）语气克制沉稳：{Exact scripted line.}，桌对面角色乙双唇闭合静听；③2.9至3.2秒角色甲停目望向角色乙，呼吸微停半拍静待回应。
⚠️话音落定，硬切镜头2。

[3.2-6.5s] 镜头2
机位：85mm长焦，F1.8，守同侧轴线架于角色甲右肩外侧齐眼过肩拍角色乙近景；前景画左轻带角色甲极窄深色肩缘，角色乙居画中偏右面向画左。
摄影机运动：固定机位，焦点稳落在角色乙抬眼迎视的双眸与唇线上。
背景与光影：冷暗室内压低半张侧颊层次，后方深灰墙面沉入柔暗焦外孤立焦点中的角色乙，台灯微暖在眼底凝出细腻眼神光。
动作：①3.2至4.0秒角色乙垂眸轻顿半拍，随即抬眸直迎对手；②4.0至6.1秒角色乙（参考音色）语气冷淡回敬：{Exact response line.}；③6.1至6.5秒稳稳停目注视对手。
⚠️⚠️⚠️微表演细节：
- 角色乙：抬眼瞬间呼吸微沉、下眼睑轻收；吐出关键词后唇线平直、胸腔呼吸沉稳压场，尾拍缓眨一次。
```

### Field Responsibilities

- **`机位：`（光学 + 实景机位 + 静态方位）**：实拍/3D 标焦距与光圈（定焦、变焦、变形宽银幕、移轴、鱼眼均可；2D/厚涂写景别与分层透视）；狭小空间核验焦段真实画幅（[CINEMATOGRAPHY_AND_LIGHTING.md §一](CINEMATOGRAPHY_AND_LIGHTING.md)）；以实景地标定机位（不用罗盘词）；集中交代主体裁切、画面方位、朝向与前景窄肩缘，规则 A/B、短边构图与越轴动机遵循 [SPATIAL_BLOCKING.md §2](SPATIAL_BLOCKING.md)。景后环境氛围归 `背景与光影：`；近景直接写实拍取景范围，不反提框外杂物。
- **`摄影机运动：`（主导运镜 / 分相运镜 + 焦点）**：短镜明确主导运镜（允许固定机位配光学变焦）；8–15s `one-shot` 可按时序顺接 2–3 相清晰运动（绑定 `①/②/③`），避免同拍并发多向冲突。以可见构图起止幅与视差表达位移，详见 [CINEMATOGRAPHY_AND_LIGHTING.md](CINEMATOGRAPHY_AND_LIGHTING.md)。
- **`背景与光影：`（光向与空间氛围）**：直写本镜**核心光源方向、受光主体表面与空间层次**（屏光、折光、湿面反光、倒影等）；仅当焦外剥离承担明确叙事孤立功能时自然点出，**不每镜机械以“极浅/浅/中深景深下…”开句**。遇反打主光换侧或镜内移动光源时如实写受光面变化（[ACTION_PHYSICS_AND_TRANSITIONS.md](ACTION_PHYSICS_AND_TRANSITIONS.md)）。
- **`动作：`（时序步 + 实景行动 + 按需瞬时音效）**：编号连续步（`①0至1.2秒...`，单步物理动作宜 `≥0.8s`），按「触发→反应→落点」写可演行为、逐字对白 `{...}` 与确有声画价值的瞬时音效 `<...>`（静默镜直接省略音效）。**静动分层**：静态站位归 `机位：`，`动作：` 写面向实景目标的可见行动与自身左右，仅中途进出画或镜内转向写动态屏幕方向矢（如 `自画左横劈入画`）。
- **独立微表演块**：守“单镜信息唯一归属”——`动作：` 管主要肢体位移、道具操作、发声与可见大表情，独立块仅补焦内可读面孔尚未写过的微通道增量。Seedance 2.0 块头为 `⚠️⚠️⚠️微表演细节：`（`neutral` 无 `⚠️` 用 `微表演细节：`），同镜多人共用唯一块头按登记角色简称一人一行写 `- 角色简称：触发，反应。`；落位判断、`inline` 顺时融演与省略边界见 [ACTING_CRAFT.md](ACTING_CRAFT.md) 与 [SHOTLIST.md](../templates/SHOTLIST.md)。

`one-shot` 单元保留唯一 `[0-Xs] 镜头1`、无切点行，`机位：` 写起止幅演进，`摄影机运动：` 按 `①/②/③` 分相衔接。

---

## 5. Dialogue Engineering (4 Minimal Rules)

默认省去独立顶栏 `⚠️对白规则：`，语种写入尾段 `音频：` 即可：

1. **逐字闭合与口播数字**：`{...}` 内保留原词原标点（含情绪短句与 `—`/`——` 截断句）。SD2.0 严格模式禁 `{...}` 内阿拉伯数字以防口型错读，含数字台词按语种转写读音字并用计划顶层 `speech_norm` 或 CLI `--speech-norm 90=九十` 对齐原稿（`neutral` 原生支持数字）。
2. **可演发声窗**：按 [ACTING_CRAFT.md §五](ACTING_CRAFT.md) 核对情感语速；支持打断、抢话与 `≤1.2s` 重叠（`0.5–1.2s` 实片复核双人口型清晰度），各发声者口型绑定各自发声窗。
3. **唯一说话人与声画分工**：写明画内/画外说话人及唯一音色（`（参考音色）` 或单一定锚物理声线）；瞬时音效入 `<...>`，持续声场归尾段 `音频：`。
4. **高危口型镜就地闭唇 + L-cut / J-cut 声桥**：双脸同框近景单人发言或画外声覆盖清晰人脸时，就地标明听者 `双唇闭合静听`（远景/背影/明确单人画内发声无需套贴）；用 L-cut / J-cut 打破机械乒乓剪辑：
   ```text
   [0-2.4s] 镜头1 ... 动作：①0至2.4秒角色甲（参考音色）冷静开口：{你以为他会替你}
   ⚠️话音未落切听者反应（L-cut 声桥），硬切镜头2。
   [2.4-5.2s] 镜头2（角色乙近景）... 动作：①2.4至4.0秒画外角色甲（参考音色）续说：{守住这个秘密？}，画内角色乙双唇闭合静听；②4.0至5.2秒角色乙抬眸迎向对手。
   ```

---

## 6. 实拍连续性执行护栏

1. **跨单元自洽与单元内自然续接**：遵循全平台通用连续性与静动分层法则（[SHOTLIST.md §三](../templates/SHOTLIST.md)）：各独立片段首镜自洽复写开场站位、姿态、道具与情绪状态，同单元内相邻镜头（镜头 2+）按剧情与剪辑动机自然续接前镜余势；`sd20_lint.py` 与 `shotlist.py` 均硬阻断跨单元相对指代。
2. **资产挂载 1:1 隔离与脱衣长戏**：跨场无关主体保持 1:1 隔离；脱外套长戏受原图牵引时，优先换无外套变体图，无变体图则正向锚定肩领与内搭袖型。
3. **防空间反转与实盘协同**：规避“前景大面积后脑背影 + 深景移焦”，改用前侧 3/4 错深或仅带极窄肩缘；开写前核对实盘场景原图的家具左右与灯具状态，密集屏幕字留干净平面交 `POST`。
