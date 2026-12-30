# 文本门禁与导演终审（Quality Gate）

完整分镜须依次通过 **自动化脚本门禁** 与 **导演人工终审**，并按三层交付成熟度签核。脚本评分只代表程序可检项的保留分，**绝不等于导演质量、剪辑可接性或成片成功率**。

## 一、自动化脚本门禁（三类输出分流）

`scripts/shotlist.py`（契约见 [SHOTLIST](../templates/SHOTLIST.md)）将静态校验结果分为三类：
- **`veto`（硬阻断）**：事实、物理、防泄露、白名单键拼写与平台硬限违规，清零对应维度并阻断导出。
- **`revise`（扣分项）**：明确套话、字段缺失或过紧口播，扣分封底为零；单镜/单元最低 `<90` 时阻断。
- **`advisories`（`cost=0` 导演复核提示）**：列示偏心/短边构图、同构修辞、0.5–1.2s 抢话重叠、动态垂摇、SAPI 未实测或偏紧气口（`margin < 0.35s`，或 `active ≥ 2.0s` 且 `margin < 0.5s`）；不扣分、不阻断，逐条核验戏剧动机后直接留存，不以清零为目标。

| 维度 | 分 | 程序硬否决（`veto`） | 扣分项（`revise`） / `cost=0` 导演提示（`advisories`） |
|---|---:|---|---|
| 剧本 | 20 | 原文缺失/错序/重占/漏拍、台词漂移或说话者缺位 | 人工复查潜台词、信息释出时机与戏剧轻重 |
| 导演 | 15 | 同拍固定机位+机械运动冲突（允许固定机位配光学变焦、固定机位拍画面内主体移动）、画内发声缺表演（大远景/远景/全景/无脸构图或显式 `no_face_reason` 允许 `faces: []`）、纯抽象情绪标签、`response` 照抄动作或整句台词 | `purpose==reason` 扣 8；同场相邻目的相同、未标 `intentional_repeat` 同构均归 `advisories`；`inline` 融演可省独立 `acting` |
| 构图 | 15 | 实拍/3D 缺有效景别、正焦距或正光圈（2D/厚涂免光学、免 `lens` 与投影）、出框、静态 9:16 紧景别高差 >1m、超视锥（横竖屏按画门轴向实算）、必读点缺构图或落焦 | 9:16 上下边缘、左右偏心、构图落点、动态垂摇/垂直跟拍（SD2.0/`neutral` 统一）、移焦合并提醒、单镜色温/机位背景均归 `advisories` |
| 连续 | 15 | 首尾状态不等（`S1→S2→S1` 回切续接前次离场态）、换边无桥、无依据 `左↔右` 屏位翻转（支持 `moved`/`screen_end`/`bridge` 及同轴单人短边）、视线反向（`looks` 支持八向、镜面与 `screen_end`）、改态缺证据、跨单元/首镜相对指代（双平台统一硬阻断）、正文提及未登记可见/画外资产、罗盘词或抽象点位 | `neutral` 动作步含静态画面方位词扣 3（`revise`）；单人居中重构图、多人子集切镜（`左/右↔中`）、同轴单人短边构图（含同向 `looks`）、高频 `bridge`、跨场同名状态未入 `carry` 且突变均归 `advisories`；人工核查容器同侧、载具左右、光色与持有人 |
| 动作 | 12 | 步骤倒序、时间空档、末步未闭合、超窗、镜内绝对时间戳越界（双平台统一硬阻断）或非对白/超 1.2s 重叠 | 0.5–1.2s 抢话重叠、相邻步全字段零新增变化均归 `advisories` |
| 视频 | 18 | 时长不闭合、音色缺位、所需 SAPI 缺失、口播超净窗或无 SAPI 纸面估算超 `1.5×` 步窗、对白规则冲突、平台硬限失败（`neutral` `2–45s`/`50+10+10`/`≤70`/`≤25k` 字；SD2.0 总文件 `≤12`）、文件名含空白、元信息泄露、HTML 同源/外网/占位符校验失败（`--verify-html`/`--html`） | SAPI 净余量 `<0.2s` 扣 4、无 SAPI 纸面 `1.0–1.5×` 超窗扣 6；`pace: "fast"` 快语速口型复核、SAPI 未实测（含非中英）与偏紧气口（双平台统一）归 `advisories` |
| 表达 | 5 | 空字段（报错附字段名；`move` 已含显式焦面变化时 `focus` 可空）、未填占位、未知/拼写错误 JSON 字段或模板报错 | 真空泛套话扣 3、白象光影词扣 4、冗余负向词扣 2–4；僵硬措辞、`表演：` 过长/多句提醒均归 `advisories` |

> **脚本能力边界（须由导演人工把关）**：① 3D 几何常识（容器与舱内主体同侧守恒、载具/墙面左右方向、狭小空间真实画幅、肢体工学与物理推拉速率）；② 情绪语速、声音叙事与剪辑呼吸（SAPI 之上的表演停顿、四层声场与配乐 Spotting、静默转折、Handles 与 Plan B）；③ 实图视觉内容本身（裁切/朝向/一致）、场景道具卡 L1、Seedance 2.6 全模态参考语义质量（确定性语法与同源可由 `sd20_lint.py --mode sd26` 预检）、离线 `POST_NODES` 合成与实际成片质量。

## 二、生成前承载基线与减负优先级（Pre-Flight）

