# 电影分镜表与编译器契约（`shotlist.py`）

由 Agent 读剧本后自建 UTF-8（无 BOM）JSON 编译交付。参考样例：[photo.json](../evals/photo.json)（纯文本最小提案）· [neutral_happywan_sample.json](../evals/neutral_happywan_sample.json)（完整 `neutral` 样例）· [daylight_2d_comedy_sample.json](../evals/daylight_2d_comedy_sample.json)（`16:9` 明亮日景 2D 快节奏样例）。

## 一、CLI 编译与校验命令（Skill 根目录运行）

先省略 `--out` 查看 JSON 诊断，通过后再写出（默认防覆盖，重编加 `--force`）：

```text
python -X utf8 -B scripts/shotlist.py evals/photo.json --source evals/photo.txt --out photo.md
python -X utf8 -B scripts/shotlist.py plan.json --source script.md --sapi --assets-dir ./assets --html-out workorder.html --out board.md
python -X utf8 -B scripts/shotlist.py plan.json --source script.md --thumb-dir ./assets --html-out workorder.html --force
python -X utf8 -B scripts/shotlist.py plan.json --source script.md --profile mise.sd20.json --style style.md --ledger assets.md --sapi --out board.md
python -X utf8 -B scripts/sd20_lint.py episode.md --script script.md --profile mise.sd20.json --frozen blueprint.md --html approved.html --svg location.svg --plan plan.json
python -X utf8 -B scripts/sd20_lint.py --mode sd26 [--variant flagship|flash] workorder_sd26.md --script script.md --html-out workorder_sd26.html --svg location.svg --plan plan.json
```

| 参数 / 模式 | 作用 |
| :--- | :--- |
| `--html-out <file>` / `--verify-html <file>` | 单源直出离线 HTML（直读 [HTML_TEMPLATE.md](HTML_TEMPLATE.md) §6/§7）或校验 `.prompt-block` 逐字节同源、零外网、零占位符 |
| `--check-files` / `--assets-dir <dir>` / `--thumb-dir <dir>` / `--svg-dir <dir>` | `--assets-dir`（可重复）严格验文件存在并嵌缩略图；`--thumb-dir`（可重复）仅递归嵌缩略图，缺图降级提示不阻断草稿导出；`--svg-dir`（可重复）解析各单元 `blocking_svg` 嵌入离线 HTML 单元首尾态折叠位 |
| `--sapi` / `pace: "fast"` | Windows `SAPI.SpVoice` 中性测速（非 Windows 省略；`sd20_lint.py` 仅 SD2.0 模式同步支持 `--sapi [--pace normal\|fast]`，缺省沿用 `--profile`/`--plan` 的 `pace`；`--mode sd26` 不执行 `--sapi`，SD2.6 档 3 走 `shotlist.py --sapi` 预检）；`pace="fast"` 纸面宽松上限按 `5.5 字/s`、`4.2 词/s`（实演仍控 `≤3.8 词/s`，见 [ACTING_CRAFT.md §五.3](../references/ACTING_CRAFT.md)），`--sapi` 走 `Rate=2` 附 `cost=0` 复核；未传 `--sapi` 时超 `1.0–1.5×` 步窗扣 `6` 分、超 `1.5×` `veto`；非中英（含日/韩/纯数字）自动保守估算并记 `advisories` |
| `--speech-norm SRC=DST` | 口语数字/同音归一化（与 `plan.speech_norm` 同步） |
| `sd20_lint.py --mode sd26` / `--svg --plan` | 校验 SD2.6 全模态句柄/四符号/硬限并支持 `--html-out` 单源直出离线 HTML（复用 [HTML_TEMPLATE.md](HTML_TEMPLATE.md) §6/§7，支持 `--thumb-dir`/`--svg-dir`/`--force` 与 `--html` 逐字节同源复验）；`--svg [--plan] [--strict-svg]` 核对俯视 SVG 与计划单元号/镜号/时长一致（`--strict-svg` 将越界/重叠/未用 `<defs>` 升为硬错误）；SD2.0 草稿宽松检查加 `--loose` |

