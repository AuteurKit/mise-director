# Plan Types

Unified shot-plan taxonomy used across the director shotlist table, HTML work order `data-plan` shot entries ([HTML_TEMPLATE.md](../templates/HTML_TEMPLATE.md)), and [CINEMATOGRAPHY_AND_LIGHTING.md](CINEMATOGRAPHY_AND_LIGHTING.md).

## Mapping

| Code | Full label | 中文标准景别 / 类别 | Use for |
|---|---|---|---|
| `EWS` | Extreme wide shot | 大远景 | Sweeping exteriors, motorcades, vast architecture *(canonical Chinese shot size in `shotlist.py`: `大远景`)* |
| `WS` | Wide / Long shot | 远景 / 全景 / 中全景 | Establishing, distant subjects, full body, location-heavy, multi-character blocking *(maps canonical `远景` / `全景` / `中全景` from `shotlist.py`)* |
| `MS` | Medium shot | 中景 | Waist-up, standard two-shots, physical interaction |
| `MCU` | Medium close-up | 中近景 | Chest-up, dialogue balancing face and hand gestures |
| `CU` | Close-up | 近景 / 特写 | Collarbone-to-crown, reactions, key emotional turns |
| `ECU` | Extreme close-up | 大特写 | Eyes, hands, props, screens, focal clues |
| `MACRO` | Macro | 微距 | Droplets, weave, micro-engravings, tiny props |
| `OTS` | Over-the-shoulder | 过肩镜头 | Dialogue framing past a narrow foreground shoulder edge |
| `POV` | Point of view | 主观视点镜头 | Camera directly embodies a character's gaze |
| `PAN` | Pan / track | 摇移 | Pure horizontal/vertical environmental pans |
| `OS` | Off-screen sound | 画外声 | Audio cue with no visual cut |
| `VO` | Voice-over | 旁白 | Narration over visual hold |
| `VO+MS` | VO · medium shot | 旁白中景 | VO during a medium shot |
| `DISSOLVE` | Dissolve | 叠化过渡 | Time-skip or dream transition between scenes |

## Usage

In [HTML_TEMPLATE.md](../templates/HTML_TEMPLATE.md), each shot entry stores the canonical code in `data-plan` and displays the Chinese shot size paired with the compact code in `<span class="plan-label">` (no decorative pill badges):

```html
<article class="shot-entry" id="shot-U-01-S01" data-unit="U-01" data-plan="MCU">
  ...
  <span class="plan-label">中近景<span class="mono plan-en">MCU</span></span>
</article>
```

Do not invent ad-hoc codes (such as `Wide`); pick the closest canonical primary code (e.g., use `OTS` when framing an over-the-shoulder close-up and note `近景` in the Lens/Camera column) and put camera movement details in the Camera column in the project's working language.
