# Prompt Density & State Ledgers

Build platform-neutral `SHOT_BEATS` once, then compile directly via `neutral` (HappyWan official hard limits: `2–45s`, up to `70` total refs with `50 img / 10 vid / 10 audio` split caps, `≤25,000` chars), pack into Seedance 2.0 timed envelopes (`4–15s`, `≤12` combined refs), or compile into Seedance 2.6 Omni Reference macro pipelines (`4–30s`, Flash `≤20` / Flagship `≤50` refs, after `neutral` check via `scripts/shotlist.py`).

## 1. Grouping vs Splitting Heuristics (No Fixed Ratio)

Typical dramatic coverage averages ~4–5 shot rows per prompt, ranging from 1:1.4 (dense reveals) to 3:1 (intimate emotional collapse). Decide per scene:

- **Group into one prompt** when shots share a compatible reference set, the same location/subset, one continuous emotional/temporal beat, and fit active duration/char budgets cleanly without rushing speech or reaction.
- **Split into a new prompt** on a hard location/time/reality cut, major entrance/exit altering reference control, dramatic objective pivot, speech/action capacity overflow, or a required continuity/reference-mode reset.
- A new lens, angle, insert, or physical beat does **not** automatically require a new prompt; keep it as an internal shot when it serves the same unit.

## 2. Platform-Neutral Ledgers (`SOURCE_BEATS`, `PROP_STATE_CHAIN`, `POST_NODES`)

- **Authority order**: current user corrections & full screenplay → approved blocking & asset-role map → approved `SHOT_BEATS` → prior drafts/synopses as context only.
- **`SOURCE_BEATS` closure**: every atomic beat (establish, action onset/change/result, visible text reveal, listener turn, prop handoff) belongs to exactly one `SHOT_BEAT` in screenplay order (`beats[]` in `scripts/shotlist.py`). Compression trims holds or redundant moves, never screenplay facts.
- **`PROP_STATE_CHAIN`**: for any recurring prop whose holder, location, open/closed state, wetness, or damage changes across scenes/units, track `prop → scene/beat → holder → location → state → action → result` (`in/out/steps[].changes` + `scenes[].opening/carry`). Cross-unit opening restatement follows [SHOTLIST.md §三](../templates/SHOTLIST.md).
- **`POST_NODES`**: when small/dense on-screen text, wristbands, seals, phone chats, or title graphics exceed reliable video-model legibility, preserve exact reveal timing (≥1.8–2.2s readable hold), a clean readable surface, and character eyeline/reaction in the video prompt, and log exact compositing text in a dedicated **Post-Production Compositing Ledger** outside `.prompt-block` (in final Markdown & HTML work orders).

## 3. Packing Notes (`neutral`, Seedance 2.0 & Seedance 2.6)

- **`neutral` (HappyWan hard limits)**: group each continuous dramatic arc naturally into a `2–45s` unit (set `integer_unit_seconds: true` for production submission) without artificial splitting or padding. Respect official HappyWan boundaries: total refs `≤70` with split caps `(50 img, 10 vid, 10 audio)`, `first_frame`/`last_frame` strictly mutually exclusive with multi-reference inputs, `≤25,000` chars API ceiling (silent truncation above 25k), `2.39:1` mapped to `21:9` on API submission, and `4K` limited to `happywan-prime`. For high-density dialogue or multi-faction action scenes, prefer **one primary physical location per unit** and a crisp prompt length (`~≤2,500–3,000` chars where feasible) so reference binding and micro-acting attention stay sharp; for exploratory action/atmosphere pitches, HappyWan also supports concise delegated prompts (100–250 chars) and timestamp-targeted local edits (`修改a–bs：...`) during rework.
- **Seedance 2.0**: use `multi-shot` for 2–3 cuts inside one continuous beat or tonal montage (`4–15s`, `≤12` combined refs across `9 img / 3 vid / 3 audio`); use `one-shot` when unbroken time carries the emotional weight (syntax in [PROMPT_PATTERNS.md](PROMPT_PATTERNS.md)).
- **Seedance 2.6 (Omni Reference)**: validate beats via `neutral` first, size clips to real dramatic/speech budgets within `4–30s` integer windows (24fps; proof cheaply on `doubao-seedance-2-6-flash` `≤20` refs before flagship `1080p/4K` `≤50` refs, noting 2.6 has no `draft` mode), bind only refs that actively control the unit, and compile per [SEEDANCE_26_PRODUCTION_SPEC.md](SEEDANCE_26_PRODUCTION_SPEC.md).
- **Example**: A 3-row kitchen emotional collapse (stillness → eyes brim → quiet sob) belongs in **1 unit** ("don't fragment grief"); a 7-row multi-room discovery search splits into separate units only where distinct performance envelopes or continuity boundaries require it.

## 4. Three-Tier Delivery Maturity Model

Never equate a passing text lint (`100/100`) with shoot-ready or edit-ready delivery; explicitly sign off which tier a package has reached (see [FINAL_QUALITY_GATE.md](FINAL_QUALITY_GATE.md)):
1. **Tier A · Ready to Submit for Generation（可直接提交生成）**：All referenced visual/audio assets exist locally and are visually verified (single-panel crops extracted, LHD/orientation verified, clean isolated prop refs), missing character voice `.mp3` gaps resolved, and platform syntax, reference bindings, and compiled parity verified cleanly.
2. **Tier B · Generated Clips Ready for Editing（生成素材可直接剪辑）**：Clips contain usable edit handles (~0.5–1.0s), matched 3D axis/lighting across cuts, continuity reference frames or clean cut points on seamless cross-unit cuts, and safety coverage plates for high-risk composite moments.
3. **Tier C · Ready as Finished Film（可直接成片）**：Includes offline NLE fine-cut, `POST_NODES` VFX overlays, dialogue cleanup & unified character voices, layered Foley + original score + final loudness mix, cross-unit DI color/grain matching, and subtitles/master QC.

## 5. HTML Prompt-Bar Metadata Format

Each unit prompt bar in [HTML_TEMPLATE.md](../templates/HTML_TEMPLATE.md) §5.1 displays unit ID, duration, unified shot-plan progression ([PLAN_TYPES.md](PLAN_TYPES.md)), and beat gist:
- `U-01 · 10s · WS→ECU→CU · 推门 + 拾照 + 低语`
- `U-02 · 8s · MCU→CU · 闻声藏照 + 静默对峙门缝`
- `U-03 · 12s · WS→CU→OTS · 对峙 + 拉包托盒 + 交底反转`