## 二、JSON 字段契约（全层白名单键校验，未知键直接 `veto`；入口深拷贝不改原对象）

### 1. 顶层与平台配置

| 维度 | 关键字段与默认值 |
| :--- | :--- |
| **必填** | `title`, `model`（`"neutral"` \| `"Seedance 2.0"`）, `ratio`（`neutral` 宽银幕可写 `2.39:1`、投放映 `21:9`；SD2.0 用 `21:9`）, `seconds`, `scenes`, `assets`, `voices`, `beats`, `units` |
| **通用可选** | `medium`（`photoreal`/`stylized3d`/`2d`/`painterly`/`stylized`）, `fps`（`"24fps"`\|`24`）, `no_music`（`true`）, `pace`（`"normal"`\|`"fast"`）, `dialogue_rule`, `speech_norm`, `span: [起始唯一原文, 结束唯一原文]`, `montage_order: true`（跨场平行/交叉蒙太奇打乱原文时序时启，仅豁免单调游标，仍守逐字闭合与唯一归属）, `post_nodes: [{shot, unit, type, spec, handoff}]`（输出 Markdown 台账，严禁入可复制提示词）, `proposal_only: true`, `object_only`, `strict_style`, `notes`, `frontmatter`, `profile_required` |
| **`neutral`（HappyWan 硬限）** | `min_seconds: 2`, `max_seconds: 45`, `max_total_refs: 70`, `max_slots: [50, 10, 10]`, `max_chars: 25000`, `ref_syntax: "index"`（可选 `"at"`）, `micro_acting_mode: "inline"`（默认弹性融演：核心近景仍可填 `acting`，其余镜可省略并融入 `action`；真人/3D `≥3.0s` 近景/特写画内对白与多人镜省略时发 `cost=0` 复核，2D/`fast` 豁免；需全镜强制分列可设 `"separate"`；凡填 `acting` 均输出纯净 `微表演细节：`）, `require_style`（三态：无 `--profile` 默认 `false`、传 `--profile` 默认 `true`；`false` 且非 `proposal_only` 仍必含 `unit.style` 与显式 `音频：`/`音乐：`，`true` 启 10 字段严检）, `integer_unit_seconds: false`（投产建议 `true`）, `pairs: [[a, b]]` |
| **Seedance 2.0** | `max_seconds: 15`, `max_chars: 5000`, `max_slots: [9, 3, 3]`, `max_total_slots: 12`；正式计划默认 10 字段严检（仅 `proposal_only: true` 或 `strict_style: false` 放宽） |

### 2. `beats[]`、`assets`、`voices`、`scenes`

- **`beats[]`**：`id, scene, quote`（按剧本顺次逐字摘录、不重叠）；有台词补 `speaker, line`（原词原标点不翻译；剧本 `>`+反引号识为锁字对白）。每条 `id` 唯一归属一镜，跨镜延续写 `continues`。
- **`assets` / `voices`**：键为固定简称；值含 `kind`（`image`/`video`/`audio`）、`lock`（绑实图者聚焦当场入画可见特征与动态状态）、可选 `unit_locks`（按 `unit_id` 裁剪）、`voice_desc`、`details`、`conflicts`、`text_only_reason`；有文件加 `file`（禁空白与 `@`）与 `role`（音频加 `for` 指说话人）。`voices` 记固定声线，挂音频填 `（参考音色）`。`neutral` 绑音频自动标 `（参考音频N）`，无音频角色声线并入头部角色锁（`；声线：...`）；SD2.0 无音频声线自动补中文括号。换装另建资产名；动态开合/干湿/持有人入 `in`/`out`。
- **`scenes`**：键为场次号，值含 `where, look, asset, opening`；常规叙事填 `conflict, turn`，诗意/氛围场可改填 `mood`、`sensory_contrast`。同场跨单元自动续接；`S1→S2→S1` 回切默认续接前次离场末态（仅重置回初始态时单元设 `reset_scene: true`）；跨场填 `transition` 与 `carry`（未入 `carry` 的同名状态突变记 `cost=0` advisory）。

