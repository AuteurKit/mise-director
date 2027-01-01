# HTML Production Work Order Template — 场度 · Mise (`mise-director`)

Single shared offline HTML work order template for **platform-neutral (`neutral`)**, **Seedance 2.0 (Timed)**, and **Seedance 2.6 (Omni Reference)** (`file:///` safe, zero external resources).

## 1. Layout & Dual-Theme Contract

- **Dual Themes**: Default **Dark Obsidian** (calibrated graphite `#0f1218` canvas / `#151922` elevated chrome / `#0a0c11` recessed reading tray / `#1b202c` controls) with 1-click toggle to **Cool Alabaster Daylight** (borderless warm mineral limestone `#f3f1ec` canvas / `#faf9f6` rag-paper chrome / `#eae7e0` recessed `<pre>` tray / `#e4e0d8` controls); Klein Blue reserved for 6 navigation/action anchors, craft signals (`换轴`/bridge) use `--teal`, cautions use `--amber`, completion uses `--ok`.
- **Top & Navigation**: Masthead (episode pill, aspect indicator, specs, drawer toggles for Assets / State Chain / QA, Print, Theme toggle) + sticky Command Bar (unit pills, shot jump `<select>`, live search, copy tally, `全集通览｜单元聚焦` scope switch, and proportional segmented `.scroll-rail` with playhead cursor) + multi-unit filmstrip contact sheet.
- **Unit Flow**: Borderless `<section class="unit-block">` with chapter header (scene still, title/specs, plot overview, cast avatars, primary `直达提示词` + secondary `聚焦单元 / 已聚焦` toggle) → collapsible `俯视空间与光影调度图` (when the unit binds `blocking_svg`, open by default with click/button fullscreen lightbox; otherwise falls back to collapsible `首尾态与轴线`) → shot stream (`.shot-entry` with `data-plan`, left action/dialogue/cut + right optics/lighting craft column) → Delivery Dock (Upload Manifest auto-expanded in focus mode or on `直达提示词` jump + `<pre class="prompt-block" data-unit-prompt="{UNIT_ID}">` + optional external `.handoff-note`).

## 2. Hard Linter Integrity Rules

1. **Zero external URLs**: No `http://`, `https://`, or `//` in `src`, `href`, `srcset`, `data`, `url()`, or `@import`; local system fonts and inline Base64 thumbnails / internal overhead blocking SVGs (`data:image/svg+xml;base64,...`, never added to upload manifests) only.
2. **Exact `.prompt-block` parity**: Exactly one `<pre class="prompt-block">` per unit, HTML-escaped (`&`, `<`, `>`), byte-identical to confirmed Markdown, zero leading/trailing whitespace inside tag, zero residual `{PLACEHOLDER}`.
3. **Class isolation**: Non-video copy blocks (e.g. Track A asset prompts) use `.asset-copy-block` — never any class matching `\bprompt-block\b`.
4. **Single-source packaging**: `neutral` and Seedance 2.0 export directly via `scripts/shotlist.py --html-out`, and Seedance 2.6 exports directly via `scripts/sd20_lint.py --mode sd26 <md> --html-out <out.html>` (all three reuse §6 CSS / §7 JS verbatim; agents do not need to read this template in normal production unless customizing layout); verify via `shotlist.py --verify-html`, `sd20_lint.py --html`, or `sd20_lint.py --mode sd26 --html`.
5. **No fabricated paths**: Bind only verified local files; otherwise state `纯文字提案，未绑定参考文件`.

## 3. Platform Variables (`neutral` vs `Seedance 2.0` vs `Seedance 2.6`)

All three platforms share identical HTML structure, §6 CSS, and §7 JS; platform differences are strictly data-driven:

| Variable | neutral (Platform-Neutral) | Seedance 2.0 (Timed) | Seedance 2.6 (Omni Reference) |
| :--- | :--- | :--- | :--- |
| `{MODE_CLASS}` / `{PLATFORM_CODE}` | `mode-neutral` / `neutral` | `mode-sd20` / `sd20` | `mode-sd26` / `sd26` |
| `{PLATFORM_SHORT}` | `Neutral · HappyWan` | `Seedance 2.0` | `Seedance 2.6` |
| `{UPLOAD_HANDLE_SYNTAX}` | `参考图N` / `参考视频N` / `参考音频N` *(or `@文件名去后缀` when `ref_syntax="at"`)* | `@文件名去后缀` *(strictly ordered to match prompt top handles)* | `@图片N` / `@视频N` / `@音频N` *(EN: `@ImageN`/`@VideoN`/`@AudioN`)* |
| `{VIDEO_PROMPT}` | Compiled `neutral` video prompt from `scripts/shotlist.py` | Compiled 7-section timed Seedance 2.0 prompt + 10-field style tail | Omni Reference macro prompt (`[参考主权声明]`..`[全局声场与防脏字]`; external `[下单元继承末态]` in `.handoff-note`) |
| `{PARITY_LINT}` | `shotlist.py --verify-html` | `shotlist.py --verify-html` + `sd20_lint.py --html` | `sd20_lint.py --mode sd26 --html-out` / `--html` *(multi-scene/series also validates `neutral` beats via `shotlist.py`)* |

## 4. Document Skeleton

```html
<!DOCTYPE html>
<html lang="zh-Hans">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="author" content="AuteurKit">
  <meta name="generator" content="mise-director v1.3.0 (AuteurKit)">
  <meta name="source" content="https://github.com/AuteurKit/mise-director">
  <title>{PROJECT_TITLE} — 场度 · Mise 曜石克莱因制片台</title>
  <style>/* Embed Section 6 CSS verbatim */</style>
</head>
<body class="{MODE_CLASS}" data-platform="{PLATFORM_CODE}">
  <header class="topbar">...</header>
  <nav class="cmdbar" aria-label="单元分镜导航与视图控制">
    <div class="scroll-rail" id="scrollRail" data-scrolled="0" data-complete="0" aria-hidden="true">
      <div class="rail-segs">{RAIL_SEGMENTS}</div>
      <div class="scroll-gauge" id="scrollGauge"></div>
      <div class="rail-nodes">{RAIL_NODES}</div>
    </div>
    <div class="row wrap-row cmd-in">{UNIT_NAV}{SHOT_JUMP}{SEARCH}{SCOPE_SWITCH}</div>
  </nav>
  <div class="wrap">
    {CONTACT_STRIP}
    <div class="ledger-stage">{ASSETS_DRAWER}{STATE_CHAIN_DRAWER}{QA_DRAWER}</div>
    <div class="between focus-nav-bar">...</div>
    <main id="unitsContainer">{UNIT_BLOCKS}</main>
    <div class="empty-state" id="emptyState" hidden>未找到匹配镜头，请清空搜索关键词。</div>
    <footer class="between wrap-row atelier-footer">...</footer>
  </div>
  <dialog class="asset-modal" id="assetModal" aria-labelledby="modalTitle">...</dialog>
  <script type="application/json" id="assetThumbData">{THUMB_JSON}</script>
  <script type="application/json" id="assetDetailData">{MODAL_JSON}</script>
  <script>/* Embed Section 7 JS verbatim */</script>
</body>
</html>
```

## 5. Core Unit Block Contract (`<section class="unit-block">`)

```html
<section class="unit-block" id="unit-{UNIT_ID}" data-unit-id="{UNIT_ID}" data-scene="{SCENE_ID}">
  <header class="chapter-head">
    {STILL_BTN}
    <div>
      <div class="row wrap-row chapter-meta-row">
        <span class="chapter-uid">{UNIT_ID}</span><h2>{SCENE_WHERE}</h2>
        <span class="chapter-specs">场 {SCENE_ID} · {DURATION}s · {SHOT_COUNT} 镜</span>
      </div>
      {TRANSITION_LINE}
      <p class="unit-turn"><span class="turn-label">剧情概述</span>{PLOT_OVERVIEW}</p>
    </div>
    <div class="stack chapter-right">
      {CAST_AVATARS}
      <div class="row chapter-actions">
        <button type="button" class="chapter-btn chapter-btn-prompt" data-jump-dock="{UNIT_ID}">直达提示词</button>
        <button type="button" class="chapter-btn chapter-btn-focus focus-trigger" data-focus-unit="{UNIT_ID}" aria-pressed="false">聚焦单元</button>
      </div>
    </div>
  </header>
  <!-- When unit has an audited overhead blocking SVG, render it in the unit-context slot (open by default); otherwise fall back to <details class="unit-context"><summary>首尾态与轴线（...）</summary>...</details> -->
  <details class="unit-context unit-blocking" data-blocking-unit="{UNIT_ID}" open>
    <summary>
      <span class="blocking-sum-left"><span>俯视空间与光影调度图</span><span class="blocking-sum-meta">（{BLOCKING_CAPTION}）</span></span>
      <span class="blocking-sum-right"><span class="blocking-sum-hint">内部工作蓝图 · 严禁上传视频模型</span><button type="button" class="btn-ghost blocking-zoom-btn" data-open-blocking="{UNIT_ID}">⤢ 全屏放大</button></span>
    </summary>
    <div class="unit-blocking-body">
      <div class="blocking-stage" role="button" tabindex="0" data-open-blocking="{UNIT_ID}" data-blocking-title="{UNIT_ID} · 俯视空间与光影调度图" data-blocking-caption="{BLOCKING_CAPTION}" aria-label="放大查看 {UNIT_ID} · 俯视空间与光影调度图">
        <img src="data:image/svg+xml;base64,{SVG_BASE64}" alt="{UNIT_ID} · 俯视空间与光影调度图">
      </div>
    </div>
  </details>
  <div class="stack shots-stack" aria-label="分镜条目">{SHOT_ENTRIES}</div>
  <div class="delivery-dock" id="dock-{UNIT_ID}">
    <div class="upload-manifest" data-upload-unit="{UNIT_ID}" aria-label="上传清单">...</div>
    <div class="prompt-panel is-collapsed" id="prompt-panel-{UNIT_ID}" aria-label="视频提示词">
      <div class="between wrap-row prompt-bar">...</div>
      <pre class="prompt-block" id="prompt-{UNIT_ID}" data-unit-prompt="{UNIT_ID}">{VIDEO_PROMPT}</pre>
      {OPTIONAL_HANDOFF_NOTE}
    </div>
  </div>
</section>
```

