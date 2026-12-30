---
name: mise-director
description: |
  场度 · Mise（mise-director）——面向 AI 影视创作的全流程专业电影导演技能。涵盖剧本解读、文化定锚、人物定妆照与 3:4 四视图设定卡、场景道具视觉资产、俯视空间调度与 180° 轴线、人物表演与微表情、镜头语言与声音叙事、分镜表、连续视频提示词及离线制作工单，复查对白、节奏、跨镜状态与既有工单。支持按项目配置平台中立（neutral · 参照 HappyWan 容量）、Seedance 2.0 或 Seedance 2.6 全流程及其校准、资产验收与返工。
license: MIT
metadata:
  author: AuteurKit
  version: "1.2.1"
  source: https://github.com/AuteurKit/mise-director
---

# 场度 · Mise（`mise-director`）— 从剧本到制片工单

按任务规模选择执行档位，只加载当前阶段所需文档：
- **轻量直出 / 局部修改**（单镜改稿、实片单轴返工、单段 15–45s 氛围或探索短片）：直入目标单元与对应 1–2 份参考文档，核对邻镜连续性后交付，免建 SVG、离线 HTML 与跨集交接单。
- **标准单场分镜**（单场精准控权分镜，无多集资产库）：合并 Phase 0–2 为紧凑制片与风格锚点；多停点、窄空间或正反打调度时绘 SVG；经 `shotlist.py` 校验后输出分镜表与提示词，离线工单优先由 `shotlist.py --html-out` 单源直出（定制版式才加载 HTML 模板）。
- **完整剧集投产**（多场/多集、锁定配置或带实图/音色资产）：完整执行 Phase 0–4、资产锁卡、SVG 机检、首单元校准、脚本门禁、离线 HTML 与跨集末态交接。

---

## 协作节奏与确认边界

智能体以专业导演身份主动完成分析并拿出**一套主推创作方案**（仅剧本确实存在实质创作分歧时附 1 个对照备选），不将焦段、光圈、切点等导演工艺细节丢给用户选择；面向用户的交付不夹带空字段、内部编号或冗长自检。仅在以下高返工分叉点或硬红线处止步等待回复：

1. **跨全档位不可绕过红线（随时生效，不可靠“直接全出”跳过）**：
   - **平台与剧本事实**：请求未收录外部平台时提供二选一（`neutral` 母稿或切 2.0/2.6）并止步；剧本存在事实冲突、需删改原词/锁定时长，或实装超用户声明时长 `>5%` 时报批；修改**已批准**站位、核心道具或拆镜方案时先更新 SVG 再报批。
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

