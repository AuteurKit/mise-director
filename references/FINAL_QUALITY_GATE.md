# 文本门禁与导演终审（Quality Gate）

完整分镜须依次通过 **自动化脚本门禁** 与 **导演人工终审**，并按三层交付成熟度签核。脚本评分只代表程序可检项的保留分，**绝不等于导演质量、剪辑可接性或成片成功率**。

## 一、自动化脚本门禁（三类输出分流）

`scripts/shotlist.py`（契约见 [SHOTLIST](../templates/SHOTLIST.md)）将静态校验结果分为三类：
- **`veto`（硬阻断）**：事实、物理、防泄露、白名单键拼写与平台硬限违规，清零对应维度并阻断导出。
- **`revise`（扣分项）**：明确套话、字段缺失或过紧口播，扣分封底为零；单镜/单元最低 `<90` 时阻断。
- **`advisories`（`cost=0` 导演复核提示）**：列示偏心/短边构图、同构修辞、0.5–1.2s 抢话重叠、动态垂摇、动作/微表演静态方位复核（区分静止凝视、眼动转移与头身转向，不为消提示强加动作）、`inline` 长近景/多人省略 `acting`、SAPI 未实测或偏紧气口（`margin < 0.35s`，或 `active ≥ 2.0s` 且 `margin < 0.5s`）；不扣分、不阻断，逐条核验戏剧动机后直接留存，不以清零为目标。

7 维（剧本 20 / 导演 15 / 构图 15 / 连续 15 / 动作 12 / 视频 18 / 表达 5）详细字段与白名单校验契约见 [SHOTLIST](../templates/SHOTLIST.md)，权威实现为 `scripts/shotlist.py`（省略 `--out` 即可查看逐镜完整诊断与 `craft_summary`）。

> **脚本能力边界（须由导演人工把关）**：① 3D 几何常识（容器与舱内主体同侧守恒、载具/墙面左右方向、狭小空间真实画幅、肢体工学与物理推拉速率）；② 情绪语速、声音叙事与剪辑呼吸（SAPI 之上的表演停顿、四层声场与配乐 Spotting、静默转折、Handles 与 Plan B）；③ 实图视觉内容本身（裁切/朝向/一致）、场景与道具卡单幅验收、Seedance 2.6 全模态参考语义质量（确定性语法、离线 HTML 单源导出与同源可由 `sd20_lint.py --mode sd26 --html-out` 预检）、离线 `POST_NODES` 合成与实际成片质量。

## 二、生成前承载基线、拆拍分水岭与减负优先级（Pre-Flight）

- **单段承载参考（预警依据，非快剪死锁）**：15s 定时单元安全基线约 **5–6 个实质动作节拍、单一主线或单次核心转折**；`neutral` 扩展单元亦优先守单一核心场景、按戏剧转折与多主体注意力密度自然拆分，不为迎合经验字数压缩有效视听与表演描写（跨多空间强动作优先拆单元，见 [PROMPT_DENSITY.md](PROMPT_DENSITY.md)）。
- **多镜烘焙打包 vs 单镜 Coverage 拆拍（Phase 3 制片决策）**：动作顺接紧凑、空间与参考完全共享的连续节拍优先打包入多镜单元以保光色与表演连贯；凡遇**高冲突近景微表演、高危口型/抢话、多人贴身换手或复杂遮挡**，优先拆为独立单镜 Coverage 留足 Handles 进离线 NLE 按默奇法则精剪，避免在 20–30s 昂贵长单元里反复整段抽卡。
- **高危复合镜备份与减负序**：多主体接触、快速换手或极窄空间长镜，在工单备注中预备可拆拍的 Plan B Coverage（[VERTICAL_WORKFLOW.md](VERTICAL_WORKFLOW.md)）；超载减负按序：**先删多余场景切换 → 再简化次级运镜 → 再减装饰特效**，身份锁、道具因果与核心转折放最后。

## 三、导演人工终审必核清单（超越脚本通过率）

在 `shotlist.py` 退出码 0 后，导演须对照原始剧本、最新 SVG 调度图与实际可复制提示词逐项复核，并结合编译报告末尾 `craft_summary`（纯统计不扣分）复核景别/焦段单一度、静音留白、景深开句与高频词复读：