## 6. Embedded Offline Stylesheet (`<style>`)

```css
:root {
  color-scheme: dark;
  --bg: #0f1218;
  --panel: #151922;
  --surface: #1b202c;
  --inset: #0a0c11;
  --prompt-bg: #0a0c11;
  --bar-bg: rgba(21, 25, 34, 0.90);
  --hover: rgba(214, 224, 245, 0.036);
  --glow: radial-gradient(920px 320px at 16% -12%, rgba(36, 84, 255, 0.09), transparent 66%);
  --ink: #edf0f5;
  --ink-2: #cfd5e0;
  --ink-3: #9ba4b5;
  --ink-4: #848fa3;
  --klein: #2454ff;
  --klein-top: #2e5eff;
  --klein-bot: #1b45e0;
  --klein-ink: #82abff;
  --klein-soft: rgba(36, 84, 255, 0.12);
  --klein-edge: rgba(102, 146, 255, 0.44);
  --klein-line: rgba(90, 136, 255, 0.28);
  --klein-shadow: 0 2px 12px rgba(24, 70, 240, 0.30);
  --line: rgba(212, 224, 248, 0.08);
  --line-2: rgba(212, 224, 248, 0.14);
  --line-3: rgba(212, 224, 248, 0.24);
  --amber: #e5b869;
  --amber-text: #f0d49f;
  --amber-soft: rgba(229, 184, 105, 0.12);
  --ok: #3fd08c;
  --ok-soft: rgba(63, 208, 140, 0.13);
  --teal: #6bc0b8;
  --teal-soft: rgba(107, 192, 184, 0.12);
  --teal-line: rgba(107, 192, 184, 0.30);
  --seg-bg: #242b3b;
  --seg-ink: #f0f3f8;
  --seg-shadow: 0 1px 2px rgba(0, 0, 0, 0.48), inset 0 1px 0 rgba(255, 255, 255, 0.07);
  --dock-glow: linear-gradient(90deg, transparent 0%, rgba(72, 122, 255, 0.56) 18%, rgba(72, 122, 255, 0.16) 62%, transparent 100%);
  --rail-track: rgba(212, 224, 248, 0.10);
  --rail-seg-active: rgba(66, 122, 255, 0.28);
  --rail-seg-copied: rgba(84, 132, 255, 0.18);
  --rail-seg-done: rgba(63, 208, 140, 0.26);
  --rail-gap: #0f1218;
  --rail-beam: linear-gradient(90deg, #1b44c9 0%, #2b62ff 68%, #6aa4ff 95%, #b3d1ff 100%);
  --rail-glow: inset 0 1px 0 rgba(255, 255, 255, 0.24);
  --rail-tip: #dbeafe;
  --rail-tip-ring: 0 0 0 1px rgba(27, 75, 255, 0.72);
  --rail-node: rgba(212, 224, 248, 0.34);
  --rail-node-on: #9ec1ff;
  --backdrop: rgba(6, 8, 13, 0.78);
  --mat: #080a0f;
  --sans: "Noto Sans SC", "PingFang SC", "Hiragino Sans GB", "Segoe UI Variable Text", "Microsoft YaHei UI", system-ui, -apple-system, sans-serif;
  --mono: "Cascadia Mono", "SFMono-Regular", ui-monospace, Consolas, Menlo, monospace;
}

:root[data-theme="light"] {
  color-scheme: light;
  --bg: #f3f1ec;
  --panel: #faf9f6;
  --surface: #e4e0d8;
  --inset: #eae7e0;
  --prompt-bg: #eae7e0;
  --bar-bg: rgba(250, 249, 246, 0.92);
  --hover: rgba(24, 27, 34, 0.032);
  --glow: none;
  --ink: #181b22;
  --ink-2: #303540;
  --ink-3: #555c6a;
  --ink-4: #5f6673;
  --klein: #0e3ab8;
  --klein-top: #1646cc;
  --klein-bot: #0a2fa0;
  --klein-ink: #0e3ab8;
  --klein-soft: #e6ecf9;
  --klein-edge: rgba(14, 58, 184, 0.34);
  --klein-line: rgba(14, 58, 184, 0.22);
  --klein-shadow: 0 2px 10px rgba(14, 58, 184, 0.20);
  --line: #e2dfd7;
  --line-2: #d3cfc5;
  --line-3: #bdb8ac;
  --amber: #964b09;
  --amber-text: #783c07;
  --amber-soft: #f9eedb;
  --ok: #0f754a;
  --ok-soft: #e3f3eb;
  --teal: #176764;
  --teal-soft: #e2efee;
  --teal-line: rgba(23, 103, 100, 0.28);
  --seg-bg: #faf9f6;
  --seg-ink: #181b22;
  --seg-shadow: 0 1px 2px rgba(24, 27, 34, 0.12), 0 0 0 1px rgba(24, 27, 34, 0.06);
  --dock-glow: linear-gradient(90deg, transparent 0%, rgba(14, 58, 184, 0.50) 18%, rgba(14, 58, 184, 0.12) 62%, transparent 100%);
  --rail-track: #dedad1;
  --rail-seg-active: #c8d7f5;
  --rail-seg-copied: #d8e2f6;
  --rail-seg-done: #c0e4d2;
  --rail-gap: #faf9f6;
  --rail-beam: linear-gradient(90deg, #2558e8 0%, #0e3ab8 72%, #0a2994 100%);
  --rail-glow: inset 0 1px 0 rgba(255, 255, 255, 0.26);
  --rail-tip: #0a2994;
  --rail-tip-ring: 0 0 0 1.5px #faf9f6;
  --rail-node: rgba(24, 27, 34, 0.26);
  --rail-node-on: #0e3ab8;
  --backdrop: rgba(24, 27, 34, 0.44);
  --mat: #101319;
}

*, *::before, *::after { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; text-autospace: normal; scroll-behavior: smooth; }
body {
  margin: 0;
  padding-bottom: 88px;
  background: var(--glow), var(--bg);
  background-repeat: no-repeat;
  color: var(--ink);
  font: 14.5px/1.72 var(--sans);
  -webkit-font-smoothing: antialiased;
}
button { font: inherit; color: inherit; cursor: pointer; }
.plain { border: none; background: transparent; padding: 0; }
.row { display: flex; align-items: center; gap: 8px; }
.between { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
.wrap-row { flex-wrap: wrap; }
.stack { display: flex; flex-direction: column; }
.ico { display: inline-block; vertical-align: -2px; flex-shrink: 0; }
:root:not([data-theme="light"]) .ico-moon, :root[data-theme="light"] .ico-sun { display: none; }
.num { font-variant-numeric: tabular-nums; }
.mono, .file-chip, .handle-code, .shot-num, .shot-code, .shot-tc, .shot-dur {
  font-family: var(--mono);
  font-variant-numeric: tabular-nums;
  text-autospace: no-autospace;
}
.muted { color: var(--ink-3); font-size: 13px; }
.sep { color: var(--line-3); user-select: none; }
:where(button, a, input, select, summary):focus-visible { outline: 2px solid var(--klein-ink); outline-offset: 2px; }
.unit-block, .shot-entry, .ledger-stage, .delivery-dock { scroll-margin-top: 64px; }
@keyframes jumpFlash { 0% { background: var(--klein-soft); box-shadow: inset 2px 0 0 0 var(--klein); } 100% { background: transparent; box-shadow: none; } }
.jump-flash { animation: jumpFlash 1.25s cubic-bezier(0.22, 1, 0.36, 1); }
.wrap, .topbar-in, .cmd-in { max-width: 1240px; margin: 0 auto; padding-inline: 36px; }

/* Masthead & Command Bar */
.topbar { background: var(--panel); border-bottom: 1px solid var(--line); }
.topbar-in { padding-block: 15px 14px; gap: 12px 24px; }
.brand { gap: 14px; min-width: 0; }
.ep-pill {
  height: 34px;
  padding: 0 12px;
  gap: 7px;
  border-radius: 8px;
  background: linear-gradient(180deg, rgba(27, 75, 255, 0.22) 0%, rgba(18, 52, 190, 0.13) 100%);
  border: 1px solid var(--klein-edge);
  box-shadow: inset 0 1px 0 rgba(164, 196, 255, 0.22);
  color: #cfe0ff;
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.04em;
  flex-shrink: 0;
}
:root[data-theme="light"] .ep-pill { background: var(--klein-soft); box-shadow: none; color: var(--klein-ink); }
.ep-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--klein); box-shadow: 0 0 8px rgba(59, 107, 255, 0.78); flex-shrink: 0; }
:root[data-theme="light"] .ep-dot { box-shadow: none; }
.brand-t { min-width: 0; }
.brand-t h1 { margin: 0; font-size: clamp(19px, 1.65vw, 22px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.3; text-wrap: balance; }
.brand-sub { margin-top: 2px; gap: 3px 9px; font-size: 12.5px; color: var(--ink-3); }
.plat-spec { gap: 6px; color: var(--ink-2); font-weight: 500; }
.aspect-box { display: inline-block; border: 1.4px solid var(--ink-3); border-radius: 1px; flex-shrink: 0; }
.top-utils { gap: 4px 16px; flex-shrink: 0; }
.util-btn { padding: 5px 0; font-size: 13px; font-weight: 500; color: var(--ink-3); gap: 5px; border-bottom: 1.5px solid transparent; transition: color 150ms ease, border-color 150ms ease; }
.util-btn:hover, .util-btn.is-open { color: var(--ink); }
.util-btn.is-open { border-bottom-color: var(--klein); }
.u-cnt { font-family: var(--mono); font-size: 11.5px; color: var(--ink-4); }
.util-btn.is-open .u-cnt { color: var(--klein-ink); }
.u-div { width: 1px; height: 12px; background: var(--line-2); }

.cmdbar { position: sticky; top: 0; z-index: 40; background: var(--bar-bg); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); border-bottom: 1px solid var(--line); }
.scroll-rail { position: absolute; left: 0; right: 0; bottom: -1px; height: 3.5px; background: var(--rail-track); pointer-events: none; }
.rail-segs { position: absolute; inset: 0; display: flex; gap: 2px; background: var(--rail-gap); }
.rail-seg { flex: 1; height: 100%; background: var(--rail-track); transition: background-color 220ms ease, opacity 220ms ease; }
.rail-seg[data-state="copied"] { background: var(--rail-seg-copied); }
.rail-seg[data-state="done"] { background: var(--rail-seg-done); }
.rail-seg.is-active { background: var(--rail-seg-active); }
body.scope-focus .rail-seg:not(.is-active) { opacity: 0.38; }
.rail-nodes { position: absolute; inset: 0; z-index: 1; }
.rail-node {
  position: absolute;
  top: 50%;
  width: 2px;
  height: 7px;
  border-radius: 1px;
  background: var(--rail-node);
  transform: translate(-50%, -50%);
  transition: background-color 180ms ease, height 180ms ease;
}
.rail-node.is-passed { background: var(--rail-node-on); height: 8px; }
body.scope-focus .rail-nodes { opacity: 0.28; }
.scroll-gauge {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  z-index: 2;
  width: 0%;
  background: var(--rail-beam);
  box-shadow: var(--rail-glow);
  border-radius: 0 2px 2px 0;
  transition: width 160ms cubic-bezier(0.22, 1, 0.36, 1);
}
.scroll-gauge::after {
  content: "";
  position: absolute;
  right: -1px;
  top: 50%;
  width: 3.5px;
  height: 9px;
  border-radius: 1.5px;
  background: var(--rail-tip);
  box-shadow: var(--rail-tip-ring);
  transform: translateY(-50%) scaleY(0.6);
  opacity: 0;
  transition: opacity 180ms ease, transform 180ms ease, right 140ms ease;
}
.scroll-rail[data-scrolled="1"] .scroll-gauge::after { opacity: 1; transform: translateY(-50%) scaleY(1); }
.scroll-rail[data-complete="1"] .scroll-gauge::after { right: 0; }
.cmd-in { min-height: 48px; gap: 8px 14px; }
.unit-nav { align-items: center; gap: 3px; min-height: 48px; }
.unit-nav-btn { position: relative; height: 30px; padding: 0 10px; border-radius: 6px; color: var(--ink-3); font: 500 12.5px var(--mono); gap: 6px; text-autospace: no-autospace; transition: color 150ms ease, background-color 150ms ease, box-shadow 150ms ease; }
.unit-nav-btn:hover { color: var(--ink); background: var(--hover); }
.unit-nav-btn.is-active { color: var(--ink); font-weight: 600; background: var(--klein-soft); box-shadow: inset 0 0 0 1px var(--klein-line); }
:root[data-theme="light"] .unit-nav-btn.is-active { color: var(--klein-ink); }
.tally-dot { width: 5.5px; height: 5.5px; border-radius: 50%; border: 1.4px solid currentColor; opacity: 0.55; flex-shrink: 0; }
.unit-nav-btn.is-active .tally-dot { opacity: 1; border-color: var(--klein-ink); }
[data-state="copied"] > .tally-dot, .tally-dot[data-state="copied"] { opacity: 1; border-color: var(--klein-ink); background: var(--klein-ink); }
[data-state="done"] > .tally-dot, .tally-dot[data-state="done"] { opacity: 1; border-color: var(--ok); background: var(--ok); }
.shot-jump-select {
  height: 30px;
  width: 142px;
  padding: 0 9px;
  border-radius: 5px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--ink-2);
  font: 12px var(--mono);
  text-autospace: no-autospace;
  cursor: pointer;
}
.shot-jump-select:hover { border-color: var(--line-2); color: var(--ink); }
.shot-jump-select:focus { outline: none; border-color: var(--klein-edge); }
.search-wrap {
  height: 30px;
  padding: 0 10px;
  gap: 7px;
  border-radius: 5px;
  border: 1px solid var(--line);
  background: var(--inset);
  color: var(--ink-3);
  flex: 1 1 170px;
  min-width: 150px;
  max-width: 248px;
}
.search-wrap:focus-within { border-color: var(--klein-edge); color: var(--klein-ink); }
.search-input { width: 100%; border: none; background: transparent; color: var(--ink); font: 12.5px var(--sans); outline: none; }
.search-input::placeholder { color: var(--ink-4); }
.filter-status, .copy-progress { font-size: 12.5px; color: var(--klein-ink); font-weight: 500; white-space: nowrap; }
.copy-progress { font-family: var(--mono); font-size: 12px; }
.filter-status[hidden], .copy-progress[hidden] { display: none; }
.cmd-right { margin-left: auto; gap: 10px; flex-shrink: 0; }
.seg-switch { display: inline-flex; padding: 2px; height: 30px; border-radius: 7px; background: var(--surface); border: 1px solid var(--line); }
.seg-switch button { border: none; border-radius: 5px; height: 100%; padding: 0 10px; background: transparent; color: var(--ink-3); font-size: 12px; font-weight: 500; white-space: nowrap; transition: background-color 150ms ease, color 150ms ease; }
.seg-switch button:hover { color: var(--ink); }
.seg-switch button.is-active { background: var(--seg-bg); color: var(--seg-ink); box-shadow: var(--seg-shadow); }

/* Contact Strip & Drawers */
.contact-strip { padding: 20px 0 4px; display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 13px; }
.contact-frame { gap: 6px; text-decoration: none; color: inherit; }
.contact-media { position: relative; aspect-ratio: 16 / 9; max-height: 132px; border-radius: 8px; overflow: hidden; background: var(--mat); border: 1px solid var(--line-2); transition: border-color 180ms ease, box-shadow 180ms ease; }
.contact-strip.is-compact .contact-media { aspect-ratio: auto; height: 54px; background: var(--panel); }
.contact-strip.is-compact .contact-scrim { display: none; }
.contact-strip.is-compact .contact-uid { top: 10px; bottom: auto; left: 12px; color: var(--ink); }
.contact-strip.is-compact .contact-frame.is-active .contact-uid { color: var(--klein-ink); }
.contact-strip.is-compact .contact-dur { top: 30px; bottom: auto; left: 12px; right: auto; color: var(--ink-3); }
.contact-strip.is-compact .contact-tally-btn { top: 10px; right: 10px; background: var(--surface); border-color: var(--line-2); color: var(--ink-3); }
.contact-frame:hover .contact-media { border-color: var(--klein-edge); }
.contact-frame.is-active .contact-media { border-color: var(--klein-edge); box-shadow: 0 0 0 1px var(--klein-line), 0 10px 24px -10px rgba(27, 75, 255, 0.44); }
:root[data-theme="light"] .contact-frame.is-active .contact-media { border-color: var(--klein); box-shadow: 0 0 0 2px rgba(13, 56, 189, 0.16), 0 8px 18px -10px rgba(13, 56, 189, 0.30); }
.contact-media img, .chapter-still img, .asset-thumb-btn img { width: 100%; height: 100%; object-fit: cover; display: block; transition: transform 300ms cubic-bezier(0.22, 1, 0.36, 1); }
.contact-frame:hover .contact-media img, .chapter-still:hover img, .asset-card:hover .asset-thumb-btn img { transform: scale(1.035); }
.contact-media-ph { width: 100%; height: 100%; justify-content: center; font: 600 14px var(--mono); color: #6b748c; }
.contact-scrim { position: absolute; inset: 0; background: linear-gradient(180deg, rgba(6, 8, 14, 0.16) 0%, transparent 42%, rgba(6, 8, 14, 0.88) 100%); pointer-events: none; }
.contact-uid, .contact-dur { position: absolute; bottom: 7px; font-family: var(--mono); text-autospace: no-autospace; }
.contact-uid { left: 9px; font-size: 12px; font-weight: 600; color: #f4f7ff; }
.contact-frame.is-active .contact-uid { color: #9fc0ff; }
.contact-dur { right: 9px; font-size: 11px; color: #cbd4e6; }
.contact-tally-btn {
  position: absolute;
  top: 6px;
  right: 6px;
  width: 22px;
  height: 22px;
  padding: 0;
  border: 1px solid rgba(255, 255, 255, 0.28);
  border-radius: 50%;
  background: rgba(9, 11, 16, 0.74);
  backdrop-filter: blur(4px);
  color: #e4eaf7;
  justify-content: center;
}
.contact-tally-btn:hover { background: rgba(9, 11, 16, 0.9); border-color: var(--klein-edge); }
.contact-sub { font-size: 12px; color: var(--ink-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; padding: 0 2px; }
.contact-frame.is-active .contact-sub { color: var(--ink); font-weight: 500; }

.ledger-stage { margin-top: 16px; }
.ledger-panel { display: none; background: var(--panel); border: 1px solid var(--line-2); border-radius: 11px; padding: 18px 22px 20px; margin-bottom: 12px; }
.ledger-panel.is-open { display: block; }
.ledger-head { align-items: baseline; padding-bottom: 12px; border-bottom: 1px solid var(--line); margin-bottom: 14px; }
.ledger-head h2 { margin: 0; font-size: 15.5px; font-weight: 600; }
.asset-grid { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; }
.asset-card { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; overflow: hidden; transition: border-color 150ms ease; }
:root[data-theme="light"] .asset-card { background: var(--panel); }
.asset-card:hover { border-color: var(--klein-edge); }
.asset-thumb-btn { display: block; width: 100%; aspect-ratio: 4 / 3; padding: 0; border: none; background: var(--mat); overflow: hidden; }
.asset-thumb-btn img { object-position: center 14%; }
.asset-thumb-btn img.is-portrait { object-fit: contain; padding: 3px; }
.asset-ph { width: 100%; height: 100%; justify-content: center; align-items: center; gap: 4px; padding: 10px; text-align: center; background: var(--prompt-bg); }
.asset-ph-code { font: 600 12.5px var(--mono); color: var(--ink-2); }
.asset-ph-note { font-size: 11.5px; color: var(--ink-3); }
.asset-ph-note.is-warn { color: var(--amber); font-weight: 500; }
.asset-card-body { padding: 9px 10px 10px; gap: 5px; }
.asset-name-btn { font-size: 13px; font-weight: 600; text-align: left; }
.asset-name-btn:hover, .asset-units a:hover { color: var(--klein-ink); }
.asset-code { font: 11px var(--mono); color: var(--ink-4); flex-shrink: 0; }
.asset-units { gap: 5px; font-size: 11.5px; color: var(--ink-3); }
.asset-units a { color: var(--ink-3); text-decoration: none; font: 11px var(--mono); }
.asset-filter-link { color: var(--klein-ink); font-size: 11.5px; font-weight: 500; }
.asset-filter-link:hover, .step-sid:hover { text-decoration: underline; }
.audio-strip { margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--line); gap: 8px 14px; }
.audio-strip-label { font-size: 12px; font-weight: 600; color: var(--ink-3); gap: 6px; }
.wrap table { width: 100%; border-collapse: collapse; font-size: 13px; }
.wrap table.upload-table { font-size: 12.5px; }
.wrap th { text-align: left; font-size: 11.5px; font-weight: 500; color: var(--ink-4); padding: 6px 9px; border-bottom: 1px solid var(--line-2); }
.wrap td { padding: 7px 9px; border-bottom: 1px solid var(--line); color: var(--ink-2); vertical-align: top; }
.upload-table td { vertical-align: middle; }
.wrap tbody tr:last-child td { border-bottom: none; }
.upload-table tbody tr:hover td { background: var(--hover); }
.upload-table tbody tr.is-checked td { opacity: 0.48; }
.upload-table tbody tr.is-checked .file-chip { text-decoration: line-through; }
.state-step { display: flex; gap: 10px; padding: 2px 0; }
.step-sid { flex-shrink: 0; font-size: 12px; font-weight: 500; color: var(--klein-ink); text-decoration: none; min-width: 72px; }
.qa-list { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px 24px; }
.qa-list label { display: flex; align-items: flex-start; gap: 9px; font-size: 13.5px; color: var(--ink-2); cursor: pointer; }
.qa-list input, .upload-chk { accent-color: var(--klein); cursor: pointer; }
.qa-list input { margin-top: 4px; }

/* Focus Bar, Unit Chapters & Shot Stream */
.focus-nav-bar { display: none; padding: 10px 16px; margin-top: 18px; background: var(--panel); border: 1px solid var(--line-2); border-radius: 8px; }
body.scope-focus .focus-nav-bar { display: flex; }
body.scope-focus .contact-strip, body.scope-focus .dir-upload-peek { display: none; }
.unit-block { margin-top: 34px; }
body.scope-focus .unit-block { margin-top: 18px; }
.chapter-head { display: grid; grid-template-columns: 132px minmax(0, 1fr) auto; gap: 20px; align-items: center; padding-bottom: 16px; border-bottom: 1px solid var(--line-2); }
.chapter-head.no-still { grid-template-columns: minmax(0, 1fr) auto; }
.chapter-still { aspect-ratio: 16 / 9; padding: 0; border: 1px solid var(--line-2); border-radius: 8px; background: var(--mat); overflow: hidden; display: block; }
.chapter-meta-row { align-items: baseline; gap: 6px 10px; }
.chapter-uid { font: 600 13px var(--mono); color: var(--ink-3); letter-spacing: 0.03em; }
.chapter-meta-row h2 { margin: 0; font-size: 18.5px; font-weight: 600; letter-spacing: -0.01em; }
.chapter-specs { font: 12px var(--mono); color: var(--ink-3); }
.unit-transition { margin-top: 4px; font-size: 12.5px; color: var(--ink-3); }
.unit-turn { margin: 6px 0 0; font-size: 13.5px; line-height: 1.68; color: var(--ink-2); max-width: 72ch; }
.turn-label { color: var(--ink-4); font-size: 12px; font-weight: 500; margin-right: 8px; }
.chapter-right { align-items: flex-end; gap: 10px; }
.cast-strip { gap: 5px; }
.cast-avatar { width: 32px; height: 32px; padding: 0; border-radius: 6px; border: 1px solid var(--line-2); background: var(--mat); overflow: hidden; transition: border-color 150ms ease, transform 150ms ease; }
.cast-avatar:hover { border-color: var(--klein-edge); transform: translateY(-1px); }
.cast-avatar img { width: 100%; height: 100%; object-fit: cover; object-position: center 18%; display: block; }
.chapter-actions { gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
.chapter-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 11px;
  border-radius: 6px;
  font-size: 12.5px;
  font-weight: 500;
  line-height: 1;
  white-space: nowrap;
  transition: background-color 150ms ease, border-color 150ms ease, color 150ms ease, box-shadow 150ms ease, transform 90ms ease;
}
.chapter-btn:active { transform: translateY(0.5px) scale(0.985); }
.chapter-btn-prompt {
  background: linear-gradient(180deg, rgba(36, 84, 255, 0.19) 0%, rgba(27, 69, 224, 0.12) 100%);
  border: 1px solid rgba(102, 146, 255, 0.44);
  color: #d7e5ff;
  box-shadow: inset 0 1px 0 rgba(180, 208, 255, 0.18), 0 1px 2px rgba(0, 0, 0, 0.28);
}
.chapter-btn-prompt .ico { color: #8cb3ff; transition: transform 150ms ease, color 150ms ease; }
.chapter-btn-prompt:hover {
  background: linear-gradient(180deg, rgba(46, 98, 255, 0.34) 0%, rgba(30, 76, 240, 0.24) 100%);
  border-color: rgba(132, 173, 255, 0.76);
  color: #ffffff;
  box-shadow: inset 0 1px 0 rgba(204, 226, 255, 0.28), 0 4px 12px -4px rgba(27, 75, 255, 0.48);
}
.chapter-btn-prompt:hover .ico { color: #ffffff; transform: translateY(1px); }
:root[data-theme="light"] .chapter-btn-prompt {
  background: linear-gradient(180deg, #ecf1fc 0%, #e1eaf9 100%);
  border-color: rgba(14, 58, 184, 0.34);
  color: #0c33a8;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.72), 0 1px 2px rgba(14, 58, 184, 0.08);
}
:root[data-theme="light"] .chapter-btn-prompt .ico { color: #0e3ab8; }
:root[data-theme="light"] .chapter-btn-prompt:hover {
  background: linear-gradient(180deg, #e1eaf9 0%, #d3e0f7 100%);
  border-color: #0e3ab8;
  color: #08278c;
  box-shadow: 0 3px 10px -4px rgba(14, 58, 184, 0.28);
}
.chapter-btn-focus {
  background: var(--surface);
  border: 1px solid var(--line-2);
  color: var(--ink-2);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05), 0 1px 2px rgba(0, 0, 0, 0.24);
}
.chapter-btn-focus .ico { color: var(--ink-3); transition: color 150ms ease; }
.chapter-btn-focus:hover { background: #222836; border-color: var(--line-3); color: var(--ink); }
.chapter-btn-focus:hover .ico { color: var(--klein-ink); }
.chapter-btn-focus.is-focused {
  background: #131720;
  border-color: var(--line-3);
  color: var(--ink);
  box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.44);
}
.chapter-btn-focus.is-focused .ico { color: var(--klein-ink); }
.chapter-btn-focus.is-focused .ico circle { fill: currentColor; }
:root[data-theme="light"] .chapter-btn-focus { background: var(--panel); box-shadow: 0 1px 2px rgba(24, 27, 34, 0.05); }
:root[data-theme="light"] .chapter-btn-focus:hover { background: var(--inset); border-color: var(--line-3); color: var(--ink); }
:root[data-theme="light"] .chapter-btn-focus.is-focused { background: var(--surface); border-color: var(--line-3); color: var(--ink); box-shadow: inset 0 1px 2px rgba(24, 27, 34, 0.10); }

.unit-context { border-bottom: 1px solid var(--line); }
details > summary { list-style: none; color: var(--ink-3); cursor: pointer; display: inline-flex; align-items: center; gap: 6px; user-select: none; font-size: 12px; transition: color 140ms ease; }
.unit-context > summary { display: flex; padding: 10px 0; font-size: 12.5px; }
details > summary::-webkit-details-marker { display: none; }
details > summary::before { content: "▸"; font-size: 10.5px; color: var(--ink-4); transition: transform 150ms ease; }
details[open] > summary::before { transform: rotate(90deg); color: var(--klein-ink); }
details > summary:hover { color: var(--ink); }
.reveal-box { border-radius: 8px; background: var(--inset); border: 1px solid var(--line); display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px 28px; line-height: 1.66; color: var(--ink-2); }
.unit-context-body { margin: 0 0 14px; padding: 14px 18px; font-size: 13px; }
.shot-audit-body { margin-top: 10px; padding: 12px 16px; font-size: 12.5px; }
.ctx-k, .audit-h { display: block; font-size: 11.5px; font-weight: 600; color: var(--ink-3); margin-bottom: 5px; }
.ctx-state-list { gap: 4px; }
.reveal-box strong { color: var(--ink); font-weight: 500; }
.ctx-axis { grid-column: 1 / -1; padding-top: 10px; border-top: 1px solid var(--line); }
.unit-blocking > summary { justify-content: flex-start; gap: 10px; padding: 11px 0; }
.blocking-sum-left { display: inline-flex; align-items: center; gap: 6px; flex-wrap: wrap; color: var(--ink-2); font-weight: 600; }
.blocking-sum-meta { font-weight: 400; font-size: 12px; color: var(--ink-3); }
.blocking-sum-right { display: inline-flex; align-items: center; gap: 10px; margin-left: auto; flex-shrink: 0; }
.blocking-sum-hint { font-size: 11.5px; color: var(--ink-4); font-weight: 500; }
.blocking-zoom-btn { height: 26px; padding: 0 10px; font-size: 11.5px; line-height: 1; }
.unit-blocking-body { margin: 0 0 16px; }
.blocking-stage { position: relative; border-radius: 10px; background: var(--mat); border: 1px solid var(--line-2); overflow: hidden; cursor: zoom-in; transition: border-color 160ms ease, box-shadow 160ms ease; }
.blocking-stage:hover { border-color: var(--klein-edge); box-shadow: 0 10px 28px rgba(0, 0, 0, 0.34); }
:root[data-theme="light"] .blocking-stage { box-shadow: 0 4px 16px rgba(15, 23, 42, 0.08); }
.blocking-stage img { display: block; width: 100%; height: auto; user-select: none; }
.blocking-modal-cap { display: flex; justify-content: space-between; gap: 8px 16px; flex-wrap: wrap; font-size: 12px; color: var(--ink-3); }

.shot-entry { padding: 20px 14px 18px 16px; margin: 0 -14px; border-bottom: 1px solid var(--line); border-left: 2px solid transparent; border-radius: 5px; transition: background-color 160ms ease, border-left-color 160ms ease; }
.shot-entry:hover { background: var(--hover); border-left-color: var(--klein-edge); }
.shot-top { align-items: baseline; gap: 6px 16px; margin-bottom: 12px; }
.shot-id-group { align-items: baseline; gap: 10px; }
.shot-num { font-size: 20px; font-weight: 500; line-height: 1; color: var(--klein-ink); letter-spacing: -0.02em; }
.shot-code { font-size: 12px; color: var(--ink-3); }
.shot-tc { font-size: 12.5px; color: var(--ink-2); font-weight: 500; }
.shot-dur, .sig-quiet { font-size: 11.5px; color: var(--ink-3); padding: 1px 7px; border-radius: 4px; background: var(--surface); border: 1px solid var(--line); }
.shot-optics { font-size: 12.5px; color: var(--ink-3); gap: 6px 8px; }
.plan-label { color: var(--ink); font-weight: 500; }
.plan-en { color: var(--ink-4); font-size: 11.5px; margin-left: 5px; }
.sig-axis { font-size: 11.5px; font-weight: 500; color: var(--teal); padding: 1px 7px; border-radius: 4px; background: var(--teal-soft); border: 1px solid var(--teal-line); }
.shot-body { display: grid; grid-template-columns: minmax(0, 1.38fr) minmax(0, 1fr); gap: 36px; align-items: start; }
.act-flow { margin: 0 0 9px; line-height: 1.78; color: var(--ink-2); }
.act-flow.is-sfx-only { color: var(--ink-3); font-size: 13.5px; line-height: 1.66; }
.act-flow:last-child { margin-bottom: 0; }
.speech-line { display: flex; align-items: baseline; gap: 10px; margin: 10px 0; padding: 9px 14px; border-radius: 0 6px 6px 0; background: var(--inset); border-left: 2.5px solid var(--klein); line-height: 1.66; }
.speech-spk { font-size: 12.5px; font-weight: 600; color: var(--ink); flex-shrink: 0; }
.speech-txt { min-width: 0; flex: 1; color: var(--ink-2); }
.acting-note { margin-top: 9px; font-size: 13.5px; line-height: 1.66; color: var(--ink-2); }
.acting-note strong { color: var(--ink); font-weight: 600; }
.cut-line { margin-top: 10px; display: flex; gap: 8px; font-size: 12.5px; color: var(--ink-3); line-height: 1.6; }
.cut-k { color: var(--ink-4); font-weight: 500; flex-shrink: 0; }
.shot-craft { gap: 7px; padding-left: 20px; border-left: 1px solid var(--line); }
.craft-row { display: grid; grid-template-columns: 36px minmax(0, 1fr); gap: 10px; font-size: 13px; line-height: 1.64; color: var(--ink-2); }
.craft-k { color: var(--ink-4); font-size: 12px; padding-top: 1px; }
.craft-row.is-bridge .craft-k { color: var(--teal); font-weight: 500; }
.craft-row.is-read .craft-k { color: var(--amber); font-weight: 600; }
.craft-row.is-read .craft-v { color: var(--amber-text); font-weight: 500; }
.shot-audit { margin-top: 12px; }
.audit-tag { margin-right: 5px; color: var(--ink-2); font-weight: 500; }

.handoff-note { margin: 0; padding: 10px 20px 12px; border-top: 1px solid var(--line); background: var(--panel); font-size: 12px; line-height: 1.62; color: var(--ink-3); }
.handoff-note strong { color: var(--ink-2); }

/* Delivery Dock & Modal */
.delivery-dock { position: relative; margin-top: 22px; border-radius: 11px; overflow: hidden; background: var(--panel); border: 1px solid var(--line-2); }
.delivery-dock::before { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 1.5px; background: var(--dock-glow); pointer-events: none; }
.upload-manifest { display: none; padding: 14px 20px 16px; border-bottom: 1px solid var(--line); background: var(--panel); }
body.scope-focus .upload-manifest, .unit-block.show-upload-in-dir .upload-manifest { display: block; }
.upload-head { margin-bottom: 8px; }
.upload-head h3, .prompt-bar h3 { margin: 0; font-size: 13.5px; font-weight: 600; }
.upload-progress { gap: 10px; font-size: 12px; color: var(--ink-2); font-weight: 500; }
.upload-progress.is-complete .up-count { color: var(--ok); font-weight: 600; }
.up-clear-btn { font-size: 12px; color: var(--ink-3); }
.up-clear-btn:hover { color: var(--ink); }
.upload-chk { width: 14px; height: 14px; }
.up-slot-cell { gap: 9px; color: var(--ink); font-weight: 500; }
.up-thumb, .up-thumb-ph { width: 28px; height: 28px; border-radius: 4px; border: 1px solid var(--line-2); flex-shrink: 0; }
.up-thumb { object-fit: cover; object-position: center 20%; background: var(--mat); }
.up-thumb-ph { background: var(--surface); color: var(--ink-3); font-size: 11px; justify-content: center; }
.file-chip {
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  overflow-wrap: anywhere;
  text-align: left;
  padding: 3px 9px;
  border-radius: 4px;
  background: var(--surface);
  border: 1px solid var(--line);
  font-size: 12px;
  transition: border-color 140ms ease, background-color 140ms ease, color 140ms ease;
}
:root[data-theme="light"] .file-chip { background: var(--inset); border-color: var(--line-2); }
.file-chip:hover { border-color: var(--klein-edge); color: var(--klein-ink); }
.file-chip.chip-copied { border-color: var(--ok); background: var(--ok-soft); color: var(--ok); }
.handle-code { color: var(--klein-ink); font-size: 12px; font-weight: 500; white-space: nowrap; }
.up-caution { display: inline-block; margin-left: 8px; padding: 1px 7px; border-radius: 4px; background: var(--amber-soft); color: var(--amber); font-size: 11.5px; font-weight: 500; }
.upload-empty { font-size: 12.5px; color: var(--ink-3); padding: 6px 0; }
.prompt-panel { background: var(--prompt-bg); }
.prompt-bar { padding: 12px 20px; gap: 10px 16px; border-bottom: 1px solid var(--line); background: var(--panel); }
.prompt-meta { font-size: 12px; color: var(--ink-3); }
.copy-ts { font: 11.5px var(--mono); color: var(--ok); }
.btn-ghost, .btn-klein { height: 30px; border-radius: 5px; font-weight: 500; display: inline-flex; align-items: center; gap: 6px; transition: border-color 140ms ease, color 140ms ease, background-color 140ms ease, filter 140ms ease; }
.btn-ghost { padding: 0 11px; border: 1px solid var(--line-2); background: transparent; color: var(--ink-2); font-size: 12px; }
.btn-ghost:hover { border-color: var(--line-3); color: var(--ink); background: var(--hover); }
.btn-ghost:disabled { opacity: 0.36; cursor: not-allowed; }
.btn-klein { padding: 0 14px; border: 1px solid rgba(114, 156, 255, 0.42); background: linear-gradient(180deg, var(--klein-top) 0%, var(--klein-bot) 100%); color: #fff; font-size: 12.5px; box-shadow: var(--klein-shadow); }
.btn-klein:hover { filter: brightness(1.08); }
.btn-klein.copied { background: var(--ok); border-color: var(--ok); box-shadow: none; }
pre.prompt-block { margin: 0; padding: 16px 20px 18px; font: 13.5px/1.78 var(--sans); color: var(--ink-2); white-space: pre-wrap; word-break: break-word; overflow-x: auto; }
.prompt-panel.is-collapsed pre.prompt-block { max-height: 112px; overflow: hidden; -webkit-mask-image: linear-gradient(180deg, #000 54%, transparent 100%); mask-image: linear-gradient(180deg, #000 54%, transparent 100%); }

.empty-state { margin-top: 28px; padding: 36px 20px; text-align: center; color: var(--ink-3); border: 1px dashed var(--line-2); border-radius: 8px; }
.atelier-footer { margin-top: 48px; padding-top: 16px; border-top: 1px solid var(--line); gap: 8px 20px; font-size: 12px; color: var(--ink-4); }
dialog.asset-modal { padding: 0; border: 1px solid var(--line-2); border-radius: 11px; background: var(--panel); color: var(--ink); width: min(640px, calc(100vw - 32px)); max-height: calc(100vh - 48px); box-shadow: 0 24px 64px rgba(0, 0, 0, 0.55); }
dialog.asset-modal::backdrop { background: var(--backdrop); backdrop-filter: blur(6px); }
.modal-head { padding: 14px 20px; border-bottom: 1px solid var(--line); }
.modal-head h3 { margin: 0; font-size: 15.5px; font-weight: 600; }
.modal-body { padding: 18px 20px 20px; overflow-y: auto; max-height: calc(100vh - 120px); }
.modal-img-wrap { margin-bottom: 16px; border-radius: 8px; overflow: hidden; background: var(--mat); border: 1px solid var(--line-2); display: flex; justify-content: center; }
.modal-img-wrap img { max-width: 100%; max-height: 300px; object-fit: contain; display: block; }
dialog.asset-modal.is-wide { width: min(95vw, 1520px); max-height: 94vh; }
dialog.asset-modal.is-wide .modal-body { max-height: calc(94vh - 58px); padding: 14px 18px 18px; }
dialog.asset-modal.is-wide .modal-img-wrap { margin-bottom: 10px; }
dialog.asset-modal.is-wide .modal-img-wrap img { width: 100%; max-height: none; }
.modal-kv { gap: 10px; font-size: 13px; }
.modal-row { display: grid; grid-template-columns: 74px minmax(0, 1fr); gap: 12px; align-items: baseline; }
.modal-k { color: var(--ink-4); font-size: 12px; }
.modal-v { color: var(--ink-2); line-height: 1.62; }
.modal-v.is-warn { color: var(--amber); font-weight: 500; }
.asset-copy-block { margin: 0; padding: 10px 12px; border-radius: 5px; background: var(--prompt-bg); border: 1px solid var(--line); font: 12.5px/1.66 var(--sans); color: var(--ink-2); white-space: pre-wrap; }

@media (max-width: 980px) {
  .wrap, .topbar-in, .cmd-in { padding-inline: 20px; }
  .topbar-in { padding-block: 11px 10px; gap: 8px 16px; }
  .cmd-in { padding-block: 7px; min-height: auto; gap: 7px 9px; }
  .unit-nav { min-height: 30px; gap: 2px; }
  .unit-nav-btn { height: 28px; padding: 0 7px; border-radius: 5px; }
  .shot-jump-select { width: 120px; }
  .search-wrap { flex: 1 1 120px; max-width: none; }
  .copy-progress { font-size: 11px; }
  .contact-strip { gap: 9px; }
  .chapter-head { grid-template-columns: 110px minmax(0, 1fr); }
  .chapter-right { grid-column: 1 / -1; flex-direction: row; justify-content: space-between; align-items: center; gap: 10px; }
  .chapter-actions { margin-left: auto; }
  .shot-body { grid-template-columns: minmax(0, 1fr); gap: 14px; }
  .shot-craft { margin-top: 2px; padding: 12px 14px; border-left: none; border-top: 1px solid var(--line-2); border-radius: 0 0 6px 6px; background: var(--inset); }
  .asset-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .reveal-box, .qa-list { grid-template-columns: minmax(0, 1fr); }
  .blocking-sum-hint { display: none; }
}
@media (max-width: 640px) {
  .contact-strip, .asset-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .chapter-head { grid-template-columns: minmax(0, 1fr); }
  .chapter-still { max-width: 180px; }
  .upload-manifest { overflow-x: auto; }
}
@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  *, *::before, *::after { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
}
@media print {
  :root { --bg: #fff; --panel: #fff; --surface: #f4f6fa; --prompt-bg: #fff; --ink: #111; --ink-2: #333; --ink-3: #555; --line: #ddd; --line-2: #ccc; }
  .cmdbar, .top-utils, .chapter-actions, .focus-nav-bar, .blocking-zoom-btn, .blocking-sum-hint { display: none !important; }
  .prompt-panel.is-collapsed pre.prompt-block { max-height: none; -webkit-mask-image: none; mask-image: none; }
  .upload-manifest { display: block !important; }
  .shot-entry, .delivery-dock, .unit-blocking { break-inside: avoid; }
}
```