| 任务场景 | 分阶段必读（先创作后编译） | 阶段与场景按需加载 | 校验与人工边界 |
| :--- | :--- | :--- | :--- |
| **平台中立分镜（`neutral` · 默认）** | **Phase 1 先读** [DRAMATURGY](references/DRAMATURGY_MONTAGE_LAW.md)；**Phase 3/4 编译再读** [SHOTLIST](templates/SHOTLIST.md)、[STYLE_BLOCK](references/STYLE_BLOCK.md) | **Phase 3 空间与视听蓝图**：[CINEMATOGRAPHY_AND_LIGHTING](references/CINEMATOGRAPHY_AND_LIGHTING.md)、[SOUND_NARRATIVE](references/SOUND_NARRATIVE_AND_SCORE.md)、[SPATIAL_BLOCKING](references/SPATIAL_BLOCKING.md)、[VERTICAL_WORKFLOW](references/VERTICAL_WORKFLOW.md)（选镜/画幅/Plan B）<br>**按题材加读**：绘俯视 SVG 读 [BLOCKING_SVG_TEMPLATE](templates/BLOCKING_SVG_TEMPLATE.svg)；含对白或人物表演场次读 [ACTING_CRAFT](references/ACTING_CRAFT.md)（查词按需读 [ACTING_LEXICON](references/ACTING_LEXICON.md)）；强动作/转场读 [ACTION_PHYSICS](references/ACTION_PHYSICS_AND_TRANSITIONS.md)；长剧分单元/建档读 [PROMPT_DENSITY](references/PROMPT_DENSITY.md) + [HELL_GRIND](references/HELL_GRIND_ADAPTATION.md)<br>**Phase 4 终审与打包**：[FINAL_QUALITY_GATE](references/FINAL_QUALITY_GATE.md)、[VIDEO_CONTINUITY](references/VIDEO_CONTINUITY_FIXES_CHECKLIST.md)；**离线 HTML 优先由 `shotlist.py --html-out` 单源直出**（仅定制版式时加读 [HTML_TEMPLATE](templates/HTML_TEMPLATE.md) + [PLAN_TYPES](references/PLAN_TYPES.md)） | `scripts/shotlist.py` 单源编译、校验与 `--html-out` 离线工单导出（含 `--check-files`/`--verify-html`/`POST_NODES`/SAPI，区分 `veto`/`revise`/`advisories`）；凡产 SVG 须过 `scripts/sd20_lint.py --svg`（可加 `--plan` 对账） |
| **Seedance 2.0 定时分镜** | **Phase 1 先读** [DRAMATURGY](references/DRAMATURGY_MONTAGE_LAW.md)；**Phase 3/4 编译再读** [PROMPT_PATTERNS](references/PROMPT_PATTERNS.md)、[SHOTLIST](templates/SHOTLIST.md)、[STYLE_BLOCK](references/STYLE_BLOCK.md) | 同上按阶段与题材按需加载（离线 HTML 优先由 `shotlist.py --html-out` 单源直出；定制版式时加读 [HTML_TEMPLATE](templates/HTML_TEMPLATE.md) + [PLAN_TYPES](references/PLAN_TYPES.md)） | `scripts/shotlist.py`（含 `--html-out`）+ `scripts/sd20_lint.py`（整集质检、`--svg --plan` 与 `--html` 同源校验） |
| **Seedance 2.6 全模态参考分镜** | **Phase 1 先读** [DRAMATURGY](references/DRAMATURGY_MONTAGE_LAW.md)；**Phase 3/4 编译再读** [SEEDANCE_26_SPEC](references/SEEDANCE_26_PRODUCTION_SPEC.md)、[SHOTLIST](templates/SHOTLIST.md) | 同上按阶段与题材按需加载（`[视觉锁定]` 需调校多题材光色底盘时加读 [STYLE_BLOCK](references/STYLE_BLOCK.md)；交付离线 HTML 时加读 [HTML_TEMPLATE](templates/HTML_TEMPLATE.md) + [PLAN_TYPES](references/PLAN_TYPES.md)） | 先以 `neutral` 过 `scripts/shotlist.py` 验节拍与状态，凡产 SVG 过 `scripts/sd20_lint.py --svg --plan`；2.6 全模态参考可跑 `scripts/sd20_lint.py --mode sd26` 确定性机检与 HTML 同源校验，语义与实片由人工终审 |
| **存量复核与实片返工** | [FINAL_QUALITY_GATE](references/FINAL_QUALITY_GATE.md)、[VIDEO_CONTINUITY_FIXES_CHECKLIST](references/VIDEO_CONTINUITY_FIXES_CHECKLIST.md) | [HELL_GRIND_ADAPTATION](references/HELL_GRIND_ADAPTATION.md)、[VERTICAL_WORKFLOW](references/VERTICAL_WORKFLOW.md) | `scripts/shotlist.py`、`scripts/sd20_lint.py`（2.0 / `--mode sd26` 与全平台 `--svg --plan` 机检） |
| **人物视觉资产（定妆 / 四视图）** | [CHARACTER_ASSET_DESIGN](references/CHARACTER_ASSET_DESIGN.md)（Track A 读 §1–§3+§5；Track B 读 §4+§6）、[ASSET_EXPANSION §三/§六](references/PROMPT_TEMPLATE_ASSET_EXPANSION.md) | [ASSET_EXTRAS_OPTIONAL](references/ASSET_EXTRAS_OPTIONAL.md)（仅纯英文或柔光高调偶像剧） | `scripts/character_asset_lint.py`（支持单卡、多代码块文档逐块校验与批量同质化检查） |
| **场景 / 道具资产与美学提取** | [PROMPT_TEMPLATE_ASSET_EXPANSION](references/PROMPT_TEMPLATE_ASSET_EXPANSION.md) | [SCENE_ASSET_DESIGN](references/SCENE_ASSET_DESIGN.md)、[PROP_ASSET_DESIGN](references/PROP_ASSET_DESIGN.md) | 按 §四/§五 人工验收锁卡 |

---

## 全流程阶段衔接表（输入 · 产出 · 继承 · 验收）

