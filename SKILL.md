---
name: mise-director
description: |
  场度 · Mise（mise-director）——AI 影视导演技能（storyboard / shotlist / blocking / casting）。用于从剧本或创意构思推进导演阐述、人物定妆/3:4 四视图与场景道具锁卡、俯视 SVG 调度与 180° 轴线、分镜表、平台中立（neutral/HappyWan）或 Seedance 2.0/2.6 连续视频提示词、离线 HTML 工单，以及存量分镜复查与实片连续性返工（支持单任务直出）。不用于纯文学剧本/大纲编剧、独立世界观概念画集，或无分镜需求的单句泛用文生视频提示词。
license: MIT
metadata:
  author: AuteurKit
  version: "1.3.0"
  source: https://github.com/AuteurKit/mise-director
---

# 场度 · Mise（`mise-director`）— 从剧本到制片工单

按任务规模选择执行档位，只加载当前阶段所需文档：
- **轻量直出 / 局部修改**（单镜改稿、实片单轴返工、单段 15–45s 氛围或探索短片）：直入目标单元与对应 1–2 份参考文档，核对邻镜连续性后以自然电影语言或目标平台最简原生语法交付，免建 `plan.json`、SVG、离线 HTML 与跨集交接单。
- **标准单场分镜**（单场精准控权分镜，无多集资产库）：合并 Phase 0–2 为紧凑制片与风格锚点；多停点、窄空间或正反打调度时绘 SVG；经 `shotlist.py` 校验后输出分镜表与提示词，离线工单优先由 `shotlist.py --html-out` 单源直出（定制版式才加载 HTML 模板）。
- **完整剧集投产**（多场/多集、锁定配置或带实图/音色资产）：完整执行 Phase 0–4、资产锁卡、SVG 机检、首单元校准、脚本门禁、离线 HTML 与跨集末态交接。

---

## 协作节奏与确认边界

智能体以专业导演身份主动完成分析并拿出**一套主推创作方案**（仅剧本确实存在实质创作分歧时附 1 个对照备选），不将焦段、光圈、切点等导演工艺细节丢给用户选择；面向用户的交付不夹带空字段、内部编号或冗长自检。仅在以下高返工分叉点或硬红线处止步等待回复：

1. **跨全档位不可绕过红线（随时生效，不可靠“直接全出”跳过）**：
   - **平台与剧本事实**：请求未收录外部平台时提供二选一（`neutral` 母稿或切 2.0/2.6）并止步；剧本存在事实冲突、需删改对白原词/锁定时长，或实装超用户声明时长 `>5%` 时报批；修改**已批准**站位、核心道具或拆镜方案时（已绘 SVG 的先更新 SVG）再报批。
   - **物理依赖、止损与不越级**：需基于用户实图（`图1`）派生 Track B 四视图或场景/道具衍生卡时，交付母版词与交接卡后等待回传验收；资产同缺陷重出 1 次、实片同失败轴连修 2 次仍未改善时止损停笔给替代方案。分镜/提示词请求与“继续”仅顺延当前阶段，不自动升级为付费生图或视频生成。
2. **创作方向与前置定稿闸口（可由用户显式要求“直接全出”豁免）**：
   - **前置剧情定稿（条件触发）**：输入仅为一句话创意或叙事粗纲（缺可拍分场与台词）时，先交精简分场剧情与核心节拍梗概确认，锁定后再入导演流程（已有完整剧本、单段纯氛围短片或局部改稿不触发）。
   - **G1 · 立项与导演定调**（完整剧集投产必停；轻量直出/局部修改跳过；标准单场默认连续交付，仅画风介质或叙事基调高度模糊时条件触发）：合并 Phase 0 未定核心参数（仅列未说明的画幅/平台/介质/配乐）、Phase 1 主推导演阐述与 `PROJECT_VISUAL_STYLE_PROFILE`、及资产路线建议（先锁卡 vs 纯文字分镜），一轮确认后动工。
   - **G2 · 首单元冻结校准**（完整剧集投产必停；轻量/标准单场跳过）：交付 U-01 校准稿（空间复杂时同步附过机检的俯视 SVG）后**止步，未获确认前不展开 U-02 及后续单元**；获批冻结后保持 U-01 不变，按同一基准全量展开。
3. **修改闭环、豁免与防重复**：
   - 用户提出修改时仅回改最早受影响环节，明示“本次改动 / 其余保留”并再次确认，不推翻无关已定稿；部分确认或授权自主推进时直接续行。
   - 用户明言“直接全出 / 不用中途确认”或项目已锁定总控与既有设定时，跳过第 2 条对应闸口并在文首显式标明暂定假设（如默认 `neutral`、推荐画风），第 1 条红线仍不可绕过。已锁定的文化档案、视觉底盘、全局资产号与冻结单元向后续集数与局部返工自动继承，不重复询问。