### 3. `units[]` 与 `shots[]`

- **`units[]`**：必填 `id`（连续 `U-01...`）, `scene, seconds, layout, shots`；可选 `plot_overview`（仅人工单元头）、`plan_b`（单元级高危拆拍预案，仅入 Markdown 与离线 HTML 备注，绝不入可复制提示词）、`blocking_svg`（`.svg` 路径字符串或 `{file, caption}`；内部调度蓝图，经 `--html-out` 离线内嵌于各单元 `首尾态与轴线` 位默认展开并支持点击放大，严禁入提示词与上传清单）、`object_only: true`（省 `皮肤：`/`表演：` 并写清单标注）、`one_shot: true|false`（`neutral` 单镜 `≥8s` 默认注 `单镜头连续拍摄（one-shot，全程无剪辑）。`）、`extra_scenes`、`reset_scene`、`transition`、`carry`、`style`（10 字段见 [STYLE_BLOCK.md](../references/STYLE_BLOCK.md)；配 `--style` 时可用字典，模板末行含 `<时长>秒。<画幅>。`）。`layout` 见 [SPATIAL_BLOCKING.md](../references/SPATIAL_BLOCKING.md)，`neutral` 以 `（...）：` 起头自动补 `空间布局`。
- **`shots[]`**：

| 分组 | 字段与校验要点 |
| :--- | :--- |
| **光学与构图** | `[核心必填]` `owns`（纯续镜 `[]` 配 `continues`，或设 `visual_insert: true` 的无对白视觉插镜可省）, `seconds`, `size`（10 标准景别：`大远景/远景/全景/中全景/中景/中近景/近景/特写/大特写/微距`）, `angle`（`过肩`/`俯拍` 写此）, `composition`（`neutral` 原样保留）, `move`, `focus`（`move` 已含明确焦面变化如“稳停深焦”“由…移焦至…”时 `focus` 可留空；否则 `focus` 以谓语 `跟焦…`/`锁焦…` 起头亦可免拼「，焦点落在…」）, `reason`, `purpose`（非空且 `≠reason`）, `light`；`[条件必填]` `center: [x,y]` 与 `heights: [low,high]`（仅 `9:16` 写实/3D 必填，非 `9:16` 或非写实可省，显式传入时仍校验 `0–100` 与 `high>=low`；9:16 边缘提示不变，凡显式传入 `heights` 时全画幅均执行紧景别静态高差 `>1m` 校验）, `lens`（实拍/3D 须含正焦距与正光圈；非写实可省）, `cut`（非末镜必填）；`[按需可选]` `continues`（L-cut / 跨镜续演前镜已归属节拍）, `j_cut`（真 J-cut 声先画后预铺含对白节拍，须由严格后续镜 `owns` 归属，不可用于已归属节拍或 `visual_insert`，仍守逐字闭合）, `visual_insert: true`（无对白视觉插镜免绑 `beats`）, `intentional_repeat: true`（有意同构时设）, `plan_b`（高危复合镜拆镜覆盖预案，仅入 Markdown 与离线 HTML 备注，绝不入可复制提示词） |
| **投影与轴线** | `[核心必填]` `visible`, `axis`（同轴相邻镜复用一致串）, `screen`（`左/中/右`；居中、子集 `左/右↔中` 与同轴单人/同侧多人短边构图——仅单主体或同侧多人均配画外同向水平 `looks`，过肩虚焦前景仅登 `visible`——入 `advisories`，其余无依据 `左↔右` 翻转硬阻断）；`[条件必填]` `projection: {gate_mm, points: [[x,y,z],...]}`（仅 `--profile` 光学多人镜必填；横/方按宽、竖按高算视场，可显式设 `sensor_w_mm`/`sensor_h_mm`/`gate_axis`，见 [CINEMATOGRAPHY_AND_LIGHTING.md §一](../references/CINEMATOGRAPHY_AND_LIGHTING.md)）, `moved`/`screen_end`（换边或镜内改位时填）, `bridge`（换场/过轴/有意越轴动机）；`[按需可选]` `offscreen`（纯文字画外角色自动补声线且同单元免重）, `detail`, `looks: [[谁,看谁,方向]]`（支持八向与 `镜中`） |
| **状态与步序** | `[核心必填]` `out`（同键集，变键在对应步填 `changes`）, `steps[]`（每步必填 `action`，非末步填 `until`，末步缺 `until` 按镜长自动闭合；镜内绝对秒点须落在本镜 `[start, end]`；有意留 `≥0.8s` 句后停顿或无声反应时拆为发声步与尾静步）；`[条件必填]` 步内 `speech: [id, 原话]`、`changes`；`[按需可选]` `in`（默认承接上镜 `out` 可省）, 步内 `from`（抢话重叠 `≤1.2s`，`0.5–1.2s` 入 `advisories`）、`pace`、`sfx`（静默省）、`delivery`（动作在台词中/后时在 `action` 写 `{speech}`） |
| **表演与切点** | `[条件必填]` `faces` 与 `acting: {角色简称: {cue, response}}`（大远景/远景/全景/无对白中全景、背影/遮面/局部/主观、`<1.5s` 无对白或填 `no_face_reason` 时可 `faces: []`；`inline` 融演且动作栏已写明表演时可省 `acting`，详见 [ACTING_CRAFT.md](../references/ACTING_CRAFT.md)）；`[按需可选]` `no_face_reason`、`read_point`（仅需强保焦内清晰的关键物证或文字特写选填，用 2–4 字短锚词，须同现于 `composition` 及 `focus`/`move`）、`cut_on`（单元非末镜按需填，含明确剪辑词保留，余按硬切）。报告分 `veto`（阻断）/ `revise`（扣分）/ `advisories`（`cost=0`） |

