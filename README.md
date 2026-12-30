<div align="center">

![场度 · Mise — AI 电影导演与视听制片技能包](assets/banner.svg)

<br/>

![Version](https://img.shields.io/badge/MISE-v1.2.1-2454ff?style=flat-square&labelColor=0f1218)
![Engines](https://img.shields.io/badge/ENGINES-Neutral%20%7C%20Seedance%202.0%20%7C%202.6-0f766e?style=flat-square&labelColor=0f1218)
![Python](https://img.shields.io/badge/PYTHON-3.10%2B%20Stdlib-334155?style=flat-square&labelColor=0f1218&logo=python&logoColor=white)
![License](https://img.shields.io/badge/LICENSE-MIT-1e293b?style=flat-square&labelColor=0f1218)

<br/>

[核心创作能力](#一核心创作能力从美术设定到导演台) · [快速上手](#二30-秒上手与协作方式) · [三平台适配](#3-三平台原生适配速览) · [校验与边界](#三本地校验诚实边界与常见问题) · [仓库索引](#四仓库结构与规范索引)

</div>

> **让 AI 像电影导演一样先做筹备，再写分镜。**
>
> **场度 · Mise（`mise-director`）** 是一套面向 AI 影视创作的开源导演技能包（Agent Skill）。它不只把剧本转成画面提示词，而是先替你统一**角色、场景与道具的视觉设定**，将潜台词落到镜头看得见的**微表演细节**，按真实光学张角画出**俯视空间调度图（SVG）**，再一键编译为带上传清单与纯净复制区的**离线 HTML 导演台**。
>
> *零第三方依赖（Python 3.10+ 标准库），原生适配 `neutral`（参照 HappyWan）、Seedance 2.0 与 Seedance 2.6 全模态参考；专注导演构思、资产与分镜提示词设计及本地质检。*

---

## 一、核心创作能力：从美术设定到导演台

### 1. 视觉资产设计：先统一人物与世界，再开镜

跨镜头换脸、同款制服脸盲、写实毛孔串进 2D 动画——多数画面穿帮在分镜之前就埋下了。`mise-director` 先锁定全剧画风介质（真人数字电影 / 真人胶片 / 风格化 3D / 2D 动画 / 厚涂概念五档解耦），再把人物、场景、道具拆成彼此呼应的视觉设定卡：

| 常见资产提示词 | `mise-director` 的美术构造思路 |
| :--- | :--- |
| **人物**：`42岁酷大叔，穿藏青外套，电影感，高级质感，8K，超写实` | 用具体物理构造替代空泛虚词：`微落肩人字纹重磅粗呢翻领，驳领折边轻磨发毛，领口第一颗暗棕角质扣未系、露出炭灰细坑条毛衣与浅灰立领内衬，左胸斜袋口半露做旧黄铜钢笔夹，与哑光扣件呼应`。多人同穿制服时先从骨相、体态、发缝、穿法磨损与个人标志物五维拉开辨识度。 |
| **多视角**：直接生成一套角色三视图，常出现脸型飘移或正面全身格脸崩 | 采用**双轨锁定**：先输出纯单一语言单段 `3:4` 单人定妆照提示词；你用外部生图模型出图验收为 `图1` 后，再沿用 `图1` 扩展 `3:4` 2×2 四视图设定卡，正面全身格默认从下巴下方裁去头脸（防下游视频模型串脸，亦可选全身审稿版），并自动完成格式与一致性预检。 |
| **场景 & 道具**：画一张氛围精美的壁纸，镜头一转无处放人、道具变形 | 场景按空间形态定视角（室内 3/4 微俯、狭长车厢回平视），保持空镜无人并留出人物走位净空，可同源派生 180° 正反打视角；核心道具按器物比例选俯角，剧情中的破损或污渍一律从定稿母版单幅派生，确保跨镜不穿帮。 |

![角色双轨设定实测：Track A 定妆照 → Track B 3:4 四视图一致性（由 mise-director 提示词经 GPT Image 2.5 实测生成）](https://raw.githubusercontent.com/AuteurKit/mise-director/docs-assets/preview-asset-consistency.jpg)

> *上图由 `mise-director` 提示词经外部生图模型（GPT Image 2.5）实测生成：从定妆照延展至四视图时，骨相雀斑、波浪发缝、领结、左襟黄铜徽章、侧/背面复古发夹及正面全身格无头裁切均严格守恒。*

<details>
<summary>展开查看同套视觉定调下的场景母版实测图（16:9 宏观外景空镜 · GPT Image 2.5 生成）</summary>

![雨夜悬崖古堡 · 16:9 宏观外景场景母版实测图](https://raw.githubusercontent.com/AuteurKit/mise-director/docs-assets/preview-asset-scene.jpg)

</details>

<details>
<summary>展开查看两段真实过检设定词切片（真人写实定妆 vs 2D 国风四视图）</summary>

- **真人写实单人定妆照**：
  > 3:4 竖版单人定妆肖像，平视近正面，取景从完整发顶到上胸，肩背挺直略向左微转……42岁男性，宽颧骨、方正偏宽的下颌角，自身左颧外侧有一颗淡褐色小痣。粗硬黑棕色短卷发，发缝偏自身右侧……电影剧组实拍棚拍定妆照质感，哑光皮肤质感，皮肤通透，柔和微高光过渡，近景受光处见细微皮纹、毛孔与下巴极浅胡茬，发丝成束自然可读，画面干净锐利。单人单幅。
- **2D 剧场版国风四视图**（自动切无透视平底与赛璐璐明暗二分，彻底剥离写实毛孔与影棚投影）：
  > 3:4 竖版 2×2 四视图角色设定卡……21岁东方青年女性，乌黑微粗中长直发、后脑半高马尾以暗青竹节配哑光铜箍发簪贯定；黛青细麻交领短褐配 4mm 浅赭细织边，自身左腰挂深棕牛皮方型墨斗袋、右小臂缚压纹皮护腕（正面与背面左右严格守恒）。纯色极浅米白无透视平底背景，均匀偏侧清朗平光，干净利落的赛璐璐明暗二分。

</details>

> *流程说明：`mise-director` 负责产出美术分化表、纯净生图提示词、自动文本预检与锁卡规范；实际出图与目视验收由你在偏好的外部生图模型中完成，确认回传后再锁入下游分镜参考。*

---

### 2. 微表演细节：把潜台词落到镜头看得见的反应

视频模型看不懂“她很紧张”或“他松了一口气”，写进提示词往往变成眼神空洞或僵硬假笑。`mise-director` 把抽象情绪转译为**触发瞬间 → 可见物理微反应 → 情绪余波**，重点刻画不开口听者的在场反应，并严格按景别克制分配——**远景看姿态剪影、中景顺时融演、焦内近景与特写才展开独立微表演，绝不每镜硬塞**。

**真实输出对照**（以下右侧为 `mise-director` 原样编译出的 `U-01` 双镜正文）：

| 普通 AI 写法 | `mise-director` 实际编译输出（`U-01` · `9s` 双镜正文） |
| :--- | :--- |
| 林夏放下怀表，很严肃地说：“在我回来之前，谁也别碰这表。”陈伯回答说已经封好了，林夏听完稍微放心了一点。 | **`[0-5.8s] 镜头1`**<br>机位：35mm广角定焦，F2.8中浅景深，矮柜外侧齐胸斜拍中景，林夏居画左面向画右矮柜，右手握沾雨铜怀表与矮柜台面居画中偏下。<br>摄影机运动：平稳缓跟半步至矮柜台面落定，焦点落在放落矮柜的铜怀表与林夏冷定侧脸。<br>背景与光影：门外冷蓝雨光勾亮林夏湿润发梢与表壳水珠，深处半掩书房门缝透出一线柔暖微光。<br>动作：①0至1.8秒林夏推门进屋上前一步，反手将沾雨的铜怀表稳稳轻放于门边矮柜台面（音效：铜壳轻触木面笃响与衣袖摩擦声）；②1.8至5.8秒收手抬头望向门廊深影，低声克制地字字交代，林夏（参考音频1）：“在我回来之前，谁也别碰这表。”话音刚落，指尖在湿凉表壳边轻停半拍。<br>**微表演细节：**<br>`- 林夏：放稳怀表抬眼望向暗影时，下颌微收、唇线绷直，话毕停半拍稳住视线。`<br>切点：嘱咐话音落定后半拍，硬切镜头2。<br><br>**`[5.8-9s] 镜头2`**<br>机位：50mm标准定焦，F2.0浅景深，同侧齐眼过肩侧拍近景，前景画右带极窄暗影门框，林夏居画左胸口以上面向画右静听暗影回应。<br>摄影机运动：固定机位，焦点落在暗影回应时林夏警觉微收的双眸。<br>背景与光影：门缝暖光斜拂过林夏眼底映出一线眼神光，后方深木门厅沉入冷暗柔影。<br>动作：①5.8至9秒画内林夏**双唇闭合静听**暗影回应，画外陈伯（低沉浑厚、克制稳重的老年男中音）沉稳笃定地低声应答：“放心，东西已经封好了。”随即门廊暗处传来推开书房木门的声响（音效：书房木门合页低沉轻响）<br>**微表演细节：**<br>`- 林夏：听见东西已经封好了瞬间，紧绷眉峰微不可察地一松，胸腔轻缓吐出一口气。` |

**同样支持多人潜台词反差与“不靠挤脸”的手头动作演戏**：
- **双人同镜反差**：说话者交出回执后松腕卸肩、视线稳落不急催促；未开口听者在听见关键词的瞬间*眼皮极轻一跳、喉结微动咽回话头、搭在杯耳的食指收紧半寸随即放平*。
- **物理业务顺时融演（省略微表演块）**：*“陈伯擦拭老花镜的动作在听见门外刹车声瞬间骤停半拍，镜布仍捏在指间；随后折好镜布放回桌角，抬眼扫向门缝，背脊随之挺直。”*
- **真实发声窗核算**：按题材情绪语速核算台词耗时（Windows 下支持系统语音实测口播净时长底线），给停顿与换气留足物理余量，避免逼出机械赶稿。

---

### 3. 俯视空间调度 SVG：把机位、轴线与光影画出来

复杂走位、狭小室内或多机位正反打，单靠文字极易左右翻转越轴，或架了长焦却在现实房间里退不开机位。遇到这类场次，`mise-director` 会先绘制可直接用浏览器打开的**俯视光影调度图（SVG）**，把空间、光学和镜头节奏一次性钉死在平面图上：

![雨夜书房 · 俯视光影调度图](https://raw.githubusercontent.com/AuteurKit/mise-director/docs-assets/preview-blocking-svg.png)

- **真实画门实算视锥**：按竖屏 `9:16`（`20.25×36mm`）或横屏 `16:9 / 2.39:1`（`36mm` 宽画门）实算 `35mm / 50mm / 85mm` 光学张角，动笔前先验证退距与前景遮挡是否物理成立。
- **一图对齐空间、轴线与光影**：同步标出角色起止位与动线、视线连线、橙色 **180° 安全轴**、冷暖实景光源方向，右侧列出各镜焦段、时长、机位距离、落焦与节奏变化。
- **图文自动对账**：产出的 SVG 会自动校验零内部标签泄露、零越界重叠，并与下游分镜的单元号、镜号和时长保持一致。

---

### 4. 离线 HTML 导演台：把全套成果装进不出错的工作台

分镜表、参考图序号、道具状态和视频提示词散落在聊天记录里，进制作时最容易漏传图或误把备注粘进生成框。`mise-director` 可由同一份结构化分镜单命令编译出**零外网依赖、双击即开的「曜石克莱因」离线 HTML 导演台**，直接发给团队任何人看片、核图、复制提示词：

![曜石克莱因离线 HTML 导演台 — 暗黑模式](https://raw.githubusercontent.com/AuteurKit/mise-director/docs-assets/preview-workorder-dark.png)

<details>
<summary>展开查看同源一键切换的「宣纸日间模式」（单元聚焦 · 展开上传清单与提示词正文，适配白天审稿与打印）</summary>

![曜石克莱因离线 HTML 导演台 — 宣纸日间模式（单元聚焦 · 上传清单与完整提示词展开态）](https://raw.githubusercontent.com/AuteurKit/mise-director/docs-assets/preview-workorder-light.png)

</details>

- **单源直出、逐字节同源**：`neutral` 与 Seedance 2.0 支持由结构化分镜单命令直出离线 HTML，自动将本地参考图压为内联缩略图（零外链），并校验复制区与终版提示词逐字节一致；Seedance 2.6 共用同套导演台版式并支持同源校验。
- **面向一线制片的阅读与施工交互**：顶部胶片进度条、镜号直达、台词检索与「全集通览 / 单元聚焦」切换；三大抽屉随时对照**资产库**、**状态链**与**质检签核**。
- **防错交付坞**：每单元底部收拢按序号对齐的**操作员上传清单**（支持逐项勾选）与一键复制区，后期文字台账与跨单元交接说明严格隔离在复制区外。

---

## 二、30 秒上手与协作方式

### 1. 零依赖安装与开聊起点

将仓库克隆或解压至你所用 AI 智能体的技能目录即可（保持目录名为 `mise-director`），智能体会自动读取 [SKILL.md](SKILL.md) 激活，直接用自然语言对话，无需背诵专业术语或命令：

```bash
# 克隆至智能体 skills 目录（或直接下载 Release 中的 mise-director.skill / mise-director.zip）
git clone https://github.com/AuteurKit/mise-director.git
```

| 你的起点 | 直接这样说 | 智能体会做什么 |
| :--- | :--- | :--- |
| **只有一句话创意** | “我想拍个 3 场短剧：失忆修表师发现每块怀表都停在自己出事那分钟，最后发现寄表人是十年前的妹妹。帮我做分镜。” | 先交精简分场剧情与节拍梗概，**等你确认故事走向**后再进导演流程 |
| **单场完整剧本（快出）** | “用默认流程，16:9 横屏，无参考图，按下面剧本做完整分镜和视频提示词：[粘贴剧本]” | 自主完成导演构思、空间与语速校验，直接交付分镜表与可复制提示词 |
| **多场 / 长剧集投产** | “这是三场连戏剧本 [粘贴剧本]，准备按长剧投产并建主角和场景资产，帮我启动。” | 先给**导演定调与画风方案（暂停 1）** → 资产锁卡 → **首单元校准稿（暂停 2）** → 冻结后全量展开 |
| **单独做资产设定卡** | “帮我给 31 岁急诊女医生沈青设计定妆照提示词，刚结束通宵手术，无参考图。” | 显式提案画风底盘，输出可直接生图的 `3:4` 定妆词与交接卡，等你回传定妆图后再出四视图 |
| **续集继承 / 局部单镜返工** | “U-02-S02 画面太远看不清林夏表情，只把这镜改成 85mm 近景并放慢停顿，其余保持不变。” | 仅改目标镜头并核对邻镜连戏，不重做整集；续集直接继承已锁定画风、资产号与结尾末态 |

> **常用节奏口令**：想省去中途确认可加 **“按你构思直接全出，不用中途确认”**；单场戏也想先对齐方向可加 **“先给导演阐述和画风方向，确认后再出分镜”**；暂不出图可说 **“先走纯文字分镜，暂不建图”**。

---

### 2. 背后的制片闭环与暂停边界

```mermaid
flowchart LR
    In["剧本 · 创意 · 本地素材"] --> Prep["导演阐述 · 画风锁定 · 资产建档"]
    Prep --> Design["俯视 SVG 调度 · 光学 · 微表演 · 四层声场"]
    Design --> Build["脚本门禁 · 纯净视频提示词 · 离线 HTML 导演台"]
    Build -. "实片回看 · 单轴定点返工" .-> Design
```

> 幕后连续性护栏同步覆盖文化真值隔离、四层空间声场、全剧道具状态链、后期文字隔离与跨场回切连戏。

`mise-director` 不会每步弹问卷打断创作，而是由 AI 拿出**主推导演方案**，按任务体量分层推进：**轻量直出/局改 0 次暂停**、**标准单场默认连续交付**、**完整剧集投产全流程最多 2 次主动创作暂停（G1 定调 / G2 首单元冻结）**：

| 触发类型 | 何时会停下来问你 | 能否用“直接全出”跳过？ |
| :--- | :--- | :--- |
| **主动创作闸口（G1 / G2）** | 长剧立项与导演定调（G1）；长剧交付首单元校准稿冻结前（G2）；单场画风或叙事基调高度模糊 | **可以跳过**（文首会标明所用的暂定假设） |
| **粗纲先定剧情** | 输入仅为一句话创意或叙事粗纲（缺少可拍分场与台词） | **可以跳过**（明言“按你构思直接全出”） |
| **实图物理依赖** | 角色定妆照 → `3:4` 四视图、场景/道具母版 → 反打或状态变体，需你回传基准实图 | **不可跳过**（无实图绝不伪造绑定路径） |
| **平台、原词、时长与止损红线** | 请求未收录平台；剧本冲突或需删改原词；实装超锁定目标时长 `>5%`；改动已批站位/道具/拆镜；资产同缺陷重出 1 次或实片同轴连修 2 次未解 | **不可绕过**（守住剧本保真与执行可靠性） |

<details>
<summary>展开查看完整 5 轮协作示例（G1 定调 → 人物双轨锁图 → G2 首单元冻结 → 最终交付）</summary>

> **你（第 1 轮）**：这是两场连戏剧本（1-1 雨夜旧钟表店、1-2 店门外），准备按剧集投产，主角是 38 岁修表师沈岸，目标平台 Seedance 2.6（16:9），先帮我定方向和主角形象再做整套分镜。
>
> **智能体（⏸️ G1 · 立项与导演定调暂停）**：
> 已闭合剧本节拍与停表道具状态链，提出主推导演方案（冷峻克制、1-1 柜台纵深固定框立压迫感，1-2 切贴身跟拍）与推荐视觉底盘（真人实拍 · 干净数字电影），建议先锁主角沈岸（定妆 → `3:4` 四视图）与钟表店场景母版。**等待确认后出沈岸定妆词。**
>
> **你（第 2 轮 · 确认并提局部要求）**：认可，选干净数字电影。沈岸穿深棕旧帆布工装外套、右眉尾有浅旧疤，先出他。
>
> **智能体（⏸️ 实图依赖 · 交付定妆词）**：
> 已锁定干净数字电影底盘，输出通过自动预检的沈岸 `3:4` 单人定妆照提示词与框外 5 行交接卡。**等你出图验收后回传定妆图（`图1`），再生成四视图。**
>
> **你（第 3 轮 · 回传定妆图）**：定妆图满意，已放 `./assets/C01沈岸_定妆.png`，出四视图。
>
> **智能体（⏸️ 实图依赖 · 交付四视图词）**：
> 严格延续定妆图骨相、帆布外套与右眉尾浅疤，输出以定妆图为 `图1` 的 `3:4` 2×2 四视图角色设定卡提示词。**等你回传四视图后锁入全局资产号并先出单元 1 校准稿。**
>
> **你（第 4 轮 · 回传四视图）**：四视图确认，已放 `./assets/C01沈岸_四视图.png`，继续出分镜。
>
> **智能体（⏸️ G2 · 首单元冻结校准暂停）**：
> 已锁定 `C01沈岸_四视图.png`（旧钟表店暂以纯文字推进），先交付**单元 1（场 1-1，15s · 3 镜）校准稿**与柜台同侧俯视 SVG 走位图（已过脚本校验，**暂未展开单元 2**），另附可选建议：正式精出前可先用 Flash 低成本试拍节奏。**等待确认冻结单元 1。**
>
> **你（第 5 轮 · 放行收尾）**：节奏很稳，单元 1 冻结，把单元 2 补齐并导出离线 HTML 导演台。
>
> **智能体（✅ 最终交付 · Tier A）**：
> 保持已冻结的单元 1 逐字不变，承接场 1-1 离场末态补齐单元 2，通过本地校验门禁并输出离线 HTML 导演台（标定当前处于 **Tier A · 可直接提交生成**）。

</details>

---

### 3. 三平台原生适配速览

同一套导演构思按目标平台编译为纯净单一语法，不跨平台混插标记：

| 目标平台 | 适用场景 | 核心语法与校验能力 |
| :--- | :--- | :--- |
| **`neutral`（默认 · 参照 HappyWan）** | 跨模型通用母稿、长时长自由叙事（`2–45s`）、探索短片与时间戳局改 | 上传序号绑定（`参考图N`/`参考音频N`）、中文引号对白、无 `⚠️` 纯净多行 `微表演细节：`，支持单源编译校验并直出离线导演台 |
| **Seedance 2.0** | 强定时节拍控制的精准多镜/单镜叙事（`4–15s`，混用总文件 `≤12`） | `@文件名去后缀` 七段定时结构 + 10 字段正交风格锁、对白 `{...}` / 音效 `<...>`，支持双层校验与离线导演台直出 |
| **Seedance 2.6 · 全模态参考（Omni Reference）** | 多模态图/视/音协同参考与高精长片段（`4–30s`、`24fps`、支持独立传音频） | **Flash 低成本试拍 → 旗舰精出**；官方句柄 `@图片N`/`@视频N`/`@音频N` 与 `()`/`<>`/`{}`/`【】` 四符号；支持节拍预检与全模态确定性校验 |

---

## 三、本地校验、诚实边界与常见问题

### 1. 纯标准库校验与导出命令（Windows PowerShell 5.1 兼容）

智能体交付前会自动运行对应门禁，你也可在技能根目录随时手动复核：

```powershell
# 运行全部 127 项自动化回归、跨平台与仓库完整性测试
python -X utf8 -B scripts/shotlist_tests.py

# 编译 neutral 分镜、调用 Windows SAPI 测速并单源导出离线 HTML 导演台
python -X utf8 -B scripts/shotlist.py evals/neutral_happywan_sample.json --source evals/neutral_happywan_sample.txt --sapi --html-out workorder.html --force

# 校验 Seedance 2.6 全模态参考提示词（另支持 Seedance 2.0、--html 与全平台 --svg --plan 对账）
python -X utf8 -B scripts/sd20_lint.py --mode sd26 evals/sample_sd26_prompts.md

# 校验人物资产提示词（track_a 单卡 / track_b 四视图 / batch 多人防同质化）
python -X utf8 -B scripts/character_asset_lint.py --mode track_a|track_b|batch <file|->
```

### 2. 交付成熟度（Tier A / B / C）与已知边界

`mise-director` 明确区分**静态文本过检**与**真实成片达标**：
- **Tier A（可直接提交生成）**：剧本闭合、资产设计/路径与平台语法门禁通过，可进入生图或视频抽卡试拍。
- **Tier B（生成素材可直接剪辑）**：实片经人眼核验口型、轴线、光色与剪辑缓冲，切点顺接。
- **Tier C（可直接成片）**：完成离线 NLE 精剪、后期文字合成、对白精修、四层声场/配乐混音与调色。

**已知边界**：① `mise-director` 负责导演设计、提示词编译与本地校验，实际生图、视频生成与精剪需在外部模型及剪辑软件中完成，静态资产画面细节与实片抽卡效果仍需人工目视验收；② 本地校验守护结构与硬红线，不能替代导演审美与物理常识终审；③ `--sapi` 本地语音测速仅支持 Windows，macOS / Linux 请省略该参数（自动切换为纸面语速核算）；④ 离线 HTML 为单次静态编译产物，修改分镜后需重跑 `--html-out` 同步。

<details>
<summary>展开查看常见问题与实片返工速查（5 问）</summary>

1. **续写下一集或新场次时，怎么避免 AI 反复问画风和平台？**
   在首轮直接指明沿用既有档案即可（如“沿用 EP01 的画风、资产台账与结尾状态，续做 EP02”）。已锁定的画风底盘、全局资产号与交接末态会自动向下游继承。
2. **实片生成后出现换脸、穿帮或动作节奏不对，怎么反馈最有效？**
   只需告知 **具体镜号 + 看到的画面问题**（如“U-01-S02 脱外套后又回弹成穿外套”“U-02-S01 语速太赶”）。智能体会按单一失败轴定点改词（支持时间戳局改的平台输出 `修改a–bs：...`），同轴连修两次未改善会主动止损并给出拆镜或换变体图方案。
3. **我只想快点看到完整分镜，不想中途停顿怎么办？**
   首轮加一句“直接全出，不用中途确认”，AI 会跳过 G1/G2 连续完成交付，并在文首显式标出暂定假设。
4. **我不懂焦段、光圈和运镜术语，能用这个 Skill 吗？**
   完全可以。你只需像编剧或制片人一样描述剧情、情绪和重点（如“这里要更有压迫感”“给对手一个克制的沉默反应”），光学与机位调度由 AI 作为导演替你完成。
5. **macOS / Linux 环境能正常使用全部功能吗？**
   除 Windows 专属的 `--sapi` 语音测速外，所有编译、质检、SVG 对账、人物卡校验与离线 HTML 导出均基于 Python 标准库，跨平台完全一致。

</details>

---

## 四、仓库结构与规范索引

智能体唯一入口与路由见 **[SKILL.md](SKILL.md)**，JSON 编译契约见 **[templates/SHOTLIST.md](templates/SHOTLIST.md)**。

```text
mise-director/
├── SKILL.md       # 智能体唯一入口：任务分档、协作暂停边界、按需路由与三平台硬限
├── LICENSE        # MIT 开源许可（允许商业使用）
├── assets/        # 横幅 (banner.svg) 与 AuteurKit 双主题签名（README 实测预览图独立托管于 docs-assets 分支）
├── templates/     # 编译契约 (SHOTLIST.md)、曜石克莱因导演台 (HTML_TEMPLATE.md)、俯视调度母版 (BLOCKING_SVG_TEMPLATE.svg)
├── references/    # 21 份按需加载的导演、视听、微表演、资产与三平台专业规范
├── scripts/       # 零依赖纯标准库编译与校验套件 (shotlist.py / sd20_lint.py / character_asset_lint.py / 127 项单测)
└── evals/         # 17 组全场景与交互行为评测集 (evals.json) 及三平台黄金回归样本
```

<details>
<summary>展开查看黄金样例与 21 份专业参考规范目录（智能体会按当前任务自动按需加载，无需用户手动查阅）</summary>

#### 黄金样例与评测集（`evals/`）
- 平台中立完整编译样例：[neutral_happywan_sample.json](evals/neutral_happywan_sample.json) · [neutral_happywan_sample.txt](evals/neutral_happywan_sample.txt)
- 纯文本最小提案样例：[photo.json](evals/photo.json) · [photo.txt](evals/photo.txt)
- Seedance 2.0 / 2.6 提示词样例：[sample_sd20_prompts.md](evals/sample_sd20_prompts.md) · [sample_sd26_prompts.md](evals/sample_sd26_prompts.md)
- 17 组全场景与交互行为评测集：[evals.json](evals/evals.json)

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

> **作者归属与版本来源**：场度 · Mise（`mise-director` `v1.2.1`）由 **AuteurKit** 原创维护，官方来源仓库为 `https://github.com/AuteurKit/mise-director`；元数据与一致性校验以 [SKILL.md](SKILL.md) 及 `scripts/shotlist_tests.py` 为准，二次分发或派生请按 MIT 许可保留原署名与 [LICENSE](LICENSE)。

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

<!-- provenance: mise-director v1.2.1 | Author: AuteurKit | License: MIT | Source: https://github.com/AuteurKit/mise-director -->