## 7. Embedded Offline Script (`<script>`)

```javascript
(() => {
  const root = document.documentElement, body = document.body;
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => Array.from(c.querySelectorAll(s));
  const json = (id) => { try { return JSON.parse($(id)?.textContent || "{}"); } catch { return {}; } };
  const KEY = "mise_obsidian_klein_v1:" + (document.title || "default");
  const load = () => { try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch { return {}; } };
  const save = (p) => { try { localStorage.setItem(KEY, JSON.stringify({ ...load(), ...p })); } catch {} };

  const flash = (el) => { if (!el) return; el.classList.remove("jump-flash"); void el.offsetWidth; el.classList.add("jump-flash"); };
  const copyText = (text, btn, isChip) => {
    const ok = () => {
      if (!btn) return;
      if (isChip) { btn.classList.add("chip-copied"); setTimeout(() => btn.classList.remove("chip-copied"), 1400); return; }
      const t = $(".btn-lbl", btn) || btn;
      btn.dataset.orig ||= t.textContent;
      t.textContent = "已复制";
      btn.classList.add("copied");
      setTimeout(() => { t.textContent = btn.dataset.orig; btn.classList.remove("copied"); }, 1600);
    };
    const fb = () => {
      const ta = Object.assign(document.createElement("textarea"), { value: text, readOnly: true });
      ta.style.cssText = "position:fixed;left:-9999px;opacity:0";
      document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); } catch {}
      ta.remove(); ok();
    };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(ok, fb); else fb();
  };

  const thumbs = json("#assetThumbData"), details = json("#assetDetailData");
  $$("img[data-thumb-ref]").forEach((img) => { const s = thumbs[img.dataset.thumbRef]; if (s) img.src = s; else img.style.display = "none"; });

  const rail = $("#scrollRail"), gauge = $("#scrollGauge"), railNodes = $$(".rail-node");
  const updateGauge = () => {
    if (!gauge) return;
    const h = root.scrollHeight - window.innerHeight;
    const pct = h > 0 ? Math.min(100, Math.max(0, (window.scrollY / h) * 100)) : 0;
    gauge.style.width = pct.toFixed(2) + "%";
    if (rail) {
      rail.dataset.scrolled = pct > 0.2 ? "1" : "0";
      rail.dataset.complete = pct >= 99.4 ? "1" : "0";
    }
    railNodes.forEach((n) => n.classList.toggle("is-passed", pct >= parseFloat(n.dataset.railPos || "101")));
  };
  window.addEventListener("scroll", updateGauge, { passive: true });
  window.addEventListener("resize", updateGauge, { passive: true });

  const unitIds = $$(".unit-block").map((el) => el.dataset.unitId);
  let activeUid = unitIds[0] || "";

  const setTheme = (t, persist) => {
    t === "light" ? root.setAttribute("data-theme", "light") : root.removeAttribute("data-theme");
    $$("[data-theme-toggle] .theme-lbl").forEach((el) => { el.textContent = t === "light" ? "暗室" : "日间"; });
    if (persist) save({ theme: t });
  };

  const applySearch = () => {
    const q = ($("#searchInput")?.value || "").trim().toLowerCase(), isFocus = body.classList.contains("scope-focus");
    let total = 0, vis = 0, activeVis = 0;
    $$(".unit-block").forEach((u) => {
      let uVis = 0;
      $$(".shot-entry", u).forEach((card) => {
        total += 1;
        const show = !q || card.textContent.toLowerCase().includes(q) || (card.dataset.assets || "").toLowerCase().includes(q);
        card.hidden = !show;
        const audit = $("details.shot-audit", card);
        if (audit && q && show && !(($(".shot-top", card)?.textContent || "") + ($(".shot-body", card)?.textContent || "")).toLowerCase().includes(q) && audit.textContent.toLowerCase().includes(q)) audit.open = true;
        if (show) { vis += 1; uVis += 1; }
      });
      if (u.dataset.unitId === activeUid) activeVis = uVis;
      u.hidden = isFocus ? u.dataset.unitId !== activeUid : Boolean(q) && uVis === 0;
    });
    const fs = $("#filterStatus"); if (fs) fs.hidden = !q;
    const fc = $("#filterCount");
    if (fc) fc.textContent = isFocus ? `本单元命中 ${activeVis} 镜（全集 ${vis} / ${total}）` : `命中 ${vis} / ${total} 镜`;
    const es = $("#emptyState");
    if (es) {
      const emptyHere = total > 0 && Boolean(q) && (isFocus ? activeVis === 0 : vis === 0);
      es.hidden = !emptyHere;
      es.dataset.orig ||= es.textContent;
      es.textContent = (isFocus && activeVis === 0 && vis > 0)
        ? `当前聚焦单元无匹配镜头（其他单元共命中 ${vis} 镜，可切回全集通览或清空搜索）。`
        : es.dataset.orig;
    }
  };
  window.resetSearch = () => { const si = $("#searchInput"); if (si) si.value = ""; applySearch(); };

  const syncView = (scope, uid, persist) => {
    if (scope) {
      const isFocus = scope === "focus";
      body.classList.toggle("scope-focus", isFocus);
      $$("[data-scope-mode]").forEach((b) => {
        const on = b.dataset.scopeMode === (isFocus ? "focus" : "all");
        b.classList.toggle("is-active", on);
        b.setAttribute("aria-pressed", String(on));
      });
      if (persist) save({ scopeMode: isFocus ? "focus" : "all" });
    }
    if (uid) activeUid = uid;
    $$(".unit-nav-btn[data-nav-unit]").forEach((b) => b.classList.toggle("is-active", b.dataset.navUnit === activeUid));
    $$(".contact-frame[data-cover-unit]").forEach((c) => c.classList.toggle("is-active", c.dataset.coverUnit === activeUid));
    $$(".rail-seg[data-rail-unit]").forEach((s) => s.classList.toggle("is-active", s.dataset.railUnit === activeUid));
    const isFocus = body.classList.contains("scope-focus"), i = unitIds.indexOf(activeUid);
    $$(".focus-trigger[data-focus-unit]").forEach((b) => {
      const on = isFocus && b.dataset.focusUnit === activeUid;
      b.classList.toggle("is-focused", on);
      b.setAttribute("aria-pressed", String(on));
      const lbl = $("span", b); if (lbl) lbl.textContent = on ? "已聚焦" : "聚焦单元";
      b.title = on ? "点击退出聚焦、返回全集通览" : "仅查看本单元分镜并自动展开上传清单";
    });
    $$(".unit-block").forEach((u) => { u.hidden = isFocus ? u.dataset.unitId !== activeUid : false; });
    const lbl = $("#focusLabel"); if (lbl && i >= 0) lbl.textContent = `单元聚焦 · ${activeUid}（${i + 1} / ${unitIds.length}）`;
    const prev = $("#focusPrevBtn"), next = $("#focusNextBtn");
    if (prev) prev.disabled = i <= 0;
    if (next) next.disabled = i < 0 || i >= unitIds.length - 1;
    applySearch();
    updateGauge();
  };

  const navUnit = (uid) => {
    syncView(null, uid, false);
    if (body.classList.contains("scope-focus")) window.scrollTo({ top: 0, behavior: "smooth" });
    else $("#unit-" + uid)?.scrollIntoView({ behavior: "smooth", block: "start" });
  };
  const jumpShot = (sid) => {
    const card = document.getElementById("shot-" + sid);
    if (!card) return;
    if (body.classList.contains("scope-focus") && card.dataset.unit) syncView(null, card.dataset.unit, false);
    card.scrollIntoView({ behavior: "smooth", block: "center" });
    flash(card);
  };
  const toggleLedger = (id, force) => {
    const target = document.getElementById(id);
    if (!target) return;
    const open = typeof force === "boolean" ? force : !target.classList.contains("is-open");
    $$(".ledger-panel").forEach((p) => p.classList.toggle("is-open", p === target && open));
    $$("[data-ledger-target]").forEach((b) => b.classList.toggle("is-open", b.dataset.ledgerTarget === id && open));
    if (open) target.scrollIntoView({ behavior: "smooth", block: "nearest" });
  };

  const STATES = ["idle", "copied", "done"];
  const TIPS = { idle: "未生成（点击切换状态）", copied: "已复制（点击标记已定版）", done: "已定版（点击重置）" };
  const setTally = (uid, st, persist) => {
    $$(`[data-tally-unit="${uid}"]`).forEach((el) => { el.dataset.state = st; if (el.tagName === "BUTTON") el.title = `${uid}：${TIPS[st] || ""}`; });
    if (persist) save({ unitStates: { ...(load().unitStates || {}), [uid]: st } });
  };
  const updateCopySummary = () => {
    const done = unitIds.filter((uid) => $(`[data-copy-ts="${uid}"]`)?.textContent).length, el = $("#copyProgress");
    if (el) { el.textContent = `已复制 ${done}/${unitIds.length}`; el.hidden = done === 0; }
  };
  const updateUpload = (box) => {
    const checks = $$(".upload-chk", box);
    if (!checks.length) return;
    let n = 0;
    checks.forEach((c) => { if (c.checked) n += 1; c.closest("tr")?.classList.toggle("is-checked", c.checked); });
    const cnt = $(".up-count", box); if (cnt) cnt.textContent = `已传 ${n}/${checks.length}`;
    $(".upload-progress", box)?.classList.toggle("is-complete", n === checks.length);
  };

  const esc = (s) => String(s ?? "").replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  const escAttr = (s) => esc(s).replace(/"/g, "&quot;");
  const openModal = (name) => {
    const d = details[name], modal = $("#assetModal");
    if (!d || !modal) return;
    modal.classList.remove("is-wide");
    $("#modalTitle").textContent = name + (d.code ? "  ·  " + d.code : "");
    const iw = $("#modalImgWrap"), src = thumbs[name];
    iw.innerHTML = src ? `<img src="${escAttr(src)}" alt="">` : ""; iw.hidden = !src;
    const rows = [
      d.file && ["精确文件", `<button type="button" class="file-chip mono" data-copy-text="${escAttr(d.file)}">${esc(d.file)}</button>${d.thumbNote ? ` <span class="muted">${esc(d.thumbNote)}</span>` : ""}`],
      d.caution && ["操作注意", esc(d.caution), " is-warn"],
      d.role && ["职责定位", esc(d.role)],
      d.lock && ["外观锚点", esc(d.lock)],
      d.units?.length && ["登场单元", `${d.units.map(esc).join(" · ")} &nbsp;<button type="button" class="plain asset-filter-link" data-filter-asset="${escAttr(name)}">按此资产筛镜 →</button>`],
      d.prompt && ["生图提示词", `<pre class="asset-copy-block" id="modalAssetPrompt">${esc(d.prompt)}</pre><div style="margin-top:8px;"><button type="button" class="btn-ghost" data-copy-target="modalAssetPrompt">复制生图词</button></div>`],
    ].filter(Boolean);
    $("#modalKv").innerHTML = rows.map(([k, v, c = ""]) => `<div class="modal-row"><span class="modal-k">${k}</span><span class="modal-v${c}">${v}</span></div>`).join("");
    modal.showModal ? modal.showModal() : modal.setAttribute("open", "");
  };
  const openBlocking = (uid) => {
    const stage = $(`.blocking-stage[data-open-blocking="${uid}"]`), img = stage && $("img", stage), modal = $("#assetModal");
    if (!stage || !img || !modal) return;
    modal.classList.add("is-wide");
    $("#modalTitle").textContent = stage.dataset.blockingTitle || `${uid} · 俯视空间与光影调度图`;
    const iw = $("#modalImgWrap");
    iw.innerHTML = `<img src="${escAttr(img.src)}" alt="${escAttr(img.alt)}">`; iw.hidden = false;
    $("#modalKv").innerHTML = `<div class="blocking-modal-cap"><span>${esc(stage.dataset.blockingCaption)}</span><span>矢量 SVG 离线内嵌 · 仅作导演与机位调度蓝图，严禁上传视频模型</span></div>`;
    modal.showModal ? modal.showModal() : modal.setAttribute("open", "");
  };

  $$("pre.prompt-block[data-unit-prompt]").forEach((pre) => {
    const m = $(`.prompt-meta[data-char-target="${pre.dataset.unitPrompt}"]`);
    if (m) m.textContent = pre.textContent.length.toLocaleString("en-US") + " 字";
  });

  document.addEventListener("click", (e) => {
    const t = e.target;
    if (t.closest("[data-theme-toggle]")) return setTheme(root.getAttribute("data-theme") === "light" ? "dark" : "light", true);
    let b;
    if ((b = t.closest("[data-scope-mode]"))) return syncView(b.dataset.scopeMode, activeUid, true);
    if ((b = t.closest("[data-nav-unit]"))) return navUnit(b.dataset.navUnit);
    if ((b = t.closest(".contact-tally-btn"))) { e.preventDefault(); e.stopPropagation(); return setTally(b.dataset.tallyUnit, STATES[(STATES.indexOf(b.dataset.state || "idle") + 1) % 3], true); }
    if ((b = t.closest(".contact-frame[data-cover-unit]"))) { e.preventDefault(); return navUnit(b.dataset.coverUnit); }
    if ((b = t.closest("[data-ledger-target]"))) return toggleLedger(b.dataset.ledgerTarget);
    if (t.closest("#focusPrevBtn")) { const i = unitIds.indexOf(activeUid); if (i > 0) navUnit(unitIds[i - 1]); return; }
    if (t.closest("#focusNextBtn")) { const i = unitIds.indexOf(activeUid); if (i >= 0 && i < unitIds.length - 1) navUnit(unitIds[i + 1]); return; }
    if (t.closest("#focusBackAllBtn")) return syncView("all", activeUid, true);
    if ((b = t.closest("[data-copy-target]"))) {
      const pre = document.getElementById(b.dataset.copyTarget);
      if (!pre) return;
      copyText(pre.textContent, b, false);
      const uid = pre.dataset.unitPrompt;
      if (uid) {
        const now = new Date(), hm = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
        const ts = $(`[data-copy-ts="${uid}"]`); if (ts) ts.textContent = "已复制 " + hm;
        save({ unitCopyTs: { ...(load().unitCopyTs || {}), [uid]: hm } });
        if (((load().unitStates || {})[uid] || "idle") === "idle") setTally(uid, "copied", true);
        updateCopySummary();
      }
      return;
    }
    if ((b = t.closest("[data-copy-text]"))) return copyText(b.dataset.copyText, b, true);
    if ((b = t.closest("[data-toggle-prompt]"))) { const p = b.closest(".prompt-panel"); if (p) b.textContent = p.classList.toggle("is-collapsed") ? "展开正文" : "收起正文"; return; }
    if ((b = t.closest("[data-peek-upload]"))) { const u = b.closest(".unit-block"); if (u) b.textContent = u.classList.toggle("show-upload-in-dir") ? "收起上传" : `上传清单 (${b.dataset.uploadCount || 0})`; return; }
    if ((b = t.closest("[data-jump-dock]"))) {
      const uid = b.dataset.jumpDock, u = $("#unit-" + uid), d = $("#dock-" + uid);
      if (u) { u.classList.add("show-upload-in-dir"); const pk = $("[data-peek-upload]", u); if (pk) pk.textContent = "收起上传"; }
      if (d) { d.scrollIntoView({ behavior: "smooth", block: "start" }); flash(d); }
      return;
    }
    if ((b = t.closest("[data-focus-unit]"))) return syncView(body.classList.contains("scope-focus") && activeUid === b.dataset.focusUnit ? "all" : "focus", b.dataset.focusUnit, true);
    if ((b = t.closest("[data-open-blocking]"))) { e.preventDefault(); e.stopPropagation(); return openBlocking(b.dataset.openBlocking); }
    if ((b = t.closest("[data-open-asset]"))) return openModal(b.dataset.openAsset);
    if ((b = t.closest("[data-filter-asset]"))) {
      const m = $("#assetModal"); if (m?.open) m.close();
      syncView("all", activeUid, false); toggleLedger("panel-assets", false);
      const si = $("#searchInput"); if (si) { si.value = b.dataset.filterAsset; applySearch(); }
      const first = $(".shot-entry:not([hidden])"); if (first) { first.scrollIntoView({ behavior: "smooth", block: "center" }); flash(first); }
      return;
    }
    if ((b = t.closest(".up-clear-btn"))) {
      const box = b.closest(".upload-manifest"), up = load().uploads || {};
      $$(".upload-chk", box).forEach((c) => { c.checked = false; delete up[c.dataset.uploadKey]; });
      updateUpload(box); return save({ uploads: up });
    }
    if ((b = t.closest('a[href^="#shot-"]'))) { e.preventDefault(); return jumpShot(b.getAttribute("href").slice(6)); }
    const modal = $("#assetModal");
    if (t.closest("#modalCloseBtn") || t === modal) modal?.close ? modal.close() : modal?.removeAttribute("open");
  });
  document.addEventListener("keydown", (e) => {
    if ((e.key === "Enter" || e.key === " ") && e.target.matches?.(".blocking-stage[data-open-blocking]")) {
      e.preventDefault(); openBlocking(e.target.dataset.openBlocking);
    }
  });

  document.addEventListener("change", (e) => {
    const t = e.target;
    if (t.id === "shotJumpSelect" && t.value) { jumpShot(t.value); t.value = ""; }
    else if (t.classList.contains("upload-chk")) { updateUpload(t.closest(".upload-manifest")); save({ uploads: { ...(load().uploads || {}), [t.dataset.uploadKey]: t.checked } }); }
    else if (t.dataset.qaIdx !== undefined) save({ qa: { ...(load().qa || {}), [t.dataset.qaIdx]: t.checked } });
  });

  $("#searchInput")?.addEventListener("input", applySearch);
  $$("#panel-qa input[type='checkbox']").forEach((cb, i) => { cb.dataset.qaIdx = String(i); });
  if ("IntersectionObserver" in window && unitIds.length) {
    const obs = new IntersectionObserver((es) => { if (!body.classList.contains("scope-focus")) es.forEach((en) => { if (en.isIntersecting) syncView(null, en.target.dataset.unitId, false); }); }, { rootMargin: "-14% 0px -70% 0px" });
    $$(".unit-block").forEach((u) => obs.observe(u));
  }

  const saved = load();
  setTheme(saved.theme || (root.getAttribute("data-theme") === "light" ? "light" : "dark"), false);
  syncView(saved.scopeMode || (body.classList.contains("scope-focus") ? "focus" : "all"), activeUid, false);
  Object.entries(saved.unitStates || {}).forEach(([u, st]) => setTally(u, st, false));
  Object.entries(saved.unitCopyTs || {}).forEach(([u, tm]) => { const el = $(`[data-copy-ts="${u}"]`); if (el) el.textContent = "已复制 " + tm; });
  $$(".upload-chk").forEach((c) => { if (saved.uploads?.[c.dataset.uploadKey]) c.checked = true; });
  $$("#panel-qa input[type='checkbox']").forEach((cb) => { if (saved.qa?.[cb.dataset.qaIdx]) cb.checked = true; });
  $$(".upload-manifest").forEach(updateUpload);
  updateCopySummary();
})();
```

<!-- provenance: mise-director v1.3.0 | Author: AuteurKit | License: MIT | Source: https://github.com/AuteurKit/mise-director -->