> 边界：单单元默认对应单一主场景且 `beats[]` 按序线性归属；需打乱原文顺序做多场平行/交叉蒙太奇时，在对应单元填 `extra_scenes` 并在计划顶层设 `montage_order: true`（仅豁免单调游标，仍守逐字闭合与唯一归属），或走档 1 / 2.6 原生起草（`sd20_lint.py --mode sd26 --script --montage-order`）。

## 三、连续性、静动分层与 `--profile` 锁定

- **跨单元自洽 vs 单元内续接**：各单元首镜无跨段记忆，必须自洽复写站位、姿态与道具，禁写 `承接上单元`/`沿用前段`/`承接上镜`（硬阻断）；单元内镜头 2+ 可自然顺接余势。
- **静动分层**：静态站位、初始朝向与前景肩缘写 `机位：`；`动作：` 与微表演以实景目标和人物自身左右写时间轴变化——静止凝视写实景落点或“目光未移”，仅眼球转移、头部转动、身体位移与画外声光入射按实际幅度写动态方向矢，不因避免方位词而强加转头或冗余动作。
- **`--profile mise.sd20.json` 强校验**：含 `version` 时必配 `--style`（YAML `version:` 精确相等）及 `plan.frontmatter` 八键（`doc_id, stage, status, version, last_updated, upstream_sources, downstream_targets, canon_locks`）；含 `file` 资产必配 `--ledger` 竖线表；实拍多人镜必填 `projection`；未绑文件资产补 `text_only_reason`；`profile.sapi=true` 且有台词必带 `--sapi`；`units[].style` 可为键对应 `[占位键]` 的字典另加 `技术与物理`、`音频`。
- **交付隔离**：编译输出分镜表、上传清单、可复制视频词及报告 `craft_summary`；Markdown 末尾附 `导演视听多样性体检`、`资产-镜头反向依赖表`、`跨集末态交接单` 与 `POST_NODES` 台账，全部与可复制视频提示词隔离。

<!-- provenance: mise-director v1.3.0 | Author: AuteurKit | License: MIT | Source: https://github.com/AuteurKit/mise-director -->