| 阶段 | 核心输入 | 阶段产出 | 向下游继承的真值 | 放行与验收依据 |
| :--- | :--- | :--- | :--- | :--- |
| **Phase 0<br>立项与平台定锚** | 用户需求、项目总控/配置（如 `mise.sd20.json`）、锁定稿状态 | 平台模式、画幅、帧率、时长红线、语种与配乐策略、版本状态（`locked`/`in_review`） | 全集制片参数、交付目录与三平台语法边界 | 未指定模型默认走 `neutral`；未收录外部平台提供二选一（出 `neutral` 或切 2.0/2.6） |
| **Phase 1<br>剧本与导演阐述** | 文学剧本正文（或经前置确认的创意梗概）、当前用户修正、上集交接末态 | `PROJECT_CULTURE_PROFILE`、单集导演阐述（视听与声音弧线）、`SOURCE_BEATS`、`PROP_STATE_CHAIN`、`POST_NODES` | 逐字锁词台词、文化真值（`unspecified` 省略）、全剧道具演进、后期文字节点、每场核心视听主张与主导拍法（含观众信息视点、声画意图与配乐 Spotting） | 原文节拍与锁字完整闭合；单集情绪与声画演进清晰；超声明时长 `>5%` 先报批；完整剧集投产在 G1 合并定调 |
| **Phase 2<br>视觉与声音资产** | Phase 1 档案、现有本地素材台账与实图/音色文件 | `PROJECT_VISUAL_STYLE_PROFILE`（含摄影底盘、全剧影调词缀与全剧表演基调）、全局资产号索引（人→景→道具→音色）、人物/场景/道具锁定卡 | 全局唯一资产号、已验实图/音色路径（未实存者标待核）、全剧稳定底盘与按单元裁剪外观 | 人物卡过 `character_asset_lint.py`；实图目视核验左舵/多格裁剪/文字排雷；未提交素材不虚设槽位；派生卡须待实图回传 |
| **Phase 3<br>空间调度与蓝图** | Phase 1–2 锁定档案、实景母版图 | 内部俯视 SVG 调度图（参考 [BLOCKING_SVG_TEMPLATE](templates/BLOCKING_SVG_TEMPLATE.svg) 起稿并按场景扩展）、以自然电影语言定案视听调度、声音节奏与切/不切边界的分镜蓝图、高危复合镜 Plan B 拆镜预案 | 180° 安全轴、3D 站位与容器归属、光学距离可行性、镜头切点与声桥设计 | 图文版本号一致；凡产俯视 SVG 须过 `scripts/sd20_lint.py --svg`；核验 Phase 1 视听主张已落镜、3D 空间与画幅光学物理成立（含左右/车向/窄空间焦段）；完整剧集投产先止步冻结校准 U-01（G2） |
| **Phase 4<br>编译、终审与交付** | Phase 1–3 确认蓝图、`EPxx_plan.json` | 编译分镜表、可复制视频提示词、操作员上传清单、`POST_NODES` 清单、离线 HTML 工单（按需）、下集交接单 | `.prompt-block` 逐字节同源、跨集末态交接（服饰/伤损/站位/道具/声场） | 先过脚本门禁（`advisories` 经核验有动机即留存），再过 [FINAL_QUALITY_GATE](references/FINAL_QUALITY_GATE.md) 导演终审与三层成熟度签核 |

---

## 三平台共性与差异总览

**三平台共享的影视创作内核**：
- 剧本与台词逐字闭合、文化身份服从 `PROJECT_CULTURE_PROFILE`、资产画风解耦、3D 空间与 180° 轴线物理成立、景别-焦点-表演可见度匹配、动作物理因果与自然剪辑留白、声音叙事与视觉叙事协同、以正向自然语言描写期望的画面与声音、静态文本校验与实际成片分层验收。

**三平台核心交付差异**：