1. **视听回译与剪辑动机**：对照 Phase 1 导演阐述与 `craft_summary` 逐场复核——静音仅看画面能否读出关系变化与信息翻转；机位、光色与调度是否专属于当前情境而非通用套拍；每刀切点与单镜合并“不切”是否出于信息或情绪转折而非机械随换人或单动作拆切；结合 `craft_summary` 清除跨栏复读的长名词与冗余描写。
2. **三维空间与图文同步**：核对容器与内部主体同侧守恒、正对载具/墙面左右方向、有动机的 `bridge` 使用（不滥用 `bridge` 跳过同侧检查），并用 `sd20_lint.py --svg <file.svg> --plan <plan.json>` 对账最新 SVG 调度图与终版 JSON / 提示词单元、镜号与时长完全同步（[SPATIAL_BLOCKING.md](SPATIAL_BLOCKING.md)）。
3. **光学可行性与时长可读性**：核对狭小空间焦段真实画幅、物理推拉速率、必读文字/屏显 `≥1.8–2.2s`、受击与痛觉反应 `≥1.0–1.5s`、关键静默转折 `≥1.5–2.5s`，避免 `<0.5s` AI 自切黑屏并保留剪辑缓冲（[CINEMATOGRAPHY_AND_LIGHTING.md](CINEMATOGRAPHY_AND_LIGHTING.md) / [ACTION_PHYSICS_AND_TRANSITIONS.md](ACTION_PHYSICS_AND_TRANSITIONS.md)）。
4. **情绪语速、声音叙事与声画剪辑**：按 [ACTING_CRAFT.md §五](ACTING_CRAFT.md) 核验情绪分级语速（不仅看 SAPI `active`），并按 [SOUND_NARRATIVE_AND_SCORE.md](SOUND_NARRATIVE_AND_SCORE.md) 复核四层声场层次、主客观听觉 POV、静默留白、声学景别衰减、配乐 Spotting 及 L-cut / J-cut 声桥与听者反应，避免 >6–7s 静态长独白与机械乒乓剪辑。
5. **景别/焦面适配微表演**：确认远景与虚焦前景肩缘改用姿态/剪影，仅焦内近景与特写落到眼颌唇微通道，并体现主要角色的生理签名与行为基线（[ACTING_CRAFT.md](ACTING_CRAFT.md)）。
6. **跨镜与跨单元连续性**：对照 [连续性 15 项清单](VIDEO_CONTINUITY_FIXES_CHECKLIST.md) 与 [连续性法则](../templates/SHOTLIST.md) 复核跨单元首镜自洽、同单元顺接、同场景跨单元状态衔接（HappyWan 避开首尾帧与多参考互斥；Seedance 2.6 按需将上段定稿末帧作普通 `@图片N` 并行稳定母版引导），以及相邻单元光色演进与 `POST_NODES` 后期合成台账。
7. **资产与交付核验**：对照 [视觉资产验收与锁卡（§五）](PROMPT_TEMPLATE_ASSET_EXPANSION.md) 核对实盘参考图与上传清单一一对应；`neutral` 经 `shotlist.py` 单源编译（加 `--assets-dir` 验文件，交付离线 HTML 时加 `--verify-html` 验逐字节同源、零外网与零占位符）；Seedance 2.0 另跑 `sd20_lint.py` 复测整集与 `--html`；Seedance 2.6 跑 `sd20_lint.py --mode sd26` 做确定性语法校验并可由 `--html-out` 单源直出离线工单（`--html` 复验逐字节同源），再对照 [SEEDANCE_26_PRODUCTION_SPEC.md](SEEDANCE_26_PRODUCTION_SPEC.md) 人工复核全模态主次与语义质量。

## 四、三层交付成熟度与放行签核

不以本地校验通过（`100/100`）或文件同源代替实片验收，交付时须明示当前成熟度层级：
- **Tier A · 可直接提交生成**：剧本与状态闭合、全部实图/音色资产存在并经目视验收（单格裁切、朝向与干净道具卡核实）、平台语法/句柄与编译同源通过，且导演人工终审 7 项通过（脚本门禁退出码 0、`pass_text: true`、最低 `≥90`、`veto: []`，`advisories` 经确认保留）。
- **Tier B · 生成素材可直接剪辑**：实片片段具备可用剪辑缓冲（`~0.5–1.0s`）、跨镜 3D 轴线/光色/口型匹配、跨单元衔接或清晰切口成立，高危合成节点具备 Plan B 保底素材。
- **Tier C · 可直接成片**：完成离线 NLE 精剪、`POST_NODES` 后期文字/合成叠加、对白修复与统一声线、跨单元 **Room Tone（房间底音）重铺与四轨分混（DX 对白 / FX 动效 / BG 氛围 / MX 配乐，参照成片响度基准如 `-14` 至 `-16 LUFS` 网络短剧或 `-24 LUFS` 影院/流媒体规格）**、跨单元 DI 调色匹配及字幕母版 QC。
- **退回机制**：退出码 1/2 或人工终审发现空间翻转、光学失真、语速塞满、图文脱节或素材失配时，由 Agent 按 [修正顺序](VERTICAL_WORKFLOW.md) 主动回改结构稿并重跑全套验证。

<!-- provenance: mise-director v1.3.0 | Author: AuteurKit | License: MIT | Source: https://github.com/AuteurKit/mise-director -->
