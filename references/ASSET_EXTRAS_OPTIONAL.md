# 静态资产可选附录：英文版提示词模板与柔光偶像剧避坑表（低频按需）

> **触发条件**：仅当项目要求**纯英文生图提示词**，或明确锁定**柔光高调 / 偶像剧画风**时查阅；中文常规写实/奇幻/悬疑/年代/科幻/2D/3D 项目直接跳过本文件。

---

## 一、英文版人物定妆与四视图模板（对齐 [CHARACTER_ASSET_DESIGN.md](CHARACTER_ASSET_DESIGN.md)）

### 1.1 Track A Casting Portrait / Study (3:4 Vertical Single Paragraph)

> *(Out-of-box switches: for live-action photoreal characters use the canonical skin anchor `matte skin with soft specular rolloff`, calibrating soft healthy specular highlights for deep skin tones; for 2D/anime or painterly characters, replace the gray studio backdrop and 3D fill with a clean flat light-gray/off-white/paper backdrop and even directional flat light per [PROMPT_TEMPLATE_ASSET_EXPANSION.md §三](PROMPT_TEMPLATE_ASSET_EXPANSION.md).)*

```text
3:4 vertical single-subject character casting [study type], eye-level near-front view framed from [chosen framing range], [shoulder and neck carriage], eyes naturally open with [gaze focus and calm mouth-corner expression]. [Approved identity and visible age], [distinctive craniofacial bone structure, eye/brow/nose/lip proportions, and authentic facial marks]. [Hair texture, density, color, anatomical left/right parting, hairline wisps, and fastening]. [Primary silhouette rhythm, outer-to-inner layering, quiet base fabric zones vs structured load-bearing seams/hardware, material roughness contrast across primary and secondary materials, surface tier and grounded wear if any, and fixed worn rig or personal markers with exact anatomical left/right placement]. [Seamless chosen neutral gray studio backdrop with wide soft directional front-side key light and restrained shadow-side fill / flat light-gray or off-white backdrop with even directional flat light for 2D], [project visual medium and matching skin or shading finish], readable grouped hair strands, clean and sharp. Single person, single frame.
```

### 1.2 Track B 2x2 Four-View Character Sheet (3:4 Vertical, Default `headless`)