| 维度 | `neutral`（默认平台中立 · 参照 HappyWan 硬限） | Seedance 2.0（定时分镜） | Seedance 2.6（全模态参考） |
| :--- | :--- | :--- | :--- |
| **容量与官方硬限** | 单单元 `2–45s`（`integer_unit_seconds: true` 强制整数秒）、参考总计 `≤70` 且分项 `≤50图+10视+10音`（`shotlist.py` 默认校验有音配图/视）、提示词 `≤25,000` 字、`first_frame`/`last_frame` 与多参考互斥；API 枚举 `21:9/16:9/4:3/1:1/3:4/9:16/adaptive`（`2.39:1` 投产映 `21:9`），4K 限 `happywan-prime` | 默认 `4–15s`（项目可配）、`≤9图+3视+3音` 且**混用总文件 `≤12`**（有音须有图/视）、`≤5,000` 字、宽银幕映 `21:9` | 全模态参考生成；旗舰/Flash 均 **`4–30s` 整数**（或 `-1`）、固定 `24fps`、**11 语**；国内旗舰 `≤50`（`30图+10视+10音`，`720p/1080p/4k` 无 `480p`，可选 `.mov yuv444p/PCM`）、Flash `≤20`（`10图+5视+5音`，`480p/720p/1080p` 无 `4k`）；视/音参考单段 `2–30s`、各累计 `≤30s`；**Flash 试拍 → 旗舰精出**（无 `draft` 模式）；**支持独立传音频**；`2.39:1` 映 `21:9` |
| **参考绑定** | 默认上传序号 `参考图N` / `参考音频N`（可选 `ref_syntax="at"`；HappyWan API 官方亦识 `@图N/@视频N/@音频N`）；无音频在场角色声线归头部 `；声线：...` | 顶部 `@文件名去后缀` 与操作员上传清单同序；音频步标 `（参考音色）` | 有参考素材用 `[参考主权声明]` 与官方句柄 **`@图片N` / `@视频N` / `@音频N`**（英 `@ImageN`）；纯文本省略 |
| **提示词结构** | 参考锁定头 + `空间布局` + 定时四栏 + 按需 `微表演细节：`（无 `⚠️`，多行按登记角色简称分列；`separate`/`inline` 见 [SHOTLIST](templates/SHOTLIST.md)）+ 可选转场 `切点：` + 风格声场尾段（非 `proposal_only` 必含 `音频`/`音乐`，`require_style: true` 启 10 字段）；探索/局改任务支持 HappyWan 放权短词与时间戳局改（`修改a–bs：...`） | 七段定时结构（`@句柄` → 模式头 → `⚠️空间布局` → `⚠️严格N镜` → 四栏 + 按需 `⚠️⚠️⚠️微表演细节：` → 10 字段尾段 → `<时长>秒。<画幅>。`） | 弹性五段宏观结构（`[参考主权声明]`、`[视觉锁定]`、`[多镜硬切声明]`、`[多镜头时间轴]`、`[全局声场与防脏字]` + 可选人工尾注 `<时长>秒。<画幅>。`；纯文本省参考声明、单镜省硬切声明；下单元交接放复制区外） |
| **行内标记** | 对白 `“...”`（支持数字）、瞬时音效 `（音效：...）` | 对白 `{...}`（严格模式口播数字转写配 `speech_norm` / `--speech-norm`）、瞬时音效 `<...>` | 官方四符号：配乐 `( )`（无配乐省略）、音效 `< >`、对白 `{ }`、屏幕字幕/标题 `【 】` |
| **校验与编译链路** | `shotlist.py` 单源编译校验（正式投产设 `require_style: true` + `integer_unit_seconds: true`，可加 `--assets-dir` 验盘与 `--verify-html` 校验离线工单） | `shotlist.py` + `sd20_lint.py` 双校验（非 `proposal_only` 默认严格 10 字段），支持 `mise.sd20.json` 与 `--html` / `--svg --plan` | 先以 `neutral` 过 `shotlist.py` 验节拍与状态，再过 `sd20_lint.py --mode sd26` 确定性机检与 HTML 同源校验，语义与实片人工终审 |

---

## 核心交付边界（Hard Invariants）

1. **文化身份服从真值**：以 `PROJECT_CULTURE_PROFILE` 与场次事实为准，`unspecified` 直接省略；不从输出语言或人名反推族裔与地域。
2. **平台语法单一纯净**：同一可复制提示词只使用当前目标平台的语法体系，不跨平台混插标记或外部工具标签。
3. **全局资产号稳定**：验收后锁定唯一全局号（人→景→道具→音色，换装加后缀）贯通全剧；单元局部槽位按需重排，全局号保持不变。
4. **资产本体与画风解耦**：静态资产与动态视频分层独立；风格参考只控制视觉呈现，保留主体设定与动作事实。
5. **常驻角色多视角设定卡**：申请角色资产时，常驻命名角色交付多视角设定卡（默认 3:4 四视图）。
6. **对白逐字与情感时长真实可行**：未授权保留剧本原词原标点原序；发声窗须匹配真实表演语速、呼吸与停顿，不仅满足中性机械语音下限；实装超声明时长 `>5%` 先报批。
7. **封版校准与图文同步**：全量展开保持已批首单元不变；站位、机位或道具变更时同步更新俯视 SVG 与分镜蓝图。
8. **状态显式落地与可见度匹配**：每镜可见动作与道具起/变/终态在正文写实；微表演匹配当前景别与焦面可见度，服务人物意图与情绪极性。
9. **三层交付成熟度分界**：区分 **Tier A（可直接提交生成）**、**Tier B（生成素材可直接剪辑）** 与 **Tier C（可直接成片）**（见 [FINAL_QUALITY_GATE](references/FINAL_QUALITY_GATE.md)）；脚本通过不等同成片达标，实片须人工核查时长、口型、物理连戏与单元起止帧衔接。