- **单段承载参考（预警依据，非快剪死锁）**：15s 定时单元安全基线约 **5–6 个实质动作节拍、单一主线或单次核心转折**；`neutral` 扩展单元亦优先守单一核心场景、合理控制复制块密度（经验上超过 ~2,500–3,000 字或跨多空间强动作建议拆分，见 [PROMPT_DENSITY.md](PROMPT_DENSITY.md)）。
- **高危复合镜备份与减负序**：多主体接触、快速换手或极窄空间长镜，在工单备注中预备可拆拍的 Plan B Coverage（[VERTICAL_WORKFLOW.md](VERTICAL_WORKFLOW.md)）；超载减负按序：**先删多余场景切换 → 再简化次级运镜 → 再减装饰特效**，身份锁、道具因果与核心转折放最后。

## 三、导演人工终审必核清单（超越脚本通过率）

在 `shotlist.py` 退出码 0 后，导演须对照原始剧本、最新 SVG 调度图与实际可复制提示词逐项复核，并结合编译报告末尾 `craft_summary`（纯统计不扣分）复核景别/焦段单一度、静音留白、景深开句与高频词复读：

1. **视听回译与剪辑动机**：对照 Phase 1 导演阐述与 `craft_summary` 逐场复核——静音仅看画面能否读出关系变化与信息翻转；机位、光色与调度是否专属于当前情境而非通用套拍；每刀切点与单镜合并“不切”是否出于信息或情绪转折而非机械随换人或单动作拆切；结合 `craft_summary` 清除跨栏复读的长名词与冗余描写。
2. **三维空间与图文同步**：核对容器与内部主体同侧守恒、正对载具/墙面左右方向、有动机的 `bridge` 使用（不滥用 `bridge` 跳过同侧检查），并用 `sd20_lint.py --svg <file.svg> --plan <plan.json>` 对账最新 SVG 调度图与终版 JSON / 提示词单元、镜号与时长完全同步（[SPATIAL_BLOCKING.md](SPATIAL_BLOCKING.md)）。
3. **光学可行性与时长可读性**：核对狭小空间焦段真实画幅、物理推拉速率、必读文字/屏显 `≥1.8–2.2s`、受击与痛觉反应 `≥1.0–1.5s`、关键静默转折 `≥1.5–2.5s`，避免 `<0.5s` AI 自切黑屏并保留剪辑缓冲（[CINEMATOGRAPHY_AND_LIGHTING.md](CINEMATOGRAPHY_AND_LIGHTING.md) / [ACTION_PHYSICS_AND_TRANSITIONS.md](ACTION_PHYSICS_AND_TRANSITIONS.md)）。
4. **情绪语速、声音叙事与声画剪辑**：按 [ACTING_CRAFT.md §五](ACTING_CRAFT.md) 核验情绪分级语速（不仅看 SAPI `active`），并按 [SOUND_NARRATIVE_AND_SCORE.md](SOUND_NARRATIVE_AND_SCORE.md) 复核四层声场层次、主客观听觉 POV、静默留白、声学景别衰减、配乐 Spotting 及 L-cut / J-cut 声桥与听者反应，避免 >6–7s 静态长独白与机械乒乓剪辑。
5. **景别/焦面适配微表演**：确认远景与虚焦前景肩缘改用姿态/剪影，仅焦内近景与特写落到眼颌唇微通道，并体现主要角色的生理签名与行为基线（[ACTING_CRAFT.md](ACTING_CRAFT.md)）。
6. **跨镜与跨单元连续性**：对照 [连续性 14 项清单](VIDEO_CONTINUITY_FIXES_CHECKLIST.md) 与 [连续性法则](../templates/SHOTLIST.md) 复核跨单元首镜自洽、同单元顺接、同场景跨单元状态衔接（HappyWan 避开首尾帧与多参考互斥；Seedance 2.6 按需将上段定稿末帧作普通 `@图片N` 并行稳定母版引导），以及相邻单元光色演进与 `POST_NODES` 后期合成台账。
7. **资产与交付核验**：对照 [视觉资产验收与锁卡（§五）](PROMPT_TEMPLATE_ASSET_EXPANSION.md) 核对实盘参考图与上传清单一一对应；`neutral` 经 `shotlist.py` 单源编译（加 `--assets-dir` 验文件，交付离线 HTML 时加 `--verify-html` 验逐字节同源、零外网与零占位符）；Seedance 2.0 另跑 `sd20_lint.py` 复测整集与 `--html`；Seedance 2.6 先跑 `sd20_lint.py --mode sd26` 做确定性语法与 HTML 同源校验，再对照 [SEEDANCE_26_PRODUCTION_SPEC.md](SEEDANCE_26_PRODUCTION_SPEC.md) 人工复核全模态主次与语义质量。

## 四、三层交付成熟度与放行签核

按 [PROMPT_DENSITY.md §4](PROMPT_DENSITY.md) 区分 **Tier A（可直接提交生成）**、**Tier B（生成素材可直接剪辑）**、**Tier C（可直接成片）** 三层结论，不以本地校验或文件同源代替实片验收：
- **进入 Tier A 放行**：脚本门禁退出码 0（`pass_text: true`、最低 `≥90`、`veto: []`，`advisories` 经导演确认保留）+ 导演人工终审 7 项通过 + 离线工单（如交付）同源与浏览器抽检通过。交付说明须注明当前处于 **Tier A**，Tier B/C 须待实片生成、抽卡与 NLE 精剪/后期合成实测确认。
- **退回机制**：退出码 1/2 或人工终审发现空间翻转、光学失真、语速塞满、图文脱节或素材失配时，由 Agent 按 [修正顺序](VERTICAL_WORKFLOW.md) 主动回改结构稿并重跑全套验证。

<!-- provenance: mise-director v1.2.1 | Author: AuteurKit | License: MIT | Source: https://github.com/AuteurKit/mise-director -->