> *(Out-of-box medium switch: for 2D/anime or painterly projects, replace the studio gray backdrop, 3D fill, and floor contact shadows below with a clean flat light-gray/off-white/paper backdrop and even directional flat light per [PROMPT_TEMPLATE_ASSET_EXPANSION.md §三](PROMPT_TEMPLATE_ASSET_EXPANSION.md), strip photoreal studio negatives such as `beauty retouching, glossy plastic skin, crushed black shadows hiding seams`, and insert 2D/painterly negatives per §六. If an asymmetric scar/feature sits on the character's anatomical right, flip PANEL 2 to right profile with nose pointing frame right.)*

```text
[REFERENCE: Image 1 (approved casting portrait) = sole identity and appearance source. Preserve every visible facial feature, hairstyle detail, garment structure, hardware, and worn rig from Image 1 across all four panels, extending only cropped lower garments, footwear, and side/rear closures within the same design logic.]

3:4 vertical 2x2 four-view character design sheet, four equal panels with thin light-gray gutters, tiny corner labels: "FACE FRONT / FACE SIDE / BODY FRONT / BACK". Present ONE exact character identity, true visible age, and ONE consistent outfit across all four panels.

CORE VISUAL SPECIFICATION:
- IDENTITY, FACE & HAIR: [approved identity, visible age, frontal & side bone structure, eye/brow/nose/lip proportions, authentic facial marks, calm neutral expression]; [hair texture, density, color, anatomical left/right parting, temple wisps, rear fastening and collar occlusion].
- BODY, SILHOUETTE & REST ZONES: [build, shoulder-to-hip ratio, natural head-to-body proportions, relaxed shoulders, arms hanging naturally at sides, empty hands]; [primary silhouette rhythm with 60-70% quiet base surfaces and exact outer-to-inner collar layering matching Panels 1-3].
- STRUCTURAL MECHANICS & MATERIAL LADDER: [load-bearing construction: yoke, seams, harness/belt anchor points, rear closures/vents, lower garments, footwear last and heel height]; [clear matte-to-specular roughness contrast across primary and secondary materials matching the chosen surface tier; 0-2 grounded wear zones when lived-in].
- FIXED WORN RIG & L/R ANCHORS: [anatomical left/right placement, dimensions, and material echoes of fixed worn gear or signature items, with character's left at frame right in front view and frame left in rear view].

PANELS:
- PANEL 1 (TOP LEFT · FACE FRONT): eye-level head-and-shoulders close-up facing camera, full crown to collar layering, calm neutral expression, naturally open aligned eyes, relaxed gaze.
- PANEL 2 (TOP RIGHT · FACE SIDE): matching head-and-shoulders scale at eye level, natural relaxed side profile (nose pointing frame left) with unstrained neck and shoulders, identical expression, hairline/rear hair silhouette, and collar; near eye clear, far eye naturally occluded, crisp nose/lip/chin/ear profile.
- PANEL 3 (BOTTOM LEFT · BODY FRONT): eye-level front standing pose, cropped at the neck below the chin with head and face completely out of frame; full neck-to-soles view, arms hanging naturally at sides, empty hands, clearly showing silhouette, seams, anatomical L/R worn rig, lower garments, and footwear. Uniformly scaled with flexible side and bottom margins, keeping true torso and limb proportions.
- PANEL 4 (BOTTOM RIGHT · BACK): eye-level full-body straight-rear standing pose, crown to shoe soles completely in frame with balanced margins; showing rear hair fastening, rear yoke/closure seams, rear view of L/R worn rig, and heel profile. Match PANEL 3 in true proportions, stance, and heel height, while each panel keeps an independent display scale with natural shoulder and sole placement.

STUDIO PRESENTATION (identical across all panels): solid seamless [chosen neutral gray] backdrop, directional soft front-left key light with restrained shadow-side fill keeping dark seams and textures fully readable, soft grounded floor contact shadows only. [Project visual medium and matching skin finish], crisp clean detail.

NEGATIVE: beauty retouching or glossy plastic skin, head or face in panel 3, pose variation, hand-held props or unrequested ornaments, mirrored wearables, crushed black shadows hiding seams, cropped footwear, ambient color spill or dramatic rim light, [medium-aligned anti-crossover negatives per PROMPT_TEMPLATE_ASSET_EXPANSION.md §六], extra text, watermark or thick border
```

---

## 二、英文版场景主母版模板（对齐 [SCENE_ASSET_DESIGN.md](SCENE_ASSET_DESIGN.md)）

> *(Out-of-box switches: if visible text is required per [PROMPT_TEMPLATE_ASSET_EXPANSION.md §二](PROMPT_TEMPLATE_ASSET_EXPANSION.md) Option 1, replace `legible text` in Negative with `brand logos, garbled text`; for horror/thriller scenes using intentional deep shadow negative space, remove `crushed pitch-black shadows` from Negative.)*

```text
[Aspect ratio] high-resolution environment production plate, empty unmanned space. [Period/region and location], establishing [core mood and architectural depth].

Framed from [chosen camera height and angle] that clearly reveals both floor circulation and upper structure: a restrained [edge framing cue] leads the eye inward; the midground opens onto [floor material and clear walkable area] anchored by [primary permanent landmark or built-in fixture with human-scale cue and calm rest state], accented naturally along wall bases with [grounded fixed set dressing]; background and receding side wall present [permanent architecture, windows/doors, authentic exterior weather/time, and quiet broad wall rest zones].

Lit solely by motivated physical sources: [primary natural or practical light direction, fixture, and color tone] sculpts a readable focal pool across [focal surface/floor] with grounded shadows and reflections, while surrounding structure falls into rich readable shadow through [air atmosphere]. A restrained palette of [dominant base and secondary material tones] is accented subtly by [accent material or light glint]. Surfaces follow [chosen surface condition] with distinct matte-to-specular material contrast; [visible text treatment]. Deep readable spatial clarity with upright architectural verticals, [project visual medium and finish].

Negative: people and animals, [2-3 scene-specific loose props or heavy foreground occluders], steep isometric diorama view, tilted warped walls, [medium-aligned anti-crossover negatives per PROMPT_TEMPLATE_ASSET_EXPANSION.md §六], crushed pitch-black shadows, legible text, watermark
```

---

## 三、柔光高调 / 偶像剧题材条件性避坑表（仅明确锁定该画风时查阅）

> **适用边界**：静态资产锁卡（人物定妆/四视图、场景与道具母版）仍守中性底色与锐利结构底盘；以下柔焦调色与高光溢出写法仅用于**视频尾段或纯静帧剧照**，避免把偏色与柔焦双重烘焙进下游参考卡。

| 易翻车写法 | 常见后果 | 替代写法 |
| :--- | :--- | :--- |
| 暖琥珀 / 米灰 / 奶油白为主色调 | 画面整体发黄 | 只写「暖桃粉色调的调色」（明确是调色而非主体色） |
| 单独写「粉调」或全局「冷暖对比」 | 背景偏紫或发冷压不住暖调 | 暖调写「暖桃粉色调的调色」；冷色仅落到一处具体物件 |
| 发丝金边 / 逆光 / 侧后暖轮廓光 | 明显橙金光晕 | 改写「正面柔和漫射光」或「高光轻微溢出」 |
| 冷白 / 瓷白 / 水润唇 / 眼影腮红 | 过冷锐利或画出明显妆容 | 改写「自然肤色清透柔润」「眼神稳定」，脸部不写色块词 |
| 真实皮肤肌理 / 全部视图锐利对焦 | 过锐素颜、破坏柔焦氛围 | 改写「皮肤细腻光洁」「五官清楚、细节柔和」 |
| 空气感强 / 柔光镜 / 极低对比 | 整体发灰发白、深色发奶 | 改写「低对比，暗部轻微抬起」（深肤色单独校准） |
| 正常曝光、保留明暗层次 / 周边压暗 | 失去高调感或出现聚光暗角 | 改写「高调明亮曝光，高光柔和受控，均匀漫射光」 |