---

## 任务按需路由表

| 任务场景 | 分阶段必读（先创作后编译） | 专属按需加读 | 校验链（细则见下方三平台表） |
| :--- | :--- | :--- | :--- |
| **平台中立分镜（`neutral` · 默认）** | 档 1 按需直出免建 `plan.json`；**Phase 1** 读 [DRAMATURGY](references/DRAMATURGY_MONTAGE_LAW.md)；**Phase 3/4** 读 [SHOTLIST](templates/SHOTLIST.md) | 启 10 字段严检（`require_style: true` / `--profile` / 档 3）读 [STYLE_BLOCK](references/STYLE_BLOCK.md)；余按下方通用池加载 | `shotlist.py` 单源编译与 `--html-out` |
| **Seedance 2.0 定时分镜** | **Phase 1** 读 [DRAMATURGY](references/DRAMATURGY_MONTAGE_LAW.md)；**Phase 3/4** 读 [PROMPT_PATTERNS](references/PROMPT_PATTERNS.md)、[SHOTLIST](templates/SHOTLIST.md)、[STYLE_BLOCK](references/STYLE_BLOCK.md) | 按下方通用池加载 | `shotlist.py` + `sd20_lint.py` 双校验 |
| **Seedance 2.6 全模态参考分镜** | **Phase 1** 读 [DRAMATURGY](references/DRAMATURGY_MONTAGE_LAW.md)；**Phase 3/4** 读 [SEEDANCE_26_SPEC](references/SEEDANCE_26_PRODUCTION_SPEC.md)（档 3 另读 [SHOTLIST](templates/SHOTLIST.md)） | `[视觉锁定]` 底盘按需读 [STYLE_BLOCK](references/STYLE_BLOCK.md)；余按下方通用池加载 | 档 3 先 `shotlist.py` 验节拍；全档跑 `sd20_lint.py --mode sd26 --html-out` 与 `--script` |
| **存量复核与实片返工** | [FINAL_QUALITY_GATE](references/FINAL_QUALITY_GATE.md)、[VIDEO_CONTINUITY](references/VIDEO_CONTINUITY_FIXES_CHECKLIST.md) | [HELL_GRIND](references/HELL_GRIND_ADAPTATION.md)、[VERTICAL_WORKFLOW](references/VERTICAL_WORKFLOW.md) | `shotlist.py` / `sd20_lint.py`（含 `--mode sd26`、`--svg --plan`） |
| **人物视觉资产（定妆 / 四视图）** | [CHARACTER_ASSET_DESIGN](references/CHARACTER_ASSET_DESIGN.md)（Track A 读 §一–§三+§五 约 L1–L93/L172–L178；Track B 读 §四+§六 约 L94–L171/L179–L198）、[ASSET_EXPANSION §三/§六](references/PROMPT_TEMPLATE_ASSET_EXPANSION.md) | 纯英文或柔光高调偶像剧读 [ASSET_EXTRAS_OPTIONAL](references/ASSET_EXTRAS_OPTIONAL.md) | `scripts/character_asset_lint.py`（单卡/多块/批量同质化） |
| **场景 / 道具资产与美学提取** | [PROMPT_TEMPLATE_ASSET_EXPANSION](references/PROMPT_TEMPLATE_ASSET_EXPANSION.md) | [SCENE_ASSET_DESIGN](references/SCENE_ASSET_DESIGN.md)、[PROP_ASSET_DESIGN](references/PROP_ASSET_DESIGN.md) | 按 `ASSET_EXPANSION §四/§五` 人工验收锁卡 |

> **全平台分镜通用按需池（仅在当前阶段/题材触发时加载）**：
> - **Phase 3 空间与视听**：光学/布光读 [CINEMATOGRAPHY_AND_LIGHTING](references/CINEMATOGRAPHY_AND_LIGHTING.md)；声场/静默/配乐读 [SOUND_NARRATIVE](references/SOUND_NARRATIVE_AND_SCORE.md)；复杂走位/轴线读 [SPATIAL_BLOCKING](references/SPATIAL_BLOCKING.md)（绘 SVG 加读 [BLOCKING_SVG_TEMPLATE](templates/BLOCKING_SVG_TEMPLATE.svg)）；竖屏构图与 Plan B/Handles 读 [VERTICAL_WORKFLOW](references/VERTICAL_WORKFLOW.md)。
> - **按题材加读**：对白/微表演读 [ACTING_CRAFT](references/ACTING_CRAFT.md)（查词 [ACTING_LEXICON](references/ACTING_LEXICON.md)）；强动作/转场读 [ACTION_PHYSICS](references/ACTION_PHYSICS_AND_TRANSITIONS.md)；长剧分单元/台账读 [PROMPT_DENSITY](references/PROMPT_DENSITY.md) + [HELL_GRIND](references/HELL_GRIND_ADAPTATION.md)。
> - **Phase 4 终审与离线工单**：投产终审读 [FINAL_QUALITY_GATE](references/FINAL_QUALITY_GATE.md)（实片返工加读 [VIDEO_CONTINUITY](references/VIDEO_CONTINUITY_FIXES_CHECKLIST.md)）；**离线 HTML 统一由 `--html-out` 单源直出，常规流程不读模板**；仅定制版式时读取 [HTML_TEMPLATE](templates/HTML_TEMPLATE.md) 前段契约（§1–§5，约 L1–L116，不含 §6 CSS / §7 JS）+ [PLAN_TYPES](references/PLAN_TYPES.md)。

