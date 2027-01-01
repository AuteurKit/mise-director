# Prompt Density & State Ledgers

*(Specification prose is in English; copyable Chinese prompt syntax literals—such as `修改a–bs：...`—remain verbatim Chinese.)*

Author platform-neutral `SHOT_BEATS` once, then compile or package for the target platform (see [SKILL.md](../SKILL.md) for the complete cross-platform capability matrix and §3 below for platform packing rules).

---

## 1. Grouping vs. Splitting Heuristics

Typical dramatic coverage averages ~4–5 shot rows per prompt, ranging from `1:1.4` (dense reveals) to `3:1` (intimate emotional collapse). Do not enforce a fixed ratio; decide per scene:

- **Group into one prompt** when shots share a compatible reference set, the same physical location (or spatial subset), and one continuous emotional/temporal beat, while fitting active duration and character budgets cleanly without rushing speech or reaction.
- **Split into a new prompt** on a hard location, time, or reality cut; a major entrance/exit that alters reference control; a dramatic objective pivot; speech/action capacity overflow; or a required continuity/reference-mode reset.
- **Internal cuts**: A new lens, angle, insert, or physical beat does **not** automatically require a new prompt; keep it as an internal shot when it serves the same dramatic unit.

---

## 2. Platform-Neutral Ledgers (`SOURCE_BEATS`, `PROP_STATE_CHAIN`, `POST_NODES`)

- **Authority Order**: Current user corrections & full screenplay → approved blocking & asset-role map → approved `SHOT_BEATS` → prior drafts/synopses (context only).
- **`SOURCE_BEATS` Closure**: By default, every atomic beat (establish, action onset/change/result, visible text reveal, listener turn, prop handoff) belongs to exactly one `SHOT_BEAT` in screenplay order (`beats[]` in `scripts/shotlist.py`). Compression trims holds or redundant moves, never screenplay facts. Two explicit opt-in exceptions exist in [SHOTLIST.md](../templates/SHOTLIST.md) — neither bypasses verbatim closure or unique 1:1 ownership:
  - **Parallel cross-cutting (`montage_order: true` + `unit.extra_scenes`)**: Plan-level opt-in that relaxes **only** the monotonic screenplay cursor and linear beat-ownership/speech order; exact verbatim source quotes, valid scene membership (`scene` + `extra_scenes`), unique 1:1 beat ownership, and verbatim spoken-line restoration remain hard-enforced.
  - **True J-cut sound bridge (`shot.j_cut: ["B_k"]`)**: Shot-level opt-in allowing an earlier shot to pre-lap part or all of a **spoken** beat (`line` required) before the strictly later shot that `owns` it (forbidden on `visual_insert` or already-owned beats; use `continues` for L-cut carry-over; preserves default linear ownership and verbatim closure).
- **`PROP_STATE_CHAIN`**: For any recurring prop whose holder, location, open/closed state, wetness, or damage changes across scenes or units, track `prop → scene/beat → holder → location → state → action → result` (`in`/`out`/`steps[].changes` + `scenes[].opening`/`carry`). Cross-unit opening restatement follows [SHOTLIST.md §三](../templates/SHOTLIST.md).
- **`POST_NODES`**: When small or dense on-screen text, wristbands, seals, phone chats, or title graphics exceed reliable video-model legibility, preserve exact reveal timing (`≥1.8–2.2s` readable hold), a clean readable surface, and character eyeline/reaction in the video prompt. Log exact compositing text in a dedicated **Post-Production Compositing Ledger** outside `.prompt-block` (in `plan.json` and the final Markdown shotlist ledger; omitted from the lightweight offline HTML workbench by design).

---

## 3. Platform Packing Specifications

### 3.1 `neutral` (HappyWan)

- **Duration & Integrity**: Group each continuous dramatic arc naturally into a `2–45s` unit without artificial splitting or padding; set `integer_unit_seconds: true` for production submission.
- **Official API Boundaries**:
  - **Reference caps**: Total refs `≤70` with split caps `(50 img, 10 vid, 10 audio)`; independent audio reference is supported.
  - **Mode exclusivity**: `first_frame`/`last_frame` are strictly mutually exclusive with multi-reference inputs.
  - **Length ceiling**: `≤25,000` chars API ceiling (silent truncation occurs above 25k).
  - **Aspect ratio, resolution & live-portal parameters**: Map `2.39:1` to `21:9` on API submission; `edit`/`extend` paths require `adaptive` ratio (`extend` does not mix image/audio refs); `4K` is limited to `happywan-prime`; verify optional portal parameters (such as `seed` and `prompt_extend`) against the live portal before submission.
- **Density & Exploratory Workflows**: For high-density dialogue or multi-faction action scenes, prefer **one primary physical location per unit** and split naturally by dramatic shift or attention budget—never trim purposeful cinematography, staging, or acting detail just to chase an arbitrary word count. For exploratory action or atmosphere pitches, HappyWan also supports concise delegated prompts (`100–250` chars) and timestamp-targeted local edits (`修改a–bs：...`) during rework.

### 3.2 Seedance 2.0 (Timed Envelopes)

- Use `multi-shot` for 2–3 cuts inside one continuous beat or tonal montage (`4–15s`, `≤12` combined refs across `9 img / 3 vid / 3 audio`).
- Use `one-shot` when unbroken time carries the emotional weight (syntax contract in [PROMPT_PATTERNS.md](PROMPT_PATTERNS.md)).

### 3.3 Seedance 2.6 (Omni Reference)

- Validate beats via `neutral` (`scripts/shotlist.py`) first for multi-scene/series continuity; single-scene or exploratory tasks may be authored natively and linted via `sd20_lint.py --mode sd26 --script`.
- Size clips to real dramatic and speech budgets within `4–30s` integer windows (`24fps`); proof cheaply on `doubao-seedance-2-6-flash` (`≤20` refs) before flagship `1080p`/`4K` (`≤50` refs).
- Bind only references that actively control the unit, and compile per [SEEDANCE_26_PRODUCTION_SPEC.md](SEEDANCE_26_PRODUCTION_SPEC.md).

### 3.4 Grouping Example

- A 3-row kitchen emotional collapse (*stillness → eyes brim → quiet sob*) belongs in **1 unit** ("don't fragment grief").
- A 7-row multi-room discovery search splits into separate units only where distinct performance envelopes or continuity boundaries require it.

---

## 4. Three-Tier Delivery Maturity Model

Never equate a passing text lint (`100/100`) with shoot-ready or edit-ready delivery. Explicitly sign off which tier a package has reached — **Tier A** (ready to submit for generation), **Tier B** (generated clips ready for editing), or **Tier C** (ready as finished film after NLE/VFX/mix/DI) — per the authoritative criteria and release gate in [FINAL_QUALITY_GATE.md §四](FINAL_QUALITY_GATE.md).

---

## 5. Offline HTML Shot-Plan Taxonomy & Prompt Bar

Offline HTML work orders follow [HTML_TEMPLATE.md §5](../templates/HTML_TEMPLATE.md): each shot card uses the unified shot-plan codes in [PLAN_TYPES.md](PLAN_TYPES.md) (`data-plan` + compact code), while the unit prompt bar displays the prompt title, live character count, copy timestamp, upload-manifest toggle, and copy action.
