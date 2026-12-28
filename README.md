<div align="center">

![场度 · Mise — AI 电影导演与视听制片技能包](assets/banner.svg)

<br/>

![Version](https://img.shields.io/badge/MISE-v1.2.0-2454ff?style=flat-square&labelColor=0f1218)
![Engines](https://img.shields.io/badge/ENGINES-Neutral%20%7C%20Seedance%202.0%20%7C%202.6-0f766e?style=flat-square&labelColor=0f1218)
![Python](https://img.shields.io/badge/PYTHON-3.10%2B%20Stdlib-334155?style=flat-square&labelColor=0f1218&logo=python&logoColor=white)
![License](https://img.shields.io/badge/LICENSE-MIT-1e293b?style=flat-square&labelColor=0f1218)

<br/>

[为什么用它](#为什么是电影导演-skill而不是普通提示词模板) · [快速开始](#一快速开始30-秒上手) · [协作节奏](#二协作节奏ai-什么时候自己做什么时候停下来问你) · [核心能力与交付物](#三核心导演能力与交付物) · [本地校验与边界](#四本地校验诚实边界与常见问题) · [仓库索引](#五仓库结构与核心索引)

</div>

> **让 AI 智能体以电影导演的方式思考、调度并交付可投产分镜。**
>
> **场度 · Mise（`mise-director`）** 是一套面向 AI 影视创作的开源导演技能包（Agent Skill）。装入支持 `SKILL.md` 的智能体后，它能把剧本或创意拆解为可执行的多镜分镜表、纯净视频提示词、角色/场景/道具视觉设定卡、俯视走位图（SVG）与零依赖离线 HTML 制片工单，并在关键创作分叉点停下来与你对齐方向。
>
> *定位边界：本技能专注导演构思、资产设计、分镜编译与本地质检，**不内置视频生成模型、API 账号或付费额度**，也不会在未经你授权时自动发起生成消费。*

---

## 为什么是“电影导演 Skill”，而不是普通提示词模板？

普通 AI 写视频提示词，往往只给一句听起来“很像电影”的形容词，进剪辑台立刻穿帮；`mise-director` 先建立真实机位、轴线、光向、表演与发声窗口，再编译出模型能稳定执行的分镜提示词：

| | 常见普通提示词 | 使用 `mise-director` 后的单镜输出（节选） |
| :--- | :--- | :--- |
| **写法对照** | `电影感近景，女生林夏在雨夜门厅紧张地听老人说话，画面高级，唯美光影，情绪拉满，8K，超写实。` | `[5.8-9s] 镜头2`<br>`机位：50mm标准定焦，F2.0浅景深，同侧齐眼过肩侧拍近景，前景画右带极窄暗影门框，林夏居画左胸口以上面向画右静听暗影回应。`<br>`摄影机运动：固定机位，焦点落在暗影回应时林夏警觉微收的双眸。`<br>`背景与光影：门缝暖光斜拂过林夏眼底映出一线眼神光，后方深木门厅沉入冷暗柔影。`<br>`动作：①5.8至9秒画内林夏双唇闭合静听暗影回应，画外陈伯（低沉浑厚老年男中音）低声应答：“放心，东西已经封好了。”（音效：木门合页低沉轻响）`<br>`微表演细节：`<br>`- 林夏：听见东西已经封好了瞬间，紧绷眉峰微不可察地一松，胸腔轻缓吐出一口气。` |
| **结果差异** | 情绪空洞、谁在张嘴说台词不清、换镜即越轴、不同镜头风格漂移。 | **机位与 180° 轴线成立**、**画外音不诱发听者错口型**、**微表演匹配景别且不与动作复读**、**全剧光影媒介稳定继承**。 |

---

## 一、快速开始（30 秒上手）

### 1. 安装技能（零第三方依赖）

全部校验脚本仅使用 **Python 3.10+ 标准库**。将仓库克隆或解压到你所用 AI 智能体的技能目录即可（保持目录名为 `mise-director`）：

```bash
# 克隆至智能体 skills 目录（路径随工具而异，如 ~/.claude/skills/ 或 .agents/skills/）
git clone https://github.com/AuteurKit/mise-director.git
```

安装后智能体会读取 [SKILL.md](SKILL.md) 自动激活，直接用自然语言对话即可，无需背诵命令或专业术语。

### 2. 你最少需要提供什么？

- **最少只需提供**：一段剧本、一个故事想法，或想修改的镜头说明。
- **可留给 AI 自主判断**：景别、焦段、机位、运镜、表演细节、切点与声音设计——不需要你提前写拍摄参数。
- **可选补充（有就顺手带上）**：目标视频平台（未说明默认走通用 `neutral`）、画幅（9:16 / 16:9 / 2.39:1）、期望画风（真人实拍 / 2D 动画 / 3D 等）、本地参考图/音色目录，或硬性时长上限。

### 3. 按你的起点直接复制开聊

| 你的起点 | 直接这样说 | 智能体会做什么 |
| :--- | :--- | :--- |
| **只有一句话创意** | “我想拍个 3 场短剧：失忆修表师发现每块怀表都停在自己出事那分钟，最后发现寄表人是十年前的妹妹。帮我做分镜。” | 先交精简分场剧情与节拍梗概，**等你确认故事走向**后再进导演流程 |
| **单场完整剧本（快出）** | “用默认流程，16:9 横屏，无参考图，按下面剧本做完整分镜和视频提示词：[粘贴剧本]” | 自主完成导演构思、空间与语速校验，直接交付分镜表与可复制提示词 |
| **多场 / 长剧集投产** | “这是三场连戏剧本 [粘贴剧本]，准备按长剧投产并建主角和场景资产，帮我启动。” | 先给**导演定调与画风方案（暂停 1）** → 资产锁卡 → 交付**首单元校准稿（暂停 2）** → 冻结后全量展开 |
| **已有本地素材 + 离线工单** | “9:16 竖屏，素材在 `./assets`（C01林夏.png、S01地铁.png、林夏.mp3），做完分镜并导出离线 HTML 工单。” | 核对实盘文件、按上传序 1:1 绑定句柄，单源输出 Markdown 与离线 HTML 制片台 |
| **单独做角色 / 场景 / 道具设定卡** | “帮我给 31 岁急诊女医生沈青设计定妆照提示词，刚结束通宵手术，无参考图。” | 显式提案画风底盘，输出可直接生图的 `3:4` 定妆词与交接卡，等你回传定妆图后再出四视图 |
| **续做下一集（已有项目）** | “沿用 EP01 的画风底盘、人物设定和结尾末态，继续制作 EP02：[粘贴剧本]” | 自动继承已锁定的画风、全局资产号与跨集末态，不重复追问已拍板参数 |
| **局部单镜返工 / 实片修词** | “U-02-S02 画面太远看不清林夏表情，只把这镜改成 85mm 近景并放慢停顿，其余保持不变。” | 仅修改目标镜头并核对邻镜连戏，不重做整集、不强建 SVG 或 HTML |

> **常用节奏控制口令**：想省去中途确认可加一句 **“按你构思直接全出，不用中途确认”**；单场戏也想先对齐创意可加一句 **“先给导演阐述和画风方向，确认后再出分镜”**；暂不出图可说 **“先走纯文字分镜，暂不建图”**。

---

## 二、协作节奏：AI 什么时候自己做，什么时候停下来问你？

`mise-director` 不会每步弹问卷打断你，而是按任务体量分层推进，**由 AI 提出有明确判断的主推导演方案，仅在返工成本最高或触及红线的节点停笔等你拍板**（完整协议见 [SKILL.md](SKILL.md)）：

- **轻量直出 / 局部修改**（单镜改稿、实片单轴修词、单段 15–45s 氛围短片）：**0 次主动暂停**，直改目标镜头并核对邻镜连戏后交付。
- **标准单场分镜**（单场戏、无多集资产库）：**默认连续交付**；仅当画风介质或叙事基调高度模糊且你未要求直出时，轻量对齐一次大方向。
- **完整剧集投产**（多场/多集、锁定配置或需建资产库）：**全流程最多 2 次主动创作暂停**——
  1. **G1 · 立项与导演定调**：合并未定的平台/画幅/媒介/配乐，给出主推导演阐述、全剧视觉底盘与资产路线建议（先锁视觉资产还是先走纯文字分镜），确认后动工；
  2. **G2 · 首单元冻结校准**：先交付单元 1 校准稿（空间复杂时同步附俯视 SVG 走位图）即**停笔等待**，确认冻结后保持单元 1 不变，再按同一基准全量展开剩余单元。

| 触发类型 | 何时会停下来问你 | 你的回应方式 | 能否用“直接全出”跳过？ |
| :--- | :--- | :--- | :--- |
| **主动创作闸口（G1 / G2）** | 长剧立项定调（G1）；长剧首单元校准冻结（G2）；单场核心画风/基调高度不明确 | 回复“确认继续”、提出局部修改（AI 仅改受影响处并明示改动/保留再确认），或部分确认授权续行 | **可以跳过**（文首会标明所用的暂定假设） |
| **粗纲先定剧情** | 你只给了未成型的一句话故事或叙事粗纲（缺可拍分场与台词） | 确认或微调简短分场剧情梗概 | **可以跳过**（明言“按你构思直接全出”） |
| **实图物理依赖** | 角色定妆照 → `3:4` 四视图、场景/道具母版 → 反打/状态变体，需你生成并回传基准图 | 回传基准实图供目视核验，或告知改走纯文字分镜 | **不可跳过**（无基准实图绝不伪造绑定路径） |
| **平台、原词、时长与止损红线** | 请求了未收录平台；剧本冲突或需删改原词；实装超你锁定的时长 `>5%`；修改已批站位/核心道具/拆镜方案；资产同缺陷重出 1 次或实片同失败轴连修 2 次未解 | 在给出的独立方案中拍板（如选平台、拆单元、放宽时长、亲自改台词或换替代方案） | **不可绕过**（守住剧本保真与生成可靠性） |

<details>
<summary>展开查看完整多轮协作示例（从多场剧本 → G1 定调 → 人物双轨锁图 → G2 首单元冻结 → 最终交付）</summary>

> **你（第 1 轮）**：这是两场连戏剧本（1-1 雨夜旧钟表店、1-2 店门外），准备按剧集投产，主角是 38 岁修表师沈岸，目标平台 Seedance 2.6（16:9），先帮我定方向和主角形象再做整套分镜。
>
> **智能体（⏸️ G1 · 立项与导演定调暂停）**：
> 已闭合剧本节拍与停表道具状态链，提出主推导演方案（冷峻克制、先静后动、1-1 以柜台纵深固定框立稳压迫感，1-2 切贴身跟拍）：
> - **推荐视觉底盘**：真人实拍 · 干净数字电影（冷灰雨夜配局部暖台灯，保留自然哑光肤质与细纹；若偏好更柔厚暗部，可选胶片底盘并在视频段统一叠极细颗粒）。
> - **资产路线建议**：先锁主角沈岸（定妆照 → `3:4` 四视图）与旧钟表店场景母版，再进分镜。
> **⏸️ 等待确认**：导演定调、画风底盘与“先锁资产”路线是否认可？确认后我先出沈岸定妆照提示词。
>
> **你（第 2 轮 · 确认并提局部要求）**：认可，选干净数字电影。沈岸穿深棕旧帆布工装外套、右眉尾有浅旧疤，先出他。
>
> **智能体（⏸️ 实图依赖 · 交付定妆词等待回传）**：
> 已锁定干净数字电影底盘，输出沈岸 `3:4` 单人定妆照提示词（通过 `character_asset_lint.py` 0 报错）与框外 5 行交接卡。
> **⏸️ 等待回传**：请你出图并目视确认后回传定妆图（如 `./assets/C01沈岸_定妆.png`），我再据此生成 `3:4` 四视图角色设定卡；若暂不出图也可告知改走纯文字分镜。
>
> **你（第 3 轮 · 回传定妆图）**：定妆图满意，已放 `./assets/C01沈岸_定妆.png`，出四视图。
>
> **智能体（⏸️ 实图依赖 · 交付四视图词等待回传）**：
> 已核验定妆图并严格延续骨相、帆布外套与右眉尾浅疤，输出以定妆图为 `图1` 的 `3:4` 2×2 四视图角色设定卡提示词。
> **⏸️ 等待回传**：生成并回传四视图（如 `./assets/C01沈岸_四视图.png`）后，我将其锁入全局资产号并先出单元 1 校准稿。
>
> **你（第 4 轮 · 回传四视图）**：四视图确认，已放 `./assets/C01沈岸_四视图.png`，继续出分镜。
>
> **智能体（⏸️ G2 · 首单元冻结校准暂停）**：
> 已锁定 `C01沈岸_四视图.png`（旧钟表店场景按当前授权暂以纯文字推进），先交付**单元 1（场 1-1，15s · 3 镜）校准稿**与柜台同侧俯视 SVG 走位图（已过脚本校验，**暂未展开单元 2**）：
> - 镜 1（0–4s）50mm 斜俯近景推表 → 镜 2（4–10s）85mm 过肩拍沈岸低声原词 → 镜 3（10–15s）85mm 反拍听者静盯湿袖口。
> - *(附 Seedance 2.6 全模态参考提示词；另附可选建议：正式精出前可先用 Flash 低成本试拍节奏)*
> **⏸️ 等待确认**：单元 1 的镜头节奏与冷暖光比是否满意？确认冻结后我保持单元 1 不变，展开单元 2 并输出完整离线工单。
>
> **你（第 5 轮 · 放行收尾）**：节奏很稳，单元 1 冻结，把单元 2 补齐并导出离线 HTML 工单。
>
> **智能体（✅ 最终交付 · Tier A）**：
> 保持已冻结的单元 1 逐字不变，承接场 1-1 离场末态补齐单元 2，完成 `shotlist.py` 与 `sd20_lint.py --mode sd26` 校验并导出离线 HTML 工单（当前为 **Tier A · 可直接提交生成**）。

</details>

---

## 三、核心导演能力与交付物

```mermaid
flowchart LR
    In["你的输入<br/>一句话创意 · 完整剧本 · 本地素材 · 单镜返工"] --> Core["场度 · Mise 导演内核<br/>剧作意图 · 光学与 180° 轴线 · 表演与四层声场 · 跨画风资产"]
    Core --> P["三平台精准编译<br/>neutral (默认) · Seedance 2.0 · Seedance 2.6"]
    P --> Gate["本地确定性校验<br/>shotlist.py · sd20_lint.py · character_asset_lint.py"]
    Gate --> Out["按需交付成果<br/>可复制视频提示词 · 视觉设定卡 · 俯视 SVG 调度图 · 离线 HTML 制片台"]
```

- **导演叙事与物理成立的镜头**：先立戏剧价值翻转、信息差机制与动态光色曲线，再落机位与切点；实拍/3D 校验焦段、光圈与横竖屏视锥容纳度，支持短边构图、三人三角换轴、Z 轴纵深、无对白慢节奏与一镜到底；复杂空间自动绘制精确张角的**俯视 SVG 调度图**并与分镜号/时长自动对账。
- **真人感表演与四层声音叙事**：按景别与焦面匹配微表演粒度（远景看姿态剪影，焦内近景/特写才进眼颌唇呼吸，不强塞、不复读动作）；按情绪分级核对真实发声语速（Windows 下支持系统 SAPI 语音测速），支持 L-cut / J-cut 声桥与听者闭唇保护；以前景拟音、房间混响、画外世界与环境声床四层组织声音。
- **跨画风解耦的视觉资产体系**：严守文化真值无默认，原生适配**真人干净数字电影 / 真人极细有机胶片 / 风格化 3D / 2D 动画漫剧 / 厚涂概念绘画**五档介质；人物采用五轴群像分化 + **Track A 定妆照 → Track B `3:4` 四视图**双轨，场景与道具按空间/高宽比建母版并支持反打与状态派生。
- **「曜石克莱因」离线 HTML 制片台与连续性接轨**：跨场回切（`S1 → S2 → S1`）自动承接离场状态，模型易糊的密集屏幕字/封条细字留净面并归入独立后期合成台账（不污染提示词）；`neutral` 与 Seedance 2.0 可由 `shotlist.py --html-out` 单源直出零外链离线 HTML 工单（暗色曜石 / 日间宣纸双主题、内联缩略图、逐字节同源一键复制坞）。

### 三平台原生适配速览

同一套导演构思按目标投放平台编译为纯净单一语法（详细容量上限与字段规范以 [SKILL.md](SKILL.md) 为唯一真值）：

| 目标平台 | 适用场景 | 核心语法与工作流特征 |
| :--- | :--- | :--- |
| **`neutral`（默认 · 参照 HappyWan）** | 跨模型通用母稿、长时长自由叙事（最高 `45s`）、探索短片与时间戳局改 | 上传序号绑定（`参考图N`/`参考音频N`）、中文引号对白、无 `⚠️` 纯净多行 `微表演细节：`、`shotlist.py` 单源编译并直出离线 HTML |
| **Seedance 2.0** | 强定时节拍控制的精准多镜/单镜叙事（`4–15s`） | `@文件名去后缀` 七段定时结构 + 10 字段正交风格锁、对白 `{...}` / 音效 `<...>`、`shotlist.py` + `sd20_lint.py` 双校验 |
| **Seedance 2.6 · 全模态参考（Omni Reference）** | 多模态图/视/音协同参考与高精长片段（`4–30s`、`24fps`、支持独立传音频） | **Flash 低成本试拍 → 旗舰精出**；官方 `@图片N`/`@视频N`/`@音频N` 与 `()`/`<>`/`{}`/`【】` 四符号；先经 `neutral` 验节拍，再过 `sd20_lint.py --mode sd26` 机检 |

---

## 四、本地校验、诚实边界与常见问题

### 1. 本地校验与打包命令（纯标准库，Windows PowerShell 5.1 兼容）

智能体交付前会自动执行对应脚本，你也可在技能根目录随时手动复核：

```powershell
# 运行全部自动化回归与仓库完整性测试
python -X utf8 -B scripts/shotlist_tests.py

# 编译 neutral 分镜、调用 Windows SAPI 测速并单源导出离线 HTML 工单
python -X utf8 -B scripts/shotlist.py evals/neutral_happywan_sample.json --source evals/neutral_happywan_sample.txt --sapi --html-out workorder.html --force

# 校验 Seedance 2.6 全模态参考提示词（另支持 Seedance 2.0、--html 与 --svg --plan 对账）
python -X utf8 -B scripts/sd20_lint.py --mode sd26 evals/sample_sd26_prompts.md

# 校验人物资产提示词（单卡 track_a / 四视图 track_b / 多人防同质化 batch）
python -X utf8 -B scripts/character_asset_lint.py --mode track_a|track_b|batch <file|->
```

### 2. 三层交付成熟度与已知局限

本技能明确区分**静态文本校验通过**与**真实成片达标**（见 [FINAL_QUALITY_GATE.md](references/FINAL_QUALITY_GATE.md)）：

- **Tier A（可直接提交生成）**：剧本闭合、参考路径与语法门禁通过，可进入抽卡试拍。
- **Tier B（生成素材可直接剪辑）**：实片经人眼核验口型、轴线、光色与剪辑缓冲，切点顺接。
- **Tier C（可直接成片）**：完成 NLE 精剪、后期文字合成、对白精修、声场配乐混音与调色。

**已知边界**：① 脚本门禁无法替代导演审美与三维物理常识终审；② 静态参考图是否畸变、多指、反字以及实片抽卡质量必须人工目视验收；③ `--sapi` 语音测速仅支持 Windows，macOS / Linux 省略该参数会自动切换为纸面语速核算并提示人工复核停顿；④ 离线 HTML 为单次静态编译产物，修改分镜后需重新运行 `--html-out` 同步。

<details>
<summary>展开查看常见问题与实片返工速查（5 问）</summary>

1. **续写下一集或新场次时，怎么避免 AI 反复问画风和平台？**
   在首轮直接指明沿用既有档案即可（如“沿用 EP01 的画风、资产台账与结尾状态，续做 EP02”）。已锁定的画风底盘、全局资产号与交接末态会自动向下游继承。
2. **实片生成后出现换脸、穿帮或动作节奏不对，怎么反馈最有效？**
   只需告诉 AI **具体镜号 + 看到的画面问题**（如“U-01-S02 脱外套后又回弹成穿外套”“U-02-S01 语速太赶”）。智能体会按单一失败轴做局部定点改词（支持时间戳局改的平台输出秒段局改指令），保留其余有效部分；同一问题连修两次未改善会主动止损并给出拆镜或换变体图方案。
3. **我只想快点看到完整分镜，不想中途停顿怎么办？**
   在首轮加一句“直接全出，不用中途确认”，AI 会跳过 G1/G2 连续完成交付，并在文首显式标出所采用的暂定假设，方便你事后按需微调。
4. **我不懂焦段、光圈和运镜术语，能用这个 Skill 吗？**
   完全可以。你只需像制片人或编剧一样描述剧情、情绪、画面感觉或想突出的重点（例如“这里要更有压迫感”“给对手一个克制的沉默反应”），具体的光学与机位调度由 AI 作为导演替你完成。
5. **macOS / Linux 环境能正常使用全部功能吗？**
   除 Windows 专属的 `--sapi` 本地语音测速外，所有编译、质检、SVG 对账、人物卡校验与离线 HTML 导出均基于 Python 标准库，跨平台完全一致。

</details>

---

## 五、仓库结构与核心索引

智能体唯一入口与路由见 **[SKILL.md](SKILL.md)**，JSON 编译契约见 **[templates/SHOTLIST.md](templates/SHOTLIST.md)**。

```text
mise-director/
├── SKILL.md       # 智能体唯一入口：任务分档、协作暂停边界、按需路由与三平台硬限
├── LICENSE        # MIT 开源许可（允许商业使用）
├── assets/        # 横幅 (banner.svg) 与 AuteurKit 深浅双主题签名
├── templates/     # 编译契约 (SHOTLIST.md)、曜石克莱因制片台 (HTML_TEMPLATE.md)、俯视调度母版 (BLOCKING_SVG_TEMPLATE.svg)
├── references/    # 21 份按需加载的导演、视听、表演、资产与三平台专业规范
├── scripts/       # 零依赖纯标准库编译与校验套件 (shotlist.py / sd20_lint.py / character_asset_lint.py / 自动化单测)
└── evals/         # 行为评测集 (evals.json) 与三平台黄金回归样本
```

<details>
<summary>展开查看黄金样例与 21 份专业参考规范目录（智能体会按当前任务自动按需加载，无需用户手动查阅）</summary>

#### 黄金样例与评测集（`evals/`）
- 平台中立完整编译样例：[neutral_happywan_sample.json](evals/neutral_happywan_sample.json) · [neutral_happywan_sample.txt](evals/neutral_happywan_sample.txt)
- 纯文本最小提案样例：[photo.json](evals/photo.json) · [photo.txt](evals/photo.txt)
- Seedance 2.0 / 2.6 提示词样例：[sample_sd20_prompts.md](evals/sample_sd20_prompts.md) · [sample_sd26_prompts.md](evals/sample_sd26_prompts.md)
- 全场景与交互行为评测集：[evals.json](evals/evals.json)

#### 导演、视听、资产与平台规范（`references/`）
| 领域 | 规范文档 | 核心职责 |
| :--- | :--- | :--- |
| **导演与视听** | [DRAMATURGY_MONTAGE_LAW.md](references/DRAMATURGY_MONTAGE_LAW.md) | 单集导演阐述、视觉主张四决断、信息差三机制、动态 Color Script、默奇剪辑六法则 |
| | [CINEMATOGRAPHY_AND_LIGHTING.md](references/CINEMATOGRAPHY_AND_LIGHTING.md) | 实拍/3D 光学视锥与焦段换算、运镜情绪谱系、六大实景布光支柱与镜长呼吸 |
| | [SOUND_NARRATIVE_AND_SCORE.md](references/SOUND_NARRATIVE_AND_SCORE.md) | 四层空间声场、主客观听觉视点、静默四形态、声学景别透视与配乐 Spotting |
| | [SPATIAL_BLOCKING.md](references/SPATIAL_BLOCKING.md) | 俯视 SVG 调度推演、规则 A/B、短边构图、三人三角换轴与 Z 轴纵深 |
| | [ACTING_CRAFT.md](references/ACTING_CRAFT.md) · [ACTING_LEXICON.md](references/ACTING_LEXICON.md) | 景别适配微表演、可演行动动词、听者反应、跨题材表演谱系与情绪分级语速 |
| | [ACTION_PHYSICS_AND_TRANSITIONS.md](references/ACTION_PHYSICS_AND_TRANSITIONS.md) | 五步物理事件链、重量力学、光影视差耦合与六类可执行切点 |
| **平台与密度** | [STYLE_BLOCK.md](references/STYLE_BLOCK.md) | 10 字段正交风格锁、四层继承边界与跨题材影调底盘对照 |
| | [PROMPT_PATTERNS.md](references/PROMPT_PATTERNS.md) | Seedance 2.0 七段精准定时结构、单点静态锁与口播规则 |
| | [SEEDANCE_26_PRODUCTION_SPEC.md](references/SEEDANCE_26_PRODUCTION_SPEC.md) | Seedance 2.6 全模态参考（Omni Reference）硬限、Flash→旗舰路径与多维控制 |
| | [PROMPT_DENSITY.md](references/PROMPT_DENSITY.md) | 单元切分启发律、状态与后期台账及三层交付成熟度 |
| **视觉资产** | [PROMPT_TEMPLATE_ASSET_EXPANSION.md](references/PROMPT_TEMPLATE_ASSET_EXPANSION.md) | 视觉资产共享总纲、`PROJECT_VISUAL_STYLE_PROFILE`、五档介质配置与验收锁卡 |
| | [CHARACTER_ASSET_DESIGN.md](references/CHARACTER_ASSET_DESIGN.md) | 五轴群像分化、Track A 定妆照与 Track B `3:4` 2×2 四视图角色设定卡 |
| | [SCENE_ASSET_DESIGN.md](references/SCENE_ASSET_DESIGN.md) | 按空间类型选视角的场景主母版、180° 正反打配套与跨时态衍生 |
| | [PROP_ASSET_DESIGN.md](references/PROP_ASSET_DESIGN.md) | 道具三问门禁、高宽比俯角选择、单卡/`1+2`/平拍与单幅状态变体派生 |
| | [ASSET_EXTRAS_OPTIONAL.md](references/ASSET_EXTRAS_OPTIONAL.md) | 纯英文资产模板与高调柔光偶像剧补充项（按需） |
| **质检与迭代** | [VERTICAL_WORKFLOW.md](references/VERTICAL_WORKFLOW.md) | 内部九步导演顺序、横竖屏构图判断与实片回看溯源 |
| | [FINAL_QUALITY_GATE.md](references/FINAL_QUALITY_GATE.md) | 脚本门禁三分流、导演人工终审 6 项清单与 Tier A/B/C 签核 |
| | [VIDEO_CONTINUITY_FIXES_CHECKLIST.md](references/VIDEO_CONTINUITY_FIXES_CHECKLIST.md) | 14 项跨镜连续性终审清单、五大高频故障上游正向修正与四级定损 |
| | [HELL_GRIND_ADAPTATION.md](references/HELL_GRIND_ADAPTATION.md) | 多集长剧资产版本追踪与实片证据单轴定点迭代 |
| | [PLAN_TYPES.md](references/PLAN_TYPES.md) | 中英文景别代码映射与离线 HTML 提示词栏元数据格式 |

</details>

> **作者归属与版本来源**：场度 · Mise（`mise-director` `v1.2.0`）由 **AuteurKit** 原创维护，官方来源仓库为 `https://github.com/AuteurKit/mise-director`；元数据与一致性校验以 [SKILL.md](SKILL.md) 及 `scripts/shotlist_tests.py` 为准，二次分发或派生请按 MIT 许可保留原署名与 [LICENSE](LICENSE)。

---

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

**Commercial use is permitted.** You are free to use, modify, integrate, and distribute this skill and its generated outputs in personal, studio, or commercial production workflows, provided that the original copyright notice and license notice are retained.

Copyright © 2026 **AuteurKit**. Provided "as is", without warranty of any kind.

---

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/signature-auteurkit-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/signature-auteurkit-light.svg">
  <img alt="AuteurKit" src="assets/signature-auteurkit-light.svg" width="300">
</picture>

</div>

<!-- provenance: mise-director v1.2.0 | Author: AuteurKit | License: MIT | Source: https://github.com/AuteurKit/mise-director -->