---

## 全流程阶段衔接表（输入 · 产出 · 继承 · 验收）

| 阶段 | 核心输入 | 阶段产出 | 向下游继承的真值 | 放行与验收依据 |
| :--- | :--- | :--- | :--- | :--- |
| **Phase 0<br>立项与平台定锚** | 用户需求、项目总控/配置（如 `mise.sd20.json`）、锁定稿状态 | 平台模式、画幅、帧率、时长红线、语种与配乐策略、版本状态（`locked`/`in_review`） | 全集制片参数、交付目录与三平台语法边界 | 未指定默认 `neutral`；未收录外部平台给二选一（`neutral` 或 2.0/2.6） |
| **Phase 1<br>剧本与导演阐述** | 文学剧本正文（或经确认的创意梗概）、用户修正、上集交接末态 | `PROJECT_CULTURE_PROFILE`、单集导演阐述（视听/声音弧线与信息视点）、`SOURCE_BEATS`、`PROP_STATE_CHAIN`、`POST_NODES` | 逐字锁词台词、文化真值（`unspecified` 省）、道具演进、后期节点与每场核心视听主张 | 原文节拍与锁字闭合；超声明时长 `>5%` 先报批；完整剧集在 G1 定调 |
| **Phase 2<br>视觉与声音资产** | Phase 1 档案、本地素材台账与实图/音色文件 | `PROJECT_VISUAL_STYLE_PROFILE`（摄影底盘/影调词缀/表演基调）、全局资产号索引（人→景→道具→音色）、锁定卡 | 全局唯一资产号、已验实图/音色路径（未实存标待核）、全剧底盘与按单元裁剪外观 | 人物卡过 `character_asset_lint.py`；实图目视核验；未提交不虚设槽位；派生卡待实图回传 |
| **Phase 3<br>空间调度与蓝图** | Phase 1–2 锁定档案、实景母版图 | 俯视 SVG 调度图、自然电影语言分镜蓝图（视听调度/声音节奏/切与不切边界）、高危复合镜 Plan B 拆镜预案 | 180° 安全轴、3D 站位与容器归属、光学可行性、镜头切点与声桥 | 图文同版；SVG 过 `sd20_lint.py --svg`；核验 3D 空间与光学成立；完整剧集先止步冻结 U-01（G2） |
| **Phase 4<br>编译、终审与交付** | Phase 1–3 确认蓝图、`EPxx_plan.json` | 编译分镜表、可复制视频提示词、上传清单、`POST_NODES`、离线 HTML 工单（按需）、下集交接单 | `.prompt-block` 逐字节同源、跨集末态交接（服化/伤损/站位/道具/声场） | 先过脚本门禁，再过 [FINAL_QUALITY_GATE](references/FINAL_QUALITY_GATE.md) 导演终审与三层成熟度签核 |

---

## 三平台共性与差异总览

**三平台共享创作内核**：对白逐字闭合、文化真值与资产画风解耦、3D 空间与 180° 轴线成立、景别-焦点-表演可见度匹配、物理因果与声画协同、正向自然语言描写、文本校验与实片分层验收。

**三平台核心交付差异**：

| 维度 | `neutral`（默认平台中立 · 参照 HappyWan 硬限） | Seedance 2.0（定时分镜） | Seedance 2.6（全模态参考） |
| :--- | :--- | :--- | :--- |
| **容量与官方硬限** | `2–45s`（投产开整数秒）、参考 `≤70`（`50图+10视+10音`，支持独立音频参考）、`≤25,000` 字、`first_frame`/`last_frame` 与多参考互斥、`2.39:1→21:9`、4K 限 `happywan-prime` | `4–15s`（可配）、`≤9图+3视+3音` 且**总文件 `≤12`**（有音配图/视）、`≤5,000` 字、`2.39:1→21:9` | **`4–30s` 整数**（或 `-1`）、`24fps`、**11 语**；旗舰 `≤50`（`30图+10视+10音`，`720p/1080p/4k`，可选 `.mov yuv444p/PCM`）、Flash `≤20`（`10图+5视+5音`，`720p/1080p`，`480p` 视入口实测）；视/音参考单段 `2–30s` 累计 `≤30s`；**Flash 试拍→旗舰精出**；**支持独立传音频**；`2.39:1→21:9` |
| **参考绑定** | 默认 `参考图N`/`参考音频N`（可选 `at`）；无音频声线归头部 `；声线：...` | 顶部 `@文件名去后缀` 与上传清单同序；音频步标 `（参考音色）` | 有参考用 `[参考主权声明]` + **`@图片N`/`@视频N`/`@音频N`**（英 `@ImageN`）；纯文本省略 |
| **提示词结构** | 参考锁定头 → `空间布局` → 定时四栏 + 按需 `微表演细节：`（无 `⚠️`，默认 `inline` 见 [SHOTLIST](templates/SHOTLIST.md)）→ 风格声场尾段（必含 `音频`/`音乐`，`require_style: true` 启 10 字段）；局改支持 `修改a–bs：...` | 七段定时结构（`@句柄` → 模式头 → `⚠️空间布局` → `⚠️严格N镜` → 四栏 + 按需 `⚠️⚠️⚠️微表演细节：` → 10 字段尾段 → `<时长>秒。<画幅>。`） | 五段宏观结构（`[参考主权声明]`、`[视觉锁定]`、`[多镜硬切声明]`、`[多镜头时间轴]`、`[全局声场与防脏字]`；纯文本省参考声明、单镜省硬切声明；下单元交接放框外） |
| **行内标记** | 对白 `“...”`、瞬时音效 `（音效：...）` | 对白 `{...}`（口播数字配 `speech_norm`）、音效 `<...>` | 四符号：配乐 `( )`（无配乐省）、音效 `< >`、对白 `{ }`、字幕 `【 】` |
| **校验与编译链路** | `shotlist.py` 单源编译校验与 `--html-out`（投产设 `require_style` + `integer_unit_seconds`，可加 `--assets-dir`/`--verify-html`） | `shotlist.py`（含 `--html-out`）+ `sd20_lint.py` 双校验（`mise.sd20.json`、`--html`、`--svg --plan`） | 档 3 多场连戏先以 `neutral` 过 `shotlist.py` 验节拍与状态；档 1/2 单场或探索任务原生起草并跑 `sd20_lint.py --mode sd26 --script --html-out` 机检、单源导离线工单与同源校验，语义与实片人工终审 |

---

## 核心交付边界（Hard Invariants）

> 本节、§协作节奏第 1 条与各平台官方容量/语法硬限为交付硬边界；其余景别、镜长、分组、经验字数、示例样例及 `advisories` / `craft_summary` 均为导演参考语汇，可依戏剧动机自主裁量，不以清零为目标。

1. **文化身份服从真值**：以 `PROJECT_CULTURE_PROFILE` 与场次事实为准，`unspecified` 直接省略；不从输出语言或人名反推族裔与地域。
2. **平台语法单一纯净**：同一可复制提示词只使用当前目标平台的语法体系，不跨平台混插标记或外部工具标签。
3. **全局资产号稳定**：验收后锁定唯一全局号（人→景→道具→音色，换装加后缀）贯通全剧；单元局部槽位按需重排，全局号保持不变。
4. **资产本体与画风解耦**：静态资产与动态视频分层独立；风格参考只控制视觉呈现，保留主体设定与动作事实。
5. **常驻角色多视角锁卡**：推进至分镜制作资产锁卡时，常驻命名角色先定妆（Track A）验收为 `图1` 再扩展多视角设定卡（默认 3:4 四视图）；用户仅请求定妆照时只交 Track A。
6. **对白逐字、舞台转译与时长可行**：未授权保留剧本对白原词原标点原序；非对白舞台指示中的抽象心理、不可拍修辞或局部物理漏洞，在忠于叙事意图前提下直接转译为可拍视听行为（仅涉核心剧情因果、时间线或人物关系变动时报批）；发声窗须匹配真实表演语速、呼吸与停顿，不仅满足中性机械语音下限；实装超声明时长 `>5%` 先报批。
7. **封版校准与图文同步**：全量展开保持已批首单元不变；站位、机位或道具变更时同步更新俯视 SVG 与分镜蓝图。
8. **状态显式落地与可见度匹配**：每镜可见动作与道具起/变/终态在正文写实；微表演匹配当前景别与焦面可见度，服务人物意图与情绪极性。
9. **三层交付成熟度分界**：区分 **Tier A（可直接提交生成）**、**Tier B（生成素材可直接剪辑）** 与 **Tier C（可直接成片）**（见 [FINAL_QUALITY_GATE](references/FINAL_QUALITY_GATE.md)）；脚本通过不等同成片达标，实片须人工核查时长、口型、物理连戏与单元起止帧衔接。
