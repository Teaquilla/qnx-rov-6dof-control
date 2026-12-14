#!/usr/bin/env python3
"""
Hallmark Midnight v2 — Motion Design Generator for the QNX 8.0 6-DoF ROV Demo.

Redesigns all 13 beats across 6 modular HyperFrames sub-compositions, burned-in
captions (captions.html), and root index.html following the Hallmark Midnight
theme specification (by request) and The Floor constraints.

Preserves 100% of v1 locked assets without overwriting them:
  - Mastered audio Preset B: assets/audio/narration_mastered_B_strong.wav
  - Exact 02:45.00 (165.000 s) timeline & 13-beat sync
  - Full-res 1080x1080 PiP clips: pip_intro_fullres.mp4, pip_closing_fullres.mp4
  - Verified telemetry: data/verified_telemetry.json (100% verbatim metrics)
  - Locked captions/SRT cues: data/captions.json (matches qnx-rov-demo-v1.srt)
"""

import html
import json
import math
import os

VIDEO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH = os.path.join(VIDEO_DIR, "data", "verified_telemetry.json")
CAPTIONS_JSON = os.path.join(VIDEO_DIR, "data", "captions.json")
COMP_DIR = os.path.join(VIDEO_DIR, "compositions")
INDEX_PATH = os.path.join(VIDEO_DIR, "index.html")


# ---------------------------------------------------------------------------
# 1. Hallmark Midnight Stamp, Tokens, and Base CSS (Zero literals past :root)
# ---------------------------------------------------------------------------
def build_stamp(comp_label: str, copy_verbatim: bool = False) -> str:
    extra = " · copy: verbatim" if copy_verbatim else ""
    return (
        f"/* Hallmark · shape: Narrative Workflow · genre: atmospheric · theme: Midnight (by request) · "
        f"job: try · draw: fixed-video-13beat{extra}\n"
        f" * hero: Settled · nav: folio · footer: disclosure · imagery: telemetry charts and PiP · "
        f"signature: monumental tabular QNX proof figures on midnight ground\n"
        f" * axes: dark/grotesk-sans/cool · posture: committed · contrast: pass · fold: pass · "
        f"scene: {comp_label} · v2.0.0 */\n"
        f"/* Hallmark · pre-emit critique: P5 H5 E5 S5 R5 V4 · weakest: V, 1920x1080 video scenes share a folio rail; "
        f"varied each beat between monumental figures, hairline registers, small multiples, and stepped-lightness wells */\n"
    )


MIDNIGHT_TOKENS_AND_BASE = """
  @font-face {
    font-family: "Mona Sans";
    src: url("assets/fonts/MonaSans-Variable.woff2") format("woff2");
    font-weight: 200 900;
    font-stretch: 75% 125%;
    font-style: normal;
    font-display: swap;
  }

  :root {
    color-scheme: dark;
    /* Hallmark shared spacing scale */
    --space-3xs: 2px;
    --space-2xs: 4px;
    --space-xs: 8px;
    --space-sm: 12px;
    --space-md: 16px;
    --space-lg: 24px;
    --space-xl: 40px;
    --space-2xl: 64px;
    --space-3xl: 96px;
    --space-4xl: 144px;

    /* Broadcast 1920x1080 safe-zone & video layout tokens */
    --safe-x: 96px;
    --safe-top: 54px;
    --safe-bottom: 54px;
    --safe-cap-reserve: 184px;
    --pip-clear-w: 1320px;
    --folio-h: 40px;
    --meter-h: 2px;
    --container: 1728px;

    /* Exact Hallmark Midnight colour tokens (OKLCH, zero warm hues) */
    --color-paper: oklch(14% 0.048 264);
    --color-paper-2: oklch(18.5% 0.052 264);
    --color-paper-3: oklch(23% 0.055 264);
    --color-ink: oklch(95% 0.016 250);
    --color-ink-2: oklch(88% 0.05 245);
    --color-muted: oklch(73% 0.04 256);
    --color-rule: oklch(29% 0.058 264);
    --color-rule-2: oklch(40% 0.06 262);
    --color-accent: oklch(80% 0.11 230);
    --color-accent-2: oklch(58% 0.1 236);
    --color-accent-ink: oklch(16% 0.05 264);
    --color-focus: oklch(84% 0.12 228);

    /* Midnight derived overlays (tokenized, alpha overlays only) */
    --color-transparent: transparent;
    --color-scrim: oklch(14% 0.048 264 / 0.92);
    --color-inset: oklch(95% 0.016 250 / 0.12);
    --color-bar-ref: oklch(58% 0.1 236 / 0.36);
    --color-band-pulse: oklch(23% 0.055 264 / 0.78);
    --color-trace-top: oklch(80% 0.11 230 / 0.24);
    --color-trace-bot: oklch(80% 0.11 230 / 0.01);

    /* Single font family: Mona Sans variable (300/125% display, 400/500 normal width) */
    --font-display: "Mona Sans", ui-sans-serif, system-ui, sans-serif;
    --font-body: var(--font-display);
    --font-outlier: var(--font-display);

    /* Square geometry, hairline rules, stepped lightness */
    --radius-card: 0;
    --radius-pill: 0;
    --rule-hair: 1px;
    --shadow-card: 0 24px 48px -24px oklch(6% 0.04 264 / 0.7);
    --tracking-display: -0.015em;
    --tracking-fig: -0.03em;
    --display-weight: 300;
    --display-stretch: 125%;

    /* Video-calibrated 1080p typography tokens (100% Mona Sans, 3 weights: 300/400/500) */
    --type-meta: 19px;
    --type-body: 22px;
    --type-code: 23px;
    --type-lead: 25px;
    --type-title: 28px;
    --type-caption: 35px;
    --type-stat: 42px;
    --type-h2: 50px;
    --type-h1: 62px;
    --type-end-h1: 80px;
    --type-fig-md: 92px;
    --type-fig-xl: 142px;

    /* Motion tokens */
    --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
    --dur-short: 220ms;
    --dur-long: 420ms;
  }

  *, *::before, *::after {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
  }

  html {
    scrollbar-color: var(--color-muted) var(--color-paper);
  }

  html, body {
    overflow-x: clip;
    background: var(--color-paper);
    color: var(--color-ink);
    font-family: var(--font-body);
    -webkit-font-smoothing: antialiased;
    caret-color: var(--color-accent);
  }

  ::selection {
    background: var(--color-accent-2);
    color: var(--color-ink);
  }

  :focus-visible {
    outline: var(--space-3xs) solid var(--color-focus);
    outline-offset: var(--space-3xs);
  }

  #root {
    position: absolute;
    inset: 0;
    overflow: hidden;
    background: var(--color-paper);
    color: var(--color-ink);
    font-family: var(--font-body);
  }

  /* Continuous flat Midnight ground: zero gradients, zero grid, zero glow */
  .scene-surface {
    position: absolute;
    inset: 0;
    background: var(--color-paper);
  }

  /* Beat container strictly inside 5% broadcast safe zone */
  .beat-layer {
    position: absolute;
    inset: 0;
    padding: var(--safe-top) var(--safe-x) var(--safe-cap-reserve) var(--safe-x);
    display: flex;
    flex-direction: column;
  }

  /* Scoped under .js so markup remains visible without scripting (Floor Gate 62) */
  .js .beat-hidden {
    opacity: 0;
  }

  /* Quiet running folio + integrated 2px azure progress meter */
  .folio {
    position: relative;
    display: flex;
    justify-content: space-between;
    align-items: center;
    height: var(--folio-h);
    padding-bottom: var(--space-sm);
    margin-bottom: var(--space-lg);
    border-bottom: var(--rule-hair) solid var(--color-rule);
    font-size: var(--type-meta);
    line-height: 1.2;
  }

  .folio-brand {
    font-weight: 500;
    color: var(--color-ink-2);
  }

  .folio-context {
    font-weight: 400;
    color: var(--color-muted);
    font-variant-numeric: tabular-nums;
  }

  .progress-rail {
    position: absolute;
    top: calc(var(--safe-top) + var(--folio-h) - var(--meter-h));
    left: var(--safe-x);
    width: var(--container);
    height: var(--meter-h);
    background: var(--color-rule);
    z-index: 30;
    pointer-events: none;
  }

  .progress-fill {
    height: 100%;
    width: 100%;
    background: var(--color-accent);
    transform-origin: left center;
  }

  /* Display headlines: Mona Sans 300 expanded 125%, unified single color */
  h1, h2 {
    margin: 0 0 var(--space-lg) 0;
    font-family: var(--font-display);
    font-weight: var(--display-weight);
    font-stretch: var(--display-stretch);
    font-synthesis: none;
    letter-spacing: var(--tracking-display);
    line-height: 1.04;
    color: var(--color-ink);
    overflow-wrap: break-word;
    min-width: 0;
    text-wrap: balance;
  }

  h1 { font-size: var(--type-h1); }
  h2 { font-size: var(--type-h2); }

  h3 {
    margin: 0;
    font-family: var(--font-body);
    font-weight: 500;
    font-stretch: 100%;
    line-height: 1.2;
    color: var(--color-ink);
    overflow-wrap: break-word;
    min-width: 0;
  }

  .fig {
    font-family: var(--font-display);
    font-weight: var(--display-weight);
    font-stretch: var(--display-stretch);
    font-synthesis: none;
    letter-spacing: var(--tracking-fig);
    line-height: 0.92;
    font-variant-numeric: tabular-nums;
    color: var(--color-ink);
    white-space: nowrap;
  }

  .tnum { font-variant-numeric: tabular-nums; }

  .body {
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: var(--space-lg);
    min-height: 0;
  }

  .pip-clear {
    width: var(--pip-clear-w);
  }

  /* Midnight stepped-lightness well: square 0px, NO border outline */
  .well {
    background: var(--color-paper-2);
    border-radius: var(--radius-card);
  }

  .well-raised {
    background: var(--color-paper-3);
    border-radius: var(--radius-card);
  }

  /* Clean unchromed log / code well (zero macOS traffic lights, zero borders) */
  .log-well {
    background: var(--color-paper-2);
    border-radius: var(--radius-card);
    padding: var(--space-lg) var(--space-xl);
    display: flex;
    flex-direction: column;
    gap: var(--space-md);
    height: auto;
  }

  .log-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    padding-bottom: var(--space-sm);
    border-bottom: var(--rule-hair) solid var(--color-rule);
    font-size: var(--type-meta);
    font-weight: 500;
    color: var(--color-muted);
  }

  .log-body {
    display: flex;
    flex-direction: column;
    gap: var(--space-xs);
    font-size: var(--type-code);
    font-weight: 400;
    line-height: 1.5;
    color: var(--color-ink-2);
    font-variant-numeric: tabular-nums;
  }

  .log-line { white-space: pre; }
  .log-dim { color: var(--color-muted); }
  .log-strong { color: var(--color-ink); font-weight: 500; }
  .log-accent { color: var(--color-accent); font-weight: 500; }

  /* Subtle 2px azure accent rule (Midnight signature meter) */
  .meter-bar {
    height: var(--meter-h);
    background: var(--color-rule-2);
    width: 100%;
  }

  .meter-bar-fill {
    height: 100%;
    background: var(--color-accent);
  }

  /* Quiet bottom disclosure line (never a loud pill or warm banner) */
  .disclosure {
    padding-top: var(--space-sm);
    border-top: var(--rule-hair) solid var(--color-rule);
    font-size: var(--type-meta);
    font-weight: 400;
    line-height: 1.4;
    color: var(--color-muted);
    font-variant-numeric: tabular-nums;
  }

  /* Shared SVG typography & stroke tokens (zero literal colours or fonts) */
  svg { display: block; }
  .svg-axis { font-family: var(--font-body); font-size: 19px; font-weight: 400; fill: var(--color-muted); font-variant-numeric: tabular-nums; }
  .svg-label { font-family: var(--font-body); font-size: 20px; font-weight: 500; fill: var(--color-ink); font-variant-numeric: tabular-nums; }
  .svg-label-muted { font-family: var(--font-body); font-size: 20px; font-weight: 400; fill: var(--color-muted); font-variant-numeric: tabular-nums; }
  .svg-label-accent { font-family: var(--font-body); font-size: 20px; font-weight: 500; fill: var(--color-accent); font-variant-numeric: tabular-nums; }
  .svg-node-title { font-family: var(--font-body); font-size: 26px; font-weight: 500; fill: var(--color-ink); }
  .svg-node-sub { font-family: var(--font-body); font-size: 20px; font-weight: 400; fill: var(--color-ink-2); }
  .svg-node-meta { font-family: var(--font-body); font-size: 18px; font-weight: 400; fill: var(--color-muted); font-variant-numeric: tabular-nums; }
  .svg-grid { stroke: var(--color-rule); stroke-width: 1; }
  .svg-pin { stroke: var(--color-rule-2); stroke-width: 1.5; }
  .svg-ref-line { fill: none; stroke: var(--color-muted); stroke-width: 2.5; stroke-dasharray: 8 6; }
  .svg-main-line { fill: none; stroke: var(--color-accent); stroke-width: 3; }
  .svg-bar-ref { fill: var(--color-bar-ref); }
  .svg-bar-main { fill: var(--color-accent); }
  .svg-pulse-band { fill: var(--color-band-pulse); }
  .svg-node-box { fill: var(--color-paper-2); }
  .svg-node-lead { fill: var(--color-paper-3); }
  .svg-accent-strip { fill: var(--color-accent); }
  .svg-rule-strip { fill: var(--color-rule-2); }
  .svg-ipc-main { fill: none; stroke: var(--color-accent); stroke-width: 2.5; }
  .svg-ipc-ret { fill: none; stroke: var(--color-ink-2); stroke-width: 2.5; }
  .svg-ipc-sup { fill: none; stroke: var(--color-muted); stroke-width: 2; stroke-dasharray: 6 6; }
  .svg-marker-accent { fill: var(--color-accent); }
  .svg-marker-ink { fill: var(--color-ink-2); }
  .svg-marker-muted { fill: var(--color-muted); }
  .svg-stop-top { stop-color: var(--color-accent); stop-opacity: 0.24; }
  .svg-stop-bot { stop-color: var(--color-accent); stop-opacity: 0.01; }
  code { font-family: inherit; }
"""


def svg_polyline_and_len(pts, x_min, x_max, y_min, y_max, px0, py0, pw, ph):
    coords = []
    for x, y in pts:
        nx = px0 + ((x - x_min) / (x_max - x_min)) * pw
        ny = py0 + ph - ((y - y_min) / (y_max - y_min)) * ph
        coords.append((nx, ny))
    length = 0.0
    for (x0, y0), (x1, y1) in zip(coords, coords[1:]):
        length += math.hypot(x1 - x0, y1 - y0)
    pt_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
    return pt_str, int(math.ceil(length)) + 24


# ---------------------------------------------------------------------------
# 2. Scene 1 (0.00 -> 22.86 s): Beat 01 Hook + Beat 02 5-Process Architecture
# ---------------------------------------------------------------------------
def build_s1_intro() -> str:
    return f"""<template>
  <style>
    {build_stamp("s1_intro")}
    {MIDNIGHT_TOKENS_AND_BASE}

    .s1-b1-wrap {{
      width: 1120px;
      display: flex;
      flex-direction: column;
      gap: var(--space-xl);
    }}
    .s1-register {{
      display: flex;
      flex-direction: column;
      border-top: var(--rule-hair) solid var(--color-rule);
    }}
    .s1-row {{
      display: grid;
      grid-template-columns: 56px 340px minmax(0, 1fr);
      align-items: baseline;
      gap: var(--space-lg);
      padding: var(--space-lg) 0;
      border-bottom: var(--rule-hair) solid var(--color-rule);
    }}
    .s1-idx {{
      font-size: var(--type-meta);
      font-weight: 500;
      color: var(--color-muted);
      font-variant-numeric: tabular-nums;
    }}
    .s1-name {{
      font-size: var(--type-title);
      font-weight: 500;
      color: var(--color-ink);
    }}
    .s1-desc {{
      font-size: var(--type-body);
      font-weight: 400;
      line-height: 1.45;
      color: var(--color-muted);
    }}
    .s1-note {{
      background: var(--color-paper-2);
      padding: var(--space-lg) var(--space-xl);
      display: grid;
      grid-template-columns: 280px minmax(0, 1fr);
      align-items: baseline;
      gap: var(--space-lg);
    }}
    .s1-note-k {{
      font-size: var(--type-body);
      font-weight: 500;
      color: var(--color-ink);
    }}
    .s1-note-v {{
      font-size: var(--type-body);
      font-weight: 400;
      line-height: 1.45;
      color: var(--color-ink-2);
    }}
    .s1-b2-sub {{
      font-size: var(--type-body);
      font-weight: 400;
      color: var(--color-muted);
      margin-top: calc(-1 * var(--space-md));
      margin-bottom: var(--space-md);
    }}
    .s1-arch-wrap {{
      width: 100%;
    }}
  </style>

  <div id="root" data-composition-id="s1_intro" data-width="1920" data-height="1080">
    <div class="scene-surface" data-layout-ignore></div>
    <div class="progress-rail" data-layout-ignore><div id="s1-prog" class="progress-fill"></div></div>

    <!-- BEAT 01: 0.00 -> 9.77 (PiP ON) -->
    <div id="s1-beat01" class="beat-layer">
      <div class="folio">
        <span class="folio-brand">QNX 8.0</span>
        <span class="folio-context">6-DoF ROV flight control</span>
      </div>
      <h1 id="s1-b1-h1">One crashed estimator<br/>sinks a monolithic ROV.</h1>
      <div class="body pip-clear">
        <div class="s1-b1-wrap">
          <div class="s1-register">
            <div id="s1-h1" class="s1-row">
              <span class="s1-idx">01</span>
              <span class="s1-name">Ocean current pulses</span>
              <span class="s1-desc">Nonlinear 3D surges across six degrees of freedom</span>
            </div>
            <div id="s1-h2" class="s1-row">
              <span class="s1-idx">02</span>
              <span class="s1-name">Thruster failure</span>
              <span class="s1-desc">Dead actuator mid-dive requiring instant reallocation</span>
            </div>
            <div id="s1-h3" class="s1-row">
              <span class="s1-idx">03</span>
              <span class="s1-name">Software fault</span>
              <span class="s1-desc">Crashed estimator inside a shared process space</span>
            </div>
          </div>
          <div id="s1-crash" class="s1-note" data-hold>
            <span class="s1-note-k">Monolithic failure mode</span>
            <span class="s1-note-v">One process fault halts the control loop for the whole vehicle.</span>
          </div>
        </div>
      </div>
    </div>

    <!-- BEAT 02: 9.77 -> 22.86 (PiP ON) -->
    <div id="s1-beat02" class="beat-layer beat-hidden">
      <div class="folio">
        <span class="folio-brand">QNX 8.0</span>
        <span class="folio-context">Zero-heap C11, five isolated processes</span>
      </div>
      <h2 id="s1-b2-h1" data-hold>Five isolated QNX 8.0 microkernel processes.</h2>
      <div id="s1-b2-sub" class="s1-b2-sub">Separate address spaces communicating over synchronous MsgSend and MsgReply IPC.</div>
      <div class="body pip-clear">
        <div class="s1-arch-wrap" data-layout-ignore>
          <svg viewBox="0 0 1300 544" width="1300" height="544" style="width:100%;height:auto;" role="img" aria-label="Five-process QNX 8.0 microkernel IPC architecture">
            <defs>
              <marker id="mAcc" markerWidth="9" markerHeight="9" refX="8" refY="3.5" orient="auto">
                <path d="M0,0 L8.5,3.5 L0,7 Z" class="svg-marker-accent"/>
              </marker>
              <marker id="mInk" markerWidth="9" markerHeight="9" refX="8" refY="3.5" orient="auto">
                <path d="M0,0 L8.5,3.5 L0,7 Z" class="svg-marker-ink"/>
              </marker>
              <marker id="mMut" markerWidth="9" markerHeight="9" refX="8" refY="3.5" orient="auto">
                <path d="M0,0 L8.5,3.5 L0,7 Z" class="svg-marker-muted"/>
              </marker>
            </defs>

            <!-- Node 1: plant_sim (lead surface paper-3 + 2px azure top rule) -->
            <g id="s1-n-plant">
              <rect x="0" y="12" width="388" height="164" class="svg-node-lead"/>
              <rect x="0" y="12" width="388" height="2" class="svg-accent-strip"/>
              <text x="28" y="60" class="svg-node-title">plant_sim</text>
              <text x="28" y="102" class="svg-node-sub">6-DoF RK4, 8 thrusters</text>
              <text x="28" y="140" class="svg-node-meta">200 Hz timer pulse</text>
            </g>

            <!-- Node 2: dob_node -->
            <g id="s1-n-dob">
              <rect x="524" y="12" width="368" height="164" class="svg-node-box"/>
              <rect x="524" y="12" width="368" height="1" class="svg-rule-strip"/>
              <text x="552" y="60" class="svg-node-title">dob_node</text>
              <text x="552" y="102" class="svg-node-sub">3D Disturbance Observer</text>
              <text x="552" y="140" class="svg-node-meta">channel rov_dob</text>
            </g>

            <!-- Node 3: ctrl_node -->
            <g id="s1-n-ctrl">
              <rect x="0" y="366" width="388" height="164" class="svg-node-box"/>
              <rect x="0" y="366" width="388" height="1" class="svg-rule-strip"/>
              <text x="28" y="414" class="svg-node-title">ctrl_node</text>
              <text x="28" y="456" class="svg-node-sub">Quaternion 6-DoF PD+FF</text>
              <text x="28" y="494" class="svg-node-meta">channel rov_ctrl</text>
            </g>

            <!-- Node 4: alloc_node -->
            <g id="s1-n-alloc">
              <rect x="524" y="366" width="368" height="164" class="svg-node-box"/>
              <rect x="524" y="366" width="368" height="1" class="svg-rule-strip"/>
              <text x="552" y="414" class="svg-node-title">alloc_node</text>
              <text x="552" y="456" class="svg-node-sub">Active-set QP (6×8 B)</text>
              <text x="552" y="494" class="svg-node-meta">channel rov_alloc</text>
            </g>

            <!-- Node 5: supervisor -->
            <g id="s1-n-sup">
              <rect x="964" y="12" width="336" height="222" class="svg-node-box"/>
              <rect x="964" y="12" width="336" height="1" class="svg-rule-strip"/>
              <text x="992" y="60" class="svg-node-title">supervisor</text>
              <text x="992" y="104" class="svg-node-sub">posix_spawn launcher</text>
              <text x="992" y="146" class="svg-node-meta">waitpid() watchdog</text>
              <text x="992" y="188" class="svg-node-meta">R4 stress and R5 SIGKILL</text>
            </g>

            <!-- IPC paths -->
            <g id="s1-ipc-1">
              <line x1="388" y1="74" x2="514" y2="74" class="svg-ipc-main" marker-end="url(#mAcc)"/>
              <line x1="524" y1="126" x2="398" y2="126" class="svg-ipc-ret" marker-end="url(#mInk)"/>
              <text x="456" y="58" class="svg-label-accent" text-anchor="middle">MsgSend</text>
              <text x="456" y="158" class="svg-label-muted" text-anchor="middle">f_ext</text>
            </g>
            <g id="s1-ipc-2">
              <line x1="164" y1="176" x2="164" y2="356" class="svg-ipc-main" marker-end="url(#mAcc)"/>
              <text x="148" y="274" class="svg-label-accent" text-anchor="end">state</text>
              <line x1="388" y1="448" x2="514" y2="448" class="svg-ipc-main" marker-end="url(#mAcc)"/>
              <text x="456" y="432" class="svg-label-accent" text-anchor="middle">w_des</text>
            </g>
            <g id="s1-ipc-3">
              <path d="M 708 366 L 708 282 L 296 282 L 296 186" class="svg-ipc-ret" marker-end="url(#mInk)"/>
              <text x="502" y="266" class="svg-label" text-anchor="middle">MsgReply u_cmd[8]</text>
              <line x1="964" y1="98" x2="902" y2="98" class="svg-ipc-sup" marker-end="url(#mMut)"/>
            </g>
          </svg>
        </div>
      </div>
    </div>
  </div>

  <script>
    document.documentElement.classList.add("js");
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#s1-prog", {{ scaleX: 0 }}, {{ scaleX: 22.86 / 165, duration: 22.86, ease: "none" }}, 0);

    // Beat 01: calm Midnight settle (Frame 0 shows headline + folio + PiP immediately)
    tl.fromTo("#s1-h1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 0.70);
    tl.fromTo("#s1-h2", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 2.40);
    tl.fromTo("#s1-h3", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 3.55);
    tl.fromTo("#s1-crash", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 4.75);

    // Cross-dissolve Beat 01 -> Beat 02
    tl.fromTo("#s1-beat01", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 9.55);
    tl.fromTo("#s1-beat02", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 9.70);

    // Beat 02: paced 5-process reveal + IPC links
    tl.fromTo(["#s1-b2-h1", "#s1-b2-sub"], {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, stagger: 0.08, ease: "power3.out" }}, 9.85);
    tl.fromTo("#s1-n-plant", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 10.60);
    tl.fromTo("#s1-n-dob",   {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 12.10);
    tl.fromTo("#s1-n-ctrl",  {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 13.60);
    tl.fromTo("#s1-n-alloc", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 15.10);
    tl.fromTo("#s1-n-sup",   {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 16.60);
    tl.fromTo("#s1-ipc-1",   {{ opacity: 0 }}, {{ opacity: 1, duration: 0.45, ease: "power3.out" }}, 18.20);
    tl.fromTo("#s1-ipc-2",   {{ opacity: 0 }}, {{ opacity: 1, duration: 0.45, ease: "power3.out" }}, 19.60);
    tl.fromTo("#s1-ipc-3",   {{ opacity: 0 }}, {{ opacity: 1, duration: 0.50, ease: "power3.out" }}, 20.90);

    tl.fromTo("#s1-beat02", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 22.56);
    window.__timelines["s1_intro"] = tl;
  </script>
</template>
"""


# ---------------------------------------------------------------------------
# 3. Scene 2 (22.86 -> 50.16, dur 27.30 s): Beat 03 Zero-Heap C11 + Beat 04 IPC
# ---------------------------------------------------------------------------
def build_s2_core_ipc() -> str:
    return f"""<template>
  <style>
    {build_stamp("s2_core_ipc")}
    {MIDNIGHT_TOKENS_AND_BASE}

    .s2-split-b3 {{
      display: grid;
      grid-template-columns: minmax(0, 620px) minmax(0, 1fr);
      gap: var(--space-2xl);
      align-items: center;
    }}
    .s2-split-b4 {{
      display: grid;
      grid-template-columns: minmax(0, 1020px) minmax(0, 1fr);
      gap: var(--space-2xl);
      align-items: center;
    }}
    .s2-list {{
      display: flex;
      flex-direction: column;
      border-top: var(--rule-hair) solid var(--color-rule);
    }}
    .s2-item {{
      padding: var(--space-lg) 0;
      border-bottom: var(--rule-hair) solid var(--color-rule);
      display: flex;
      flex-direction: column;
      gap: var(--space-2xs);
    }}
    .s2-file {{
      font-size: var(--type-meta);
      font-weight: 500;
      color: var(--color-accent);
    }}
    .s2-name {{
      font-size: var(--type-title);
      font-weight: 500;
      color: var(--color-ink);
      line-height: 1.2;
    }}
    .s2-desc {{
      font-size: var(--type-body);
      font-weight: 400;
      color: var(--color-muted);
      line-height: 1.45;
    }}
    .s2-verified {{
      margin-top: var(--space-sm);
      padding-top: var(--space-sm);
      border-top: var(--meter-h) solid var(--color-accent);
      color: var(--color-ink);
      font-weight: 500;
    }}
    .s2-hl {{
      background: var(--color-paper-3);
      border-left: var(--space-3xs) solid var(--color-accent);
      padding: var(--space-sm) var(--space-lg);
      margin: var(--space-xs) calc(-1 * var(--space-md));
      display: flex;
      flex-direction: column;
      gap: var(--space-2xs);
    }}
    .s2-step {{
      display: grid;
      grid-template-columns: 44px minmax(0, 1fr);
      gap: var(--space-md);
      align-items: baseline;
      padding: var(--space-md) 0;
      border-bottom: var(--rule-hair) solid var(--color-rule);
    }}
    .s2-num {{
      font-size: var(--type-meta);
      font-weight: 500;
      color: var(--color-muted);
      font-variant-numeric: tabular-nums;
    }}
    .s2-step-k {{
      font-size: var(--type-title);
      font-weight: 500;
      color: var(--color-ink);
      line-height: 1.2;
    }}
    .s2-step-v {{
      font-size: var(--type-body);
      font-weight: 400;
      color: var(--color-muted);
      margin-top: var(--space-3xs);
    }}
  </style>

  <div id="root" data-composition-id="s2_core_ipc" data-width="1920" data-height="1080">
    <div class="scene-surface" data-layout-ignore></div>
    <div class="progress-rail" data-layout-ignore><div id="s2-prog" class="progress-fill"></div></div>

    <!-- BEAT 03: local 0.00 -> 13.04 -->
    <div id="s2-beat03" class="beat-layer">
      <div class="folio">
        <span class="folio-brand">QNX 8.0</span>
        <span class="folio-context">QNX SDP 8.0, 0 compiler warnings</span>
      </div>
      <h2 id="s2-b3-h1">Zero-heap C11 compiled with QNX qcc.</h2>
      <div class="body">
        <div class="s2-split-b3">
          <div class="s2-list">
            <div id="s2-m1" class="s2-item">
              <div class="s2-file">controller_6dof.c</div>
              <div class="s2-name">Quaternion 6-DoF PD+FF</div>
              <div class="s2-desc">Attitude and 3D position wrench law</div>
            </div>
            <div id="s2-m2" class="s2-item">
              <div class="s2-file">allocator_qp.c</div>
              <div class="s2-name">Active-set QP (6×8 B)</div>
              <div class="s2-desc">Bounded thruster box constraints</div>
            </div>
            <div id="s2-m3" class="s2-item">
              <div class="s2-file">dob.c</div>
              <div class="s2-name">3D Disturbance Observer</div>
              <div class="s2-desc">Static stack state, zero malloc()</div>
            </div>
          </div>
          <div id="s2-term3" class="log-well">
            <div class="log-head">
              <span>QNX SDP 8.0 x86_64</span>
              <span>Makefile.qnx</span>
            </div>
            <div class="log-body">
              <div id="s2-t3-1" class="log-line"><code><span class="log-accent">$</span> make -f Makefile.qnx all</code></div>
              <div id="s2-t3-2" class="log-line log-dim"><code>qcc -Vgcc_ntox86_64 -std=c11 -O2 \\</code></div>
              <div id="s2-t3-3" class="log-line log-dim"><code>  -Wall -Wextra -Werror -pedantic</code></div>
              <div id="s2-t3-4" class="log-line"><span class="log-accent">Built</span>  dob_node, ctrl_node</div>
              <div id="s2-t3-5" class="log-line"><span class="log-accent">Built</span>  alloc_node, plant_sim</div>
              <div id="s2-t3-6" class="log-line"><span class="log-accent">Built</span>  supervisor (5 ELF binaries)</div>
              <div id="s2-t3-7" class="log-line s2-verified">Complete: 0 warnings, 0 malloc() calls</div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- BEAT 04: local 13.04 -> 27.30 -->
    <div id="s2-beat04" class="beat-layer beat-hidden">
      <div class="folio">
        <span class="folio-brand">QNX 8.0</span>
        <span class="folio-context">Fixed-size IPC above _IO_MAX, 200 Hz</span>
      </div>
      <h2 id="s2-b4-h1">QNX IPC above _IO_MAX and 200 Hz pulse loop.</h2>
      <div class="body">
        <div class="s2-split-b4">
          <div id="s2-term4" class="log-well">
            <div class="log-head">
              <span>include/ipc_protocol.h</span>
              <span>Fixed C11 structs</span>
            </div>
            <div class="log-body">
              <div id="s2-c1" class="log-line"><code><span class="log-dim">#define</span> <span class="log-strong">ROV_SVC_DOB</span>    "rov_dob"</code></div>
              <div id="s2-c2" class="log-line"><code><span class="log-dim">#define</span> <span class="log-strong">ROV_SVC_CTRL</span>   "rov_ctrl"</code></div>
              <div id="s2-c3" class="log-line"><code><span class="log-dim">#define</span> <span class="log-strong">ROV_SVC_ALLOC</span>  "rov_alloc"</code></div>
              <div id="s2-c4" class="s2-hl">
                <div class="log-line log-dim"><code>// Strictly above _IO_MAX (0x1FF)</code></div>
                <div class="log-line"><code><span class="log-dim">#define</span> <span class="log-strong">ROV_MSG_DOB_STEP</span>   <span class="log-accent">0x1001U</span></code></div>
                <div class="log-line"><code><span class="log-dim">#define</span> <span class="log-strong">ROV_MSG_CTRL_STEP</span>  <span class="log-accent">0x1003U</span></code></div>
                <div class="log-line"><code><span class="log-dim">#define</span> <span class="log-strong">ROV_MSG_ALLOC_STEP</span> <span class="log-accent">0x1004U</span></code></div>
              </div>
              <div id="s2-c5" class="log-line"><code><span class="log-dim">typedef struct</span> &#123; ... &#125; <span class="log-strong">rov_ipc_dob_req_t</span>;</code></div>
            </div>
          </div>
          <div class="s2-list">
            <div id="s2-p1" class="s2-step">
              <span class="s2-num">01</span>
              <div>
                <div class="s2-step-k">name_attach()</div>
                <div class="s2-step-v">Global QNX channels</div>
              </div>
            </div>
            <div id="s2-p2" class="s2-step">
              <span class="s2-num">02</span>
              <div>
                <div class="s2-step-k">timer_create()</div>
                <div class="s2-step-v">200 Hz (5,000 μs) pulse</div>
              </div>
            </div>
            <div id="s2-p3" class="s2-step">
              <span class="s2-num">03</span>
              <div>
                <div class="s2-step-k">MsgSend and MsgReply</div>
                <div class="s2-step-v">3-hop synchronous IPC</div>
              </div>
            </div>
            <div id="s2-p4" class="s2-step">
              <span class="s2-num">04</span>
              <div>
                <div class="s2-step-k">ClockCycles()</div>
                <div class="s2-step-v">Cycle-exact timing</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>

  <script>
    document.documentElement.classList.add("js");
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#s2-prog", {{ scaleX: 22.86 / 165 }}, {{ scaleX: 50.16 / 165, duration: 27.30, ease: "none" }}, 0);

    // Beat 03 (0.00 -> 13.04)
    tl.fromTo("#s2-beat03", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.30, ease: "power2.inOut" }}, 0);
    tl.fromTo("#s2-b3-h1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 0.10);
    tl.fromTo("#s2-m1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 0.55);
    tl.fromTo("#s2-m2", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 2.40);
    tl.fromTo("#s2-m3", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 4.80);
    tl.fromTo("#s2-term3", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 6.60);
    ["#s2-t3-1","#s2-t3-2","#s2-t3-3","#s2-t3-4","#s2-t3-5","#s2-t3-6","#s2-t3-7"].forEach((sel, idx) => {{
      tl.fromTo(sel, {{ opacity: 0 }}, {{ opacity: 1, duration: 0.32, ease: "power3.out" }}, 7.10 + idx * 0.52);
    }});

    // Cross-dissolve Beat 03 -> Beat 04
    tl.fromTo("#s2-beat03", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 12.75);
    tl.fromTo("#s2-beat04", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 12.90);

    // Beat 04 (13.04 -> 27.30)
    tl.fromTo("#s2-b4-h1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 13.00);
    tl.fromTo("#s2-term4", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 13.20);
    tl.fromTo("#s2-p1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 13.80);
    tl.fromTo("#s2-c4", {{ opacity: 0.65 }}, {{ opacity: 1, duration: 0.50, ease: "power2.out" }}, 16.50);
    tl.fromTo("#s2-c5", {{ opacity: 0.65 }}, {{ opacity: 1, duration: 0.45, ease: "power2.out" }}, 18.60);
    tl.fromTo("#s2-p2", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 20.10);
    tl.fromTo("#s2-p3", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 22.20);
    tl.fromTo("#s2-p4", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 24.40);

    tl.fromTo("#s2-beat04", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 27.00);
    window.__timelines["s2_core_ipc"] = tl;
  </script>
</template>
"""


# ---------------------------------------------------------------------------
# 4. Scene 3 (50.16 -> 82.47, dur 32.31 s): Beat 05 Default Prio + Beat 06 FIFO
# ---------------------------------------------------------------------------
def build_s3_r4_stress(r4: dict) -> str:
    # Real R4 SVG histogram (square rx=0 bars, single accent + neutral reference, 1px solid gridlines)
    w, h = 1664, 386
    px0, py0, pw, ph = 84, 24, 1548, 300
    h_stress = r4["hist_fifo_stress_0_200us"]
    h_noload = r4["hist_fifo_noload_0_200us"]
    max_c = 1250.0
    n_bins = len(h_stress)
    bw = pw / n_bins

    grid = []
    for v in [0, 400, 800, 1200]:
        y = py0 + ph - (v / max_c) * ph
        grid.append(f'<line x1="{px0}" y1="{y:.1f}" x2="{px0+pw}" y2="{y:.1f}" class="svg-grid"/>')
        grid.append(f'<text x="{px0-14}" y="{y+6:.1f}" class="svg-axis" text-anchor="end">{v}</text>')
    for tick in [0, 50, 100, 150, 200]:
        x = px0 + (tick / 200.0) * pw
        grid.append(f'<text x="{x:.1f}" y="{py0+ph+34}" class="svg-axis" text-anchor="middle">{tick} μs</text>')

    bars_nl = []
    bars_st = []
    for i, b in enumerate(h_noload):
        bh = (b["count"] / max_c) * ph
        if bh < 1.0:
            continue
        x = px0 + i * bw + 2
        y = py0 + ph - bh
        bars_nl.append(
            f'<rect class="s3-bar-nl svg-bar-ref" x="{x:.1f}" y="{y:.1f}" '
            f'width="{max(3.0, bw-4):.1f}" height="{bh:.1f}"/>'
        )
    for i, b in enumerate(h_stress):
        bh = (b["count"] / max_c) * ph
        if bh < 1.0:
            continue
        x = px0 + i * bw + 7
        y = py0 + ph - bh
        bars_st.append(
            f'<rect class="s3-bar-st svg-bar-main" x="{x:.1f}" y="{y:.1f}" '
            f'width="{max(3.0, bw-14):.1f}" height="{bh:.1f}"/>'
        )

    p50_x = px0 + (16.01 / 200.0) * pw
    p99_x = px0 + (53.64 / 200.0) * pw

    hist_svg = f"""
    <svg viewBox="0 0 {w} {h}" width="100%" height="100%" role="img" aria-label="R4 3-hop IPC round-trip latency histogram under 20 CPU stressors">
      {''.join(grid)}
      <g id="s3-bars-nl">{''.join(bars_nl)}</g>
      <g id="s3-bars-st">{''.join(bars_st)}</g>
      <g id="s3-hist-ann">
        <line x1="{p50_x:.1f}" y1="{py0}" x2="{p50_x:.1f}" y2="{py0+ph}" class="svg-pin"/>
        <line x1="{p50_x:.1f}" y1="{py0+20}" x2="{p50_x+70:.1f}" y2="{py0+20}" class="svg-pin"/>
        <text x="{p50_x+80:.1f}" y="{py0+27}" class="svg-label">p50 = 16.01 μs (20-CPU stress FIFO)</text>
        <line x1="{p99_x:.1f}" y1="{py0+56}" x2="{p99_x:.1f}" y2="{py0+ph}" class="svg-pin"/>
        <text x="{p99_x+16:.1f}" y="{py0+78}" class="svg-label-muted">p99 = 53.64 μs</text>
      </g>
      <g transform="translate({px0+pw-470},{py0+8})">
        <rect x="0" y="4" width="16" height="16" class="svg-bar-main"/>
        <text x="26" y="19" class="svg-label">20-CPU stress FIFO</text>
        <rect x="248" y="4" width="16" height="16" class="svg-bar-ref"/>
        <text x="274" y="19" class="svg-label-muted">No-load FIFO</text>
      </g>
    </svg>"""

    return f"""<template>
  <style>
    {build_stamp("s3_r4_stress")}
    {MIDNIGHT_TOKENS_AND_BASE}

    .s3-statement {{
      display: grid;
      grid-template-columns: minmax(0, 740px) minmax(0, 1fr);
      gap: var(--space-2xl);
      align-items: end;
      padding-bottom: var(--space-xl);
      border-bottom: var(--rule-hair) solid var(--color-rule);
    }}
    .s3-fig-pair {{
      display: flex;
      align-items: baseline;
      gap: var(--space-md);
    }}
    .s3-fig-main {{
      font-size: var(--type-fig-xl);
    }}
    .s3-fig-unit {{
      font-size: var(--type-stat);
      font-weight: 400;
      color: var(--color-muted);
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }}
    .s3-qual {{
      display: flex;
      flex-direction: column;
      gap: var(--space-sm);
      padding-bottom: var(--space-xs);
    }}
    .s3-qual-head {{
      font-family: var(--font-display);
      font-size: var(--type-stat);
      font-weight: var(--display-weight);
      font-stretch: var(--display-stretch);
      letter-spacing: var(--tracking-display);
      line-height: 1.08;
      color: var(--color-ink);
    }}
    .s3-qual-body {{
      font-size: var(--type-body);
      font-weight: 400;
      line-height: 1.5;
      color: var(--color-muted);
      font-variant-numeric: tabular-nums;
    }}
    .s3-kv-grid {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: var(--space-lg);
      padding-top: var(--space-md);
      border-top: var(--rule-hair) solid var(--color-rule);
    }}
    .s3-kv {{
      display: flex;
      flex-direction: column;
      gap: var(--space-2xs);
    }}
    .s3-kv-k {{
      font-size: var(--type-meta);
      font-weight: 500;
      color: var(--color-muted);
    }}
    .s3-kv-v {{
      font-size: var(--type-title);
      font-weight: 500;
      color: var(--color-ink);
      font-variant-numeric: tabular-nums;
    }}

    /* Beat 06: Before/after hairline comparison + histogram well */
    .s3-b6-wrap {{
      display: flex;
      flex-direction: column;
      gap: var(--space-lg);
      height: 100%;
    }}
    .s3-ab {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1.25fr);
      gap: var(--space-2xl);
      padding-bottom: var(--space-md);
      border-bottom: var(--rule-hair) solid var(--color-rule);
    }}
    .s3-col-ref {{
      display: flex;
      flex-direction: column;
      gap: var(--space-xs);
      padding-right: var(--space-xl);
      border-right: var(--rule-hair) solid var(--color-rule);
    }}
    .s3-col-act {{
      display: flex;
      flex-direction: column;
      gap: var(--space-xs);
    }}
    .s3-col-label {{
      font-size: var(--type-meta);
      font-weight: 500;
      color: var(--color-muted);
    }}
    .s3-col-act .s3-col-label {{
      color: var(--color-ink-2);
    }}
    .s3-ab-vals {{
      display: flex;
      align-items: baseline;
      gap: var(--space-xl);
      font-variant-numeric: tabular-nums;
    }}
    .s3-val-ref {{
      font-size: var(--type-stat);
      font-weight: 400;
      color: var(--color-muted);
    }}
    .s3-val-act {{
      font-size: var(--type-h2);
      color: var(--color-ink);
    }}
    .s3-val-sub {{
      font-size: var(--type-lead);
      font-weight: 400;
      color: var(--color-ink-2);
    }}
    .s3-chart {{
      flex: 1;
      padding: var(--space-lg) var(--space-xl);
      min-height: 0;
    }}
    .s3-bar-nl, .s3-bar-st {{
      transform-box: fill-box;
      transform-origin: bottom center;
    }}
  </style>

  <div id="root" data-composition-id="s3_r4_stress" data-width="1920" data-height="1080">
    <div class="scene-surface" data-layout-ignore></div>
    <div class="progress-rail" data-layout-ignore><div id="s3-prog" class="progress-fill"></div></div>

    <!-- BEAT 05: local 0.00 -> 14.50 -->
    <div id="s3-beat05" class="beat-layer">
      <div class="folio">
        <span class="folio-brand">QNX 8.0</span>
        <span class="folio-context">Verified QEMU output, emulated timing</span>
      </div>
      <h2 id="s3-b5-h1">Twenty CPU stressors at default priority.</h2>
      <div class="body">
        <div id="s3-stmt" class="s3-statement">
          <div class="s3-fig-pair">
            <span id="s3-miss-num" class="fig s3-fig-main">3,000</span>
            <span class="s3-fig-unit">/ 3,000 misses</span>
          </div>
          <div class="s3-qual">
            <div class="s3-qual-head">Every 200 Hz deadline missed.</div>
            <div class="s3-qual-body">With 20 CPU-bound stressors competing at prio 0, median 3-hop IPC round-trip reaches <span id="s3-rtt-num">52.0 ms</span> and wake drift hits 145.7 s.</div>
          </div>
        </div>
        <div id="s3-term5" class="log-well">
          <div class="log-head">
            <span>qnxuser@qnx QEMU KVM</span>
            <span>R4 default priority (emulated)</span>
          </div>
          <div class="log-body">
            <div id="s3-l1" class="log-line"><span class="log-accent">$</span> supervisor --rate-hz 200 --steps 3000 --prio 0 --stress 20</div>
          </div>
          <div id="s3-l2" class="s3-kv-grid">
            <div class="s3-kv"><span class="s3-kv-k">Deadline misses</span><span class="s3-kv-v">3,000 / 3,000</span></div>
            <div class="s3-kv"><span class="s3-kv-k">IPC RTT p50</span><span class="s3-kv-v">52,034.21 μs</span></div>
            <div class="s3-kv"><span class="s3-kv-k">IPC RTT max</span><span class="s3-kv-v">87,945.12 μs</span></div>
            <div class="s3-kv"><span class="s3-kv-k">Wake drift max</span><span class="s3-kv-v">145.7 s</span></div>
          </div>
        </div>
      </div>
    </div>

    <!-- BEAT 06: local 14.50 -> 32.31 -->
    <div id="s3-beat06" class="beat-layer beat-hidden">
      <div class="folio">
        <span class="folio-brand">QNX 8.0</span>
        <span class="folio-context">Verified QEMU output, emulated timing</span>
      </div>
      <h2 id="s3-b6-h1">QNX SCHED_FIFO drops deadline misses to zero.</h2>
      <div class="body">
        <div class="s3-b6-wrap">
          <div id="s3-ab" class="s3-ab">
            <div class="s3-col-ref">
              <span class="s3-col-label">Default priority (prio 0, 20 stressors)</span>
              <div class="s3-ab-vals">
                <span class="s3-val-ref">3,000 / 3,000</span>
                <span class="s3-val-sub">52.0 ms median</span>
              </div>
            </div>
            <div class="s3-col-act">
              <span class="s3-col-label">QNX SCHED_FIFO (prio 20, 20 stressors)</span>
              <div class="s3-ab-vals">
                <span class="fig s3-val-act">0 / 3,000</span>
                <span class="s3-val-sub">16.01 μs median</span>
              </div>
              <div class="meter-bar"><div id="s3-fifo-meter" class="meter-bar-fill"></div></div>
            </div>
          </div>
          <div id="s3-chart-box" class="well s3-chart" data-layout-ignore>{hist_svg}</div>
          <div id="s3-disc" class="disclosure" data-hold>
            Measured on QEMU x86_64 KVM. All timing numbers are emulated and not representative of bare-metal QNX.
          </div>
        </div>
      </div>
    </div>
  </div>

  <script>
    document.documentElement.classList.add("js");
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#s3-prog", {{ scaleX: 50.16 / 165 }}, {{ scaleX: 82.47 / 165, duration: 32.31, ease: "none" }}, 0);

    // Beat 05 (0.00 -> 14.50)
    tl.fromTo("#s3-beat05", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 0);
    tl.fromTo("#s3-b5-h1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 0.15);
    tl.fromTo("#s3-stmt", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 0.55);
    tl.fromTo("#s3-term5", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 1.40);
    tl.fromTo("#s3-l2", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.50, ease: "power3.out" }}, 4.20);

    const missObj = {{ v: 0 }};
    const missEl = document.getElementById("s3-miss-num");
    tl.fromTo(missObj, {{ v: 0 }}, {{
      v: 3000,
      duration: 1.40,
      ease: "power3.out",
      onUpdate: () => {{ missEl.textContent = Math.round(missObj.v).toLocaleString("en-US"); }}
    }}, 8.20);

    const rttObj = {{ v: 0 }};
    const rttEl = document.getElementById("s3-rtt-num");
    tl.fromTo(rttObj, {{ v: 0 }}, {{
      v: 52.0,
      duration: 1.10,
      ease: "power3.out",
      onUpdate: () => {{ rttEl.textContent = rttObj.v.toFixed(1) + " ms"; }}
    }}, 11.20);

    // Cross-dissolve Beat 05 -> Beat 06
    tl.fromTo("#s3-beat05", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 14.15);
    tl.fromTo("#s3-beat06", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 14.30);

    // Beat 06 (14.50 -> 32.31)
    tl.fromTo("#s3-b6-h1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 14.45);
    tl.fromTo("#s3-ab", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 14.90);
    tl.fromTo("#s3-fifo-meter", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.70, ease: "power3.out", transformOrigin: "left center" }}, 16.00);
    tl.fromTo("#s3-chart-box", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 17.40);
    tl.fromTo(".s3-bar-nl", {{ scaleY: 0 }}, {{ scaleY: 1, duration: 0.70, stagger: 0.018, ease: "power3.out" }}, 18.00);
    tl.fromTo(".s3-bar-st", {{ scaleY: 0 }}, {{ scaleY: 1, duration: 0.75, stagger: 0.022, ease: "power3.out" }}, 19.20);
    tl.fromTo("#s3-hist-ann", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.50, ease: "power3.out" }}, 21.30);
    tl.fromTo("#s3-disc", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.50, ease: "power3.out" }}, 23.80);

    tl.fromTo("#s3-beat06", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 32.01);
    window.__timelines["s3_r4_stress"] = tl;
  </script>
</template>
"""


# ---------------------------------------------------------------------------
# 5. Scene 4 (82.47 -> 114.25, dur 31.78 s): Beat 07 SIGKILL + Beat 08 Demo C
# ---------------------------------------------------------------------------
def build_s4_r5_fault(democ: dict) -> str:
    w, h = 1664, 384
    px0, py0, pw, ph = 104, 24, 1528, 298
    y_max = 5500.0
    pts, trace_len = svg_polyline_and_len(democ["step_total_envelope"], 0.0, 12.0, 0.0, y_max, px0, py0, pw, ph)
    y_dl = py0 + ph - (5000.0 / y_max) * ph
    x_kill = px0 + (3.0 / 12.0) * pw
    area_pts = f"{px0},{py0+ph} {pts} {px0+pw},{py0+ph}"

    grid = []
    for v in [0, 2500, 5000]:
        y = py0 + ph - (v / y_max) * ph
        grid.append(f'<line x1="{px0}" y1="{y:.1f}" x2="{px0+pw}" y2="{y:.1f}" class="svg-grid"/>')
        grid.append(f'<text x="{px0-14}" y="{y+6:.1f}" class="svg-axis" text-anchor="end">{v} μs</text>')
    for t in [0, 3, 6, 9, 12]:
        x = px0 + (t / 12.0) * pw
        cls = "svg-label" if t == 3 else "svg-axis"
        grid.append(f'<text x="{x:.1f}" y="{py0+ph+34}" class="{cls}" text-anchor="middle">{t} s</text>')

    trace_svg = f"""
    <svg viewBox="0 0 {w} {h}" width="100%" height="100%" role="img" aria-label="Demo C 2,400-step total latency trace under live SIGKILL fault">
      <defs>
        <linearGradient id="s4TraceGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" class="svg-stop-top"/>
          <stop offset="100%" class="svg-stop-bot"/>
        </linearGradient>
      </defs>
      {''.join(grid)}
      <line x1="{px0}" y1="{y_dl:.1f}" x2="{px0+pw}" y2="{y_dl:.1f}" class="svg-ref-line"/>
      <text x="{px0+pw}" y="{y_dl-10:.1f}" class="svg-label-muted" text-anchor="end">5,000 μs deadline (200 Hz), 0 misses</text>
      <polygon id="s4-area" points="{area_pts}" fill="url(#s4TraceGrad)"/>
      <polyline id="s4-trace" points="{pts}" class="svg-main-line" stroke-dasharray="{trace_len}" stroke-dashoffset="{trace_len}"/>
      <g id="s4-kill-ann">
        <line x1="{x_kill:.1f}" y1="{py0}" x2="{x_kill:.1f}" y2="{py0+ph}" class="svg-pin"/>
        <text x="{x_kill+16:.1f}" y="{py0+96}" class="svg-label">SIGKILL dob_node at 3.0 s</text>
        <text x="{x_kill+16:.1f}" y="{py0+124}" class="svg-label-muted">5 fallback ticks, 7.017 ms respawn</text>
      </g>
      <g id="s4-max-ann">
        <text x="{px0+pw}" y="{py0+104}" class="svg-label-accent" text-anchor="end">Max 674.00 μs</text>
        <text x="{px0+pw}" y="{py0+132}" class="svg-label-muted" text-anchor="end">Median 26.19 μs across 2,400 steps</text>
      </g>
    </svg>"""

    return f"""<template>
  <style>
    {build_stamp("s4_r5_fault")}
    {MIDNIGHT_TOKENS_AND_BASE}

    .s4-split {{
      display: grid;
      grid-template-columns: minmax(0, 1020px) minmax(0, 1fr);
      gap: var(--space-2xl);
      align-items: center;
    }}
    .s4-ledger {{
      display: flex;
      flex-direction: column;
      border-top: var(--rule-hair) solid var(--color-rule);
    }}
    .s4-proc {{
      padding: var(--space-md) 0 var(--space-md) var(--space-md);
      border-bottom: var(--rule-hair) solid var(--color-rule);
      border-left: var(--space-3xs) solid var(--color-accent);
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: var(--space-md);
    }}
    .s4-proc-killed {{
      border-left-color: var(--color-rule-2);
      background: var(--color-paper-2);
      padding: var(--space-md);
    }}
    .s4-pname {{
      font-size: var(--type-title);
      font-weight: 500;
      color: var(--color-ink);
    }}
    .s4-proc-killed .s4-pname {{
      color: var(--color-muted);
    }}
    .s4-pstate {{
      font-size: var(--type-meta);
      font-weight: 400;
      color: var(--color-ink-2);
      font-variant-numeric: tabular-nums;
      text-align: right;
    }}
    .s4-proc-killed .s4-pstate {{
      color: var(--color-muted);
    }}
    .s4-b8-wrap {{
      display: flex;
      flex-direction: column;
      gap: var(--space-lg);
      height: 100%;
    }}
    /* 4-column hairline stat row (no boxes!) */
    .s4-stats {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      border-top: var(--rule-hair) solid var(--color-rule);
      border-bottom: var(--rule-hair) solid var(--color-rule);
    }}
    .s4-stat {{
      padding: var(--space-md) var(--space-lg);
      border-right: var(--rule-hair) solid var(--color-rule);
      display: flex;
      flex-direction: column;
      gap: var(--space-2xs);
    }}
    .s4-stat:first-child {{ padding-left: 0; }}
    .s4-stat:last-child {{ border-right: none; padding-right: 0; }}
    .s4-stat-lead {{
      border-top: var(--meter-h) solid var(--color-accent);
      margin-top: calc(-1 * var(--rule-hair));
    }}
    .s4-sk {{
      font-size: var(--type-meta);
      font-weight: 500;
      color: var(--color-muted);
    }}
    .s4-sv {{
      font-size: var(--type-stat);
      color: var(--color-ink);
    }}
    .s4-chart {{
      flex: 1;
      padding: var(--space-md) var(--space-xl);
      min-height: 0;
    }}
    .s4-wd {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      padding-top: var(--space-sm);
      border-top: var(--rule-hair) solid var(--color-rule);
      font-size: var(--type-meta);
      color: var(--color-muted);
      font-variant-numeric: tabular-nums;
    }}
    .s4-wd-val {{
      color: var(--color-ink);
      font-weight: 500;
      margin-left: var(--space-xs);
    }}
  </style>

  <div id="root" data-composition-id="s4_r5_fault" data-width="1920" data-height="1080">
    <div class="scene-surface" data-layout-ignore></div>
    <div class="progress-rail" data-layout-ignore><div id="s4-prog" class="progress-fill"></div></div>

    <!-- BEAT 07: local 0.00 -> 14.68 -->
    <div id="s4-beat07" class="beat-layer">
      <div class="folio">
        <span class="folio-brand">QNX 8.0</span>
        <span class="folio-context">Verified QEMU output, Demo C and R5</span>
      </div>
      <h2 id="s4-b7-h1">Mid-flight SIGKILL isolated to dob_node.</h2>
      <div class="body">
        <div class="s4-split">
          <div id="s4-term7" class="log-well">
            <div class="log-head">
              <span>qnxuser@qnx QEMU KVM</span>
              <span>Demo C fault injection</span>
            </div>
            <div class="log-body">
              <div id="s4-l1" class="log-line"><code><span class="log-accent">$</span> supervisor --scenario demo_c \\</code></div>
              <div id="s4-l2" class="log-line"><code>  --rate-hz 200 --steps 2400 \\</code></div>
              <div id="s4-l3" class="log-line">  --prio 20 <span class="log-strong">--kill-target dob</span></div>
              <div id="s4-l4" class="log-line log-dim">[2.0 s] Ocean current pulse active (2 to 7 s)</div>
              <div id="s4-l5" class="log-line"><span class="log-strong">[3.0 s] SIGKILL sent to dob_node (PID 1753117)</span></div>
              <div id="s4-l6" class="log-line"><span class="log-accent">[3.0 s]</span> ESRCH caught, safe fallback active</div>
            </div>
          </div>
          <div class="s4-ledger">
            <div id="s4-nd-dob" class="s4-proc s4-proc-killed">
              <span class="s4-pname">dob_node</span>
              <span class="s4-pstate">SIGKILL at 3.0 s, PID 1753117</span>
            </div>
            <div id="s4-nd-plant" class="s4-proc">
              <span class="s4-pname">plant_sim</span>
              <span class="s4-pstate">Running at 200 Hz</span>
            </div>
            <div id="s4-nd-ctrl" class="s4-proc">
              <span class="s4-pname">ctrl_node</span>
              <span class="s4-pstate">Running 6-DoF control</span>
            </div>
            <div id="s4-nd-alloc" class="s4-proc">
              <span class="s4-pname">alloc_node</span>
              <span class="s4-pstate">Running QP allocator</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- BEAT 08: local 14.68 -> 31.78 -->
    <div id="s4-beat08" class="beat-layer beat-hidden">
      <div class="folio">
        <span class="folio-brand">QNX 8.0</span>
        <span class="folio-context">Verified QEMU output, emulated timing</span>
      </div>
      <h2 id="s4-b8-h1">Zero crashes, five-tick fallback, 7.0 ms respawn.</h2>
      <div class="body">
        <div class="s4-b8-wrap">
          <div class="s4-stats">
            <div id="s4-mk1" class="s4-stat">
              <span class="s4-sk">Deadline misses</span>
              <span class="fig s4-sv">0 / 2,400</span>
            </div>
            <div id="s4-mk2" class="s4-stat">
              <span class="s4-sk">Safe fallback</span>
              <span class="fig s4-sv">5 ticks</span>
            </div>
            <div id="s4-mk3" class="s4-stat s4-stat-lead">
              <span class="s4-sk">Watchdog respawn</span>
              <span id="s4-ms-num" class="fig s4-sv">7.017 ms</span>
            </div>
            <div id="s4-mk4" class="s4-stat">
              <span class="s4-sk">IPC reconnect</span>
              <span class="fig s4-sv">1 auto</span>
            </div>
          </div>
          <div id="s4-chart-box" class="well s4-chart" data-layout-ignore>{trace_svg}</div>
          <div id="s4-wd" class="s4-wd">
            <span>R5 kill-to-ready (QEMU emulated)</span>
            <span>dob_node<span class="s4-wd-val">7.017 ms</span></span>
            <span>alloc_node<span class="s4-wd-val">6.909 ms</span></span>
            <span>ctrl_node<span class="s4-wd-val">7.328 ms</span></span>
          </div>
        </div>
      </div>
    </div>
  </div>

  <script>
    document.documentElement.classList.add("js");
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#s4-prog", {{ scaleX: 82.47 / 165 }}, {{ scaleX: 114.25 / 165, duration: 31.78, ease: "none" }}, 0);

    // Beat 07 (0.00 -> 14.68)
    tl.fromTo("#s4-beat07", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 0);
    tl.fromTo("#s4-b7-h1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 0.15);
    tl.fromTo("#s4-term7", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 0.55);
    ["#s4-l1","#s4-l2","#s4-l3","#s4-l4","#s4-l5","#s4-l6"].forEach((sel, idx) => {{
      tl.fromTo(sel, {{ opacity: 0 }}, {{ opacity: 1, duration: 0.32, ease: "power3.out" }}, 1.15 + idx * 1.15);
    }});
    tl.fromTo("#s4-nd-dob",   {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 6.40);
    tl.fromTo("#s4-nd-plant", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 9.80);
    tl.fromTo("#s4-nd-ctrl",  {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 10.60);
    tl.fromTo("#s4-nd-alloc", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 11.40);

    // Cross-dissolve Beat 07 -> Beat 08
    tl.fromTo("#s4-beat07", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 14.35);
    tl.fromTo("#s4-beat08", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 14.50);

    // Beat 08 (14.68 -> 31.78)
    tl.fromTo("#s4-b8-h1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 14.65);
    tl.fromTo(["#s4-mk1","#s4-mk2","#s4-mk3","#s4-mk4"],
      {{ opacity: 0, y: 10 }},
      {{ opacity: 1, y: 0, duration: 0.45, stagger: 0.10, ease: "power3.out" }}, 15.00);
    tl.fromTo("#s4-chart-box", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 16.00);
    tl.fromTo("#s4-trace", {{ strokeDashoffset: {trace_len} }}, {{ strokeDashoffset: 0, duration: 2.20, ease: "power2.inOut" }}, 16.60);
    tl.fromTo("#s4-area", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.85, ease: "power2.out" }}, 17.80);
    tl.fromTo("#s4-kill-ann", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.45, ease: "power3.out" }}, 19.60);
    tl.fromTo("#s4-max-ann", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.45, ease: "power3.out" }}, 22.00);

    const msObj = {{ v: 0 }};
    const msEl = document.getElementById("s4-ms-num");
    tl.fromTo(msObj, {{ v: 0 }}, {{
      v: 7.017,
      duration: 1.00,
      ease: "power3.out",
      onUpdate: () => {{ msEl.textContent = msObj.v.toFixed(3) + " ms"; }}
    }}, 25.00);
    tl.fromTo("#s4-wd", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.50, ease: "power3.out" }}, 26.80);

    tl.fromTo("#s4-beat08", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 31.48);
    window.__timelines["s4_r5_fault"] = tl;
  </script>
</template>
"""


# ---------------------------------------------------------------------------
# 6. Scene 5 (114.25 -> 148.84, dur 34.59 s): Beat 09 S2/S4 + Beat 10 M4/R6
# ---------------------------------------------------------------------------
def build_s5_proof_parity(cl: dict, mp: dict) -> str:
    # Demo A (S2) SVG — pure Midnight data viz (1 accent series + 1 muted dashed reference)
    wa, ha = 780, 396
    pxa, pya, pwa, pha = 74, 24, 686, 316
    p_an, _ = svg_polyline_and_len(cl["demo_a_err_naive"], 0.0, 12.0, 0.0, 2.4, pxa, pya, pwa, pha)
    p_aq, len_aq = svg_polyline_and_len(cl["demo_a_err_qp"], 0.0, 12.0, 0.0, 2.4, pxa, pya, pwa, pha)
    x_p0 = pxa + (2.0 / 12.0) * pwa
    x_p1 = pxa + (7.0 / 12.0) * pwa

    grid_a = []
    for v in [0.0, 1.2, 2.4]:
        y = pya + pha - (v / 2.4) * pha
        grid_a.append(f'<line x1="{pxa}" y1="{y:.1f}" x2="{pxa+pwa}" y2="{y:.1f}" class="svg-grid"/>')
        grid_a.append(f'<text x="{pxa-12}" y="{y+6:.1f}" class="svg-axis" text-anchor="end">{v:.1f} m</text>')
    for t in [0, 4, 8, 12]:
        x = pxa + (t / 12.0) * pwa
        grid_a.append(f'<text x="{x:.1f}" y="{pya+pha+34}" class="svg-axis" text-anchor="middle">{t} s</text>')

    svg_a = f"""
    <svg viewBox="0 0 {wa} {ha}" width="100%" height="100%" role="img" aria-label="S2 current pulse position error comparison">
      <rect x="{x_p0:.1f}" y="{pya}" width="{x_p1-x_p0:.1f}" height="{pha}" class="svg-pulse-band"/>
      {''.join(grid_a)}
      <text x="{(x_p0+x_p1)/2:.1f}" y="{pya+28}" class="svg-label-muted" text-anchor="middle">Current pulse 2 to 7 s</text>
      <polyline id="s5-an" points="{p_an}" class="svg-ref-line"/>
      <polyline id="s5-aq" points="{p_aq}" class="svg-main-line" stroke-dasharray="{len_aq}" stroke-dashoffset="{len_aq}"/>
      <g transform="translate({pxa+pwa-260},{pya+46})">
        <line x1="0" y1="10" x2="32" y2="10" class="svg-main-line"/>
        <text x="44" y="16" class="svg-label">QP+DOB (0.779 m)</text>
        <line x1="0" y1="40" x2="32" y2="40" class="svg-ref-line"/>
        <text x="44" y="46" class="svg-label-muted">Naive (0.864 m)</text>
      </g>
    </svg>"""

    # Demo B (S4) SVG
    wb, hb = 780, 396
    pxb, pyb, pwb, phb = 74, 24, 686, 316
    p_bn, _ = svg_polyline_and_len(cl["demo_b_att_naive"], 0.0, 12.0, 0.0, 0.70, pxb, pyb, pwb, phb)
    p_bq, len_bq = svg_polyline_and_len(cl["demo_b_att_qp"], 0.0, 12.0, 0.0, 0.70, pxb, pyb, pwb, phb)
    x_f = pxb + (4.0 / 12.0) * pwb

    grid_b = []
    for v in [0.0, 0.3, 0.6]:
        y = pyb + phb - (v / 0.70) * phb
        grid_b.append(f'<line x1="{pxb}" y1="{y:.1f}" x2="{pxb+pwb}" y2="{y:.1f}" class="svg-grid"/>')
        grid_b.append(f'<text x="{pxb-12}" y="{y+6:.1f}" class="svg-axis" text-anchor="end">{v:.1f}</text>')
    for t in [0, 4, 8, 12]:
        x = pxb + (t / 12.0) * pwb
        cls = "svg-label" if t == 4 else "svg-axis"
        grid_b.append(f'<text x="{x:.1f}" y="{pyb+phb+34}" class="{cls}" text-anchor="middle">{t} s</text>')

    svg_b = f"""
    <svg viewBox="0 0 {wb} {hb}" width="100%" height="100%" role="img" aria-label="S4 thruster T0 failure attitude error comparison">
      {''.join(grid_b)}
      <line x1="{x_f:.1f}" y1="{pyb}" x2="{x_f:.1f}" y2="{pyb+phb}" class="svg-pin"/>
      <text x="{x_f+12:.1f}" y="{pyb+28}" class="svg-label">T0 loss at 4.0 s</text>
      <polyline id="s5-bn" points="{p_bn}" class="svg-ref-line"/>
      <polyline id="s5-bq" points="{p_bq}" class="svg-main-line" stroke-dasharray="{len_bq}" stroke-dashoffset="{len_bq}"/>
      <g transform="translate({pxb+pwb-274},{pyb+46})">
        <line x1="0" y1="10" x2="32" y2="10" class="svg-main-line"/>
        <text x="44" y="16" class="svg-label">QP (0.0000 rad)</text>
        <line x1="0" y1="40" x2="32" y2="40" class="svg-ref-line"/>
        <text x="44" y="46" class="svg-label-muted">Unaware (0.0997)</text>
      </g>
    </svg>"""

    parity_rows = "".join(
        f'<tr><td class="s5-td-k">{html.escape(s["id"])}</td>'
        f'<td class="tnum">{html.escape(s["pos_rmse_m"])} m</td>'
        f'<td class="s5-td-acc tnum">{html.escape(s["diff"])}</td></tr>'
        for s in mp["r6_scenarios"]
    )

    return f"""<template>
  <style>
    {build_stamp("s5_proof_parity")}
    {MIDNIGHT_TOKENS_AND_BASE}

    .s5-b9-wrap {{
      display: flex;
      flex-direction: column;
      gap: var(--space-lg);
      height: 100%;
    }}
    .s5-grid2 {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: var(--space-xl);
      flex: 1;
      min-height: 0;
    }}
    .s5-pwell {{
      background: var(--color-paper-2);
      padding: var(--space-lg) var(--space-xl);
      display: flex;
      flex-direction: column;
      gap: var(--space-md);
      min-height: 0;
    }}
    .s5-phead {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: var(--space-md);
      padding-bottom: var(--space-sm);
      border-bottom: var(--rule-hair) solid var(--color-rule);
    }}
    .s5-pk {{
      font-size: var(--type-title);
      font-weight: 500;
      color: var(--color-ink);
    }}
    .s5-pv {{
      font-size: var(--type-stat);
      color: var(--color-accent);
    }}
    .s5-psvg {{
      flex: 1;
      min-height: 0;
    }}

    /* Beat 10: Monumental editorial proof columns separated by 1px vertical hairline */
    .s5-b10-grid {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: var(--space-2xl);
      align-items: stretch;
      padding-top: var(--space-lg);
      border-top: var(--rule-hair) solid var(--color-rule);
    }}
    .s5-col {{
      display: flex;
      flex-direction: column;
      gap: var(--space-md);
    }}
    .s5-col-left {{
      padding-right: var(--space-xl);
      border-right: var(--rule-hair) solid var(--color-rule);
    }}
    .s5-hk {{
      font-size: var(--type-meta);
      font-weight: 500;
      color: var(--color-muted);
    }}
    .s5-giant {{
      font-size: var(--type-fig-md);
    }}
    .s5-meter-short {{
      width: 144px;
    }}
    .s5-sub {{
      font-size: var(--type-lead);
      font-weight: 400;
      color: var(--color-ink-2);
      line-height: 1.45;
    }}
    .s5-r1b {{
      margin-top: var(--space-lg);
      padding-top: var(--space-md);
      border-top: var(--rule-hair) solid var(--color-rule);
      display: flex;
      flex-direction: column;
      gap: var(--space-2xs);
      font-size: var(--type-body);
      color: var(--color-ink-2);
      font-variant-numeric: tabular-nums;
    }}
    .s5-r1b-disc {{
      font-size: var(--type-meta);
      color: var(--color-muted);
    }}
    .s5-tbl {{
      margin-top: var(--space-sm);
      width: 100%;
      border-collapse: collapse;
      font-size: var(--type-body);
    }}
    .s5-tbl th {{
      text-align: left;
      font-size: var(--type-meta);
      font-weight: 500;
      color: var(--color-muted);
      padding: var(--space-sm) var(--space-xs);
      border-bottom: var(--rule-hair) solid var(--color-rule-2);
      white-space: nowrap;
    }}
    .s5-tbl th:first-child, .s5-tbl td:first-child {{ padding-left: 0; }}
    .s5-tbl td {{
      padding: var(--space-md) var(--space-xs);
      border-bottom: var(--rule-hair) solid var(--color-rule);
      color: var(--color-ink-2);
      white-space: nowrap;
    }}
    .s5-td-k {{
      font-weight: 500;
      color: var(--color-ink);
    }}
    .s5-td-acc {{
      font-weight: 500;
      color: var(--color-accent);
    }}
  </style>

  <div id="root" data-composition-id="s5_proof_parity" data-width="1920" data-height="1080">
    <div class="scene-surface" data-layout-ignore></div>
    <div class="progress-rail" data-layout-ignore><div id="s5-prog" class="progress-fill"></div></div>

    <!-- BEAT 09: local 0.00 -> 20.28 -->
    <div id="s5-beat09" class="beat-layer">
      <div class="folio">
        <span class="folio-brand">QNX 8.0</span>
        <span class="folio-context">100 paired Monte Carlo seeds, simulation only</span>
      </div>
      <h2 id="s5-b9-h1">Closed-loop proof under currents and thruster failure.</h2>
      <div class="body">
        <div class="s5-b9-wrap">
          <div class="s5-grid2">
            <div id="s5-pa" class="s5-pwell" data-hold>
              <div class="s5-phead">
                <span class="s5-pk">S2 current pulse</span>
                <span id="s5-win-num" class="fig s5-pv">99 / 100</span>
              </div>
              <div class="s5-psvg" data-layout-ignore>{svg_a}</div>
            </div>
            <div id="s5-pb" class="s5-pwell" data-hold>
              <div class="s5-phead">
                <span class="s5-pk">S4 thruster T0 loss</span>
                <span class="fig s5-pv">0.0000 rad</span>
              </div>
              <div class="s5-psvg" data-layout-ignore>{svg_b}</div>
            </div>
          </div>
          <div id="s5-sim-note" class="disclosure">
            Self-made 6-DoF ROV simulation, not validated against a physical vehicle. 900 total episodes, 0 NaNs.
          </div>
        </div>
      </div>
    </div>

    <!-- BEAT 10: local 20.28 -> 34.59 -->
    <div id="s5-beat10" class="beat-layer beat-hidden">
      <div class="folio">
        <span class="folio-brand">QNX 8.0</span>
        <span class="folio-context">M4 SciPy BVLS check and R6 QNX parity</span>
      </div>
      <h2 id="s5-b10-h1">SciPy BVLS check and 8-decimal QNX parity.</h2>
      <div class="body">
        <div class="s5-b10-grid">
          <div id="s5-m4" class="s5-col s5-col-left">
            <span class="s5-hk">M4 against SciPy BVLS across 10,000 cases</span>
            <div id="s5-gap-num" class="fig s5-giant">5.588e−09</div>
            <div class="meter-bar s5-meter-short"><div class="meter-bar-fill"></div></div>
            <div class="s5-sub">Maximum objective gap (pass threshold &lt; 1e−6).</div>
            <div id="s5-m4-sub" class="s5-r1b">
              <div>R1b over 100,000 cases: max 13 iterations, 0 failures.</div>
              <div class="s5-r1b-disc">Empirical maximum, not a formal WCET bound.</div>
            </div>
          </div>
          <div id="s5-r6" class="s5-col" data-hold>
            <span class="s5-hk">R6 single-process host vs 4-process QNX build</span>
            <div class="fig s5-giant">0.00000000</div>
            <div class="s5-sub">Exact parity to 8 decimal places across all runs.</div>
            <table class="s5-tbl">
              <thead><tr><th>Case</th><th>Position RMSE</th><th>Parity diff</th></tr></thead>
              <tbody>{parity_rows}</tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </div>

  <script>
    document.documentElement.classList.add("js");
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#s5-prog", {{ scaleX: 114.25 / 165 }}, {{ scaleX: 148.84 / 165, duration: 34.59, ease: "none" }}, 0);

    // Beat 09 (0.00 -> 20.28)
    tl.fromTo("#s5-beat09", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 0);
    tl.fromTo("#s5-b9-h1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 0.15);
    tl.fromTo("#s5-sim-note", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.50, ease: "power3.out" }}, 1.25);
    tl.fromTo("#s5-pa", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 0.85);
    tl.fromTo("#s5-an", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.65, ease: "power2.out" }}, 2.00);
    tl.fromTo("#s5-aq", {{ strokeDashoffset: {len_aq} }}, {{ strokeDashoffset: 0, duration: 4.40, ease: "power2.inOut" }}, 3.20);

    const winObj = {{ v: 0 }};
    const winEl = document.getElementById("s5-win-num");
    tl.fromTo(winObj, {{ v: 0 }}, {{
      v: 99,
      duration: 1.35,
      ease: "power3.out",
      onUpdate: () => {{ winEl.textContent = Math.round(winObj.v) + " / 100"; }}
    }}, 9.40);

    tl.fromTo("#s5-pb", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 12.20);
    tl.fromTo("#s5-bn", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.65, ease: "power2.out" }}, 13.10);
    tl.fromTo("#s5-bq", {{ strokeDashoffset: {len_bq} }}, {{ strokeDashoffset: 0, duration: 3.40, ease: "power2.inOut" }}, 14.10);

    // Cross-dissolve Beat 09 -> Beat 10
    tl.fromTo("#s5-beat09", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 19.65);
    tl.fromTo("#s5-beat10", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 19.80);

    // Beat 10 (20.28 -> 34.59)
    tl.fromTo("#s5-b10-h1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 19.95);
    tl.fromTo("#s5-m4", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 20.30);
    const gapObj = {{ v: 0 }};
    const gapEl = document.getElementById("s5-gap-num");
    tl.fromTo(gapObj, {{ v: 0 }}, {{
      v: 5.588,
      duration: 1.25,
      ease: "power3.out",
      onUpdate: () => {{ gapEl.textContent = gapObj.v.toFixed(3) + "e\u221209"; }}
    }}, 23.40);
    tl.fromTo("#s5-m4-sub", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.45, ease: "power3.out" }}, 25.80);
    tl.fromTo("#s5-r6", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 28.00);

    tl.fromTo("#s5-beat10", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 34.29);
    window.__timelines["s5_proof_parity"] = tl;
  </script>
</template>
"""


# ---------------------------------------------------------------------------
# 7. Scene 6 (148.84 -> 165.00, dur 16.16 s): Beat 11 + Beat 12 + Beat 13 End Card
# ---------------------------------------------------------------------------
def build_s6_closing_endcard() -> str:
    return f"""<template>
  <style>
    {build_stamp("s6_closing_endcard")}
    {MIDNIGHT_TOKENS_AND_BASE}

    .s6-index {{
      width: 1120px;
      display: flex;
      flex-direction: column;
      border-top: var(--rule-hair) solid var(--color-rule);
    }}
    .s6-row {{
      padding: var(--space-lg) 0;
      border-bottom: var(--rule-hair) solid var(--color-rule);
      display: flex;
      flex-direction: column;
      gap: var(--space-2xs);
    }}
    .s6-path {{
      font-size: var(--type-meta);
      font-weight: 500;
      color: var(--color-accent);
    }}
    .s6-title {{
      font-size: var(--type-title);
      font-weight: 500;
      color: var(--color-ink);
    }}
    .s6-desc {{
      font-size: var(--type-body);
      font-weight: 400;
      color: var(--color-muted);
    }}

    /* Beat 12: Concise Quickstart readable in 3.5 s */
    .s6-qwrap {{
      display: flex;
      flex-direction: column;
      gap: var(--space-xl);
    }}
    .s6-qbody {{
      font-size: var(--type-title);
      line-height: 1.65;
      gap: var(--space-sm);
    }}
    .s6-checks {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      border-top: var(--rule-hair) solid var(--color-rule);
      border-bottom: var(--rule-hair) solid var(--color-rule);
    }}
    .s6-check {{
      padding: var(--space-md) var(--space-lg);
      border-right: var(--rule-hair) solid var(--color-rule);
      font-size: var(--type-lead);
      font-weight: 500;
      color: var(--color-ink-2);
      font-variant-numeric: tabular-nums;
    }}
    .s6-check:first-child {{ padding-left: 0; }}
    .s6-check:last-child {{ border-right: none; padding-right: 0; }}

    /* Beat 13: Left-aligned architectural Midnight film title card (no captions) */
    .s6-end-layer {{
      position: absolute;
      inset: 0;
      padding: var(--safe-top) var(--safe-x) var(--safe-bottom) var(--safe-x);
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: flex-start;
      gap: var(--space-lg);
    }}
    .s6-end-track {{
      font-size: var(--type-body);
      font-weight: 500;
      color: var(--color-muted);
    }}
    .s6-end-title {{
      font-family: var(--font-display);
      font-size: var(--type-end-h1);
      font-weight: var(--display-weight);
      font-stretch: var(--display-stretch);
      font-synthesis: none;
      letter-spacing: var(--tracking-display);
      line-height: 1.02;
      color: var(--color-ink);
      margin: 0;
    }}
    .s6-end-rule {{
      width: 144px;
    }}
    .s6-end-tag {{
      font-size: var(--type-lead);
      font-weight: 400;
      color: var(--color-ink-2);
      line-height: 1.45;
    }}
    .s6-end-repo {{
      margin-top: var(--space-sm);
      background: var(--color-paper-2);
      padding: var(--space-md) var(--space-lg);
      font-size: var(--type-title);
      font-weight: 500;
      color: var(--color-ink);
      border-left: var(--space-3xs) solid var(--color-accent);
    }}
    .s6-end-disc {{
      position: absolute;
      left: var(--safe-x);
      right: var(--safe-x);
      bottom: var(--safe-bottom);
      padding-top: var(--space-sm);
      border-top: var(--rule-hair) solid var(--color-rule);
      font-size: var(--type-meta);
      color: var(--color-muted);
    }}
  </style>

  <div id="root" data-composition-id="s6_closing_endcard" data-width="1920" data-height="1080">
    <div class="scene-surface" data-layout-ignore></div>
    <div class="progress-rail" data-layout-ignore><div id="s6-prog" class="progress-fill"></div></div>

    <!-- BEAT 11: local 0.00 -> 8.86 (PiP ON) -->
    <div id="s6-beat11" class="beat-layer">
      <div class="folio">
        <span class="folio-brand">QNX 8.0</span>
        <span class="folio-context">Open-source and reproducible</span>
      </div>
      <h2 id="s6-b11-h1">V&amp;V40 suite, Colab, and QNX 8.0 codelab.</h2>
      <div class="body pip-clear">
        <div class="s6-index">
          <div id="s6-c1" class="s6-row">
            <div class="s6-path">docs/VERIFICATION.md</div>
            <div class="s6-title">4-layer V&amp;V40 verification suite</div>
            <div class="s6-desc">Unit tests, paired Monte Carlo sweeps, and QNX QEMU checks</div>
          </div>
          <div id="s6-c2" class="s6-row">
            <div class="s6-path">montecarlo_s1_s5_colab.ipynb</div>
            <div class="s6-title">One-click Google Colab (100 seeds)</div>
            <div class="s6-desc">Reproduce S1 to S5 closed-loop sweeps directly in the browser</div>
          </div>
          <div id="s6-c3" class="s6-row">
            <div class="s6-path">docs/CODELAB.md</div>
            <div class="s6-title">7-step QNX 8.0 developer codelab</div>
            <div class="s6-desc">Build, spawn, and verify all five processes end-to-end</div>
          </div>
        </div>
      </div>
    </div>

    <!-- BEAT 12: local 8.86 -> 12.38 (3.52 s — PiP OFF) -->
    <div id="s6-beat12" class="beat-layer beat-hidden">
      <div class="folio">
        <span class="folio-brand">QNX 8.0</span>
        <span class="folio-context">Quickstart reproduction</span>
      </div>
      <h2 id="s6-b12-h1">Reproduce every benchmark from source.</h2>
      <div class="body">
        <div class="s6-qwrap">
          <div id="s6-qterm" class="log-well">
            <div class="log-head">
              <span>Zero external C dependencies</span>
              <span>Host and QNX SDP 8.0</span>
            </div>
            <div class="log-body s6-qbody">
              <div class="log-line"><span class="log-accent">$</span> git clone github.com/Teaquilla/qnx-rov-6dof-control</div>
              <div class="log-line"><span class="log-accent">$</span> make all &amp;&amp; make test &amp;&amp; make mc</div>
              <div class="log-line"><span class="log-accent">$</span> make -f Makefile.qnx all &amp;&amp; bash tools/run_qnx_bench.sh</div>
            </div>
          </div>
          <div id="s6-checks" class="s6-checks">
            <div class="s6-check">0 compiler warnings</div>
            <div class="s6-check">900 Monte Carlo episodes</div>
            <div class="s6-check">0 bound violations or NaNs</div>
          </div>
        </div>
      </div>
    </div>

    <!-- BEAT 13: local 12.38 -> 16.16 (3.78 s — End Card, No Captions) -->
    <div id="s6-beat13" class="s6-end-layer beat-hidden" data-hold>
      <div id="s6-e-track" class="s6-end-track">QNX Global Hackathon 2026, Robotics and Medical track</div>
      <h1 id="s6-e-title" class="s6-end-title">Deterministic 6-DoF ROV<br/>control on QNX 8.0.</h1>
      <div id="s6-e-rule" class="meter-bar s6-end-rule"><div class="meter-bar-fill"></div></div>
      <div id="s6-e-tag" class="s6-end-tag">Zero-heap C11, five isolated QNX 8.0 processes, and live fault recovery.</div>
      <div id="s6-e-repo" class="s6-end-repo">github.com/Teaquilla/qnx-rov-6dof-control</div>
      <div id="s6-e-disc" class="s6-end-disc">Simulated 6-DoF ROV plant. QEMU x86_64 timing is emulated, not representative of bare-metal QNX.</div>
    </div>
  </div>

  <script>
    document.documentElement.classList.add("js");
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#s6-prog", {{ scaleX: 148.84 / 165 }}, {{ scaleX: 1.0, duration: 16.16, ease: "none" }}, 0);

    // Beat 11 (0.00 -> 8.86)
    tl.fromTo("#s6-beat11", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.30, ease: "power2.inOut" }}, 0);
    tl.fromTo("#s6-b11-h1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 0.10);
    tl.fromTo("#s6-c1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 0.70);
    tl.fromTo("#s6-c2", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 3.60);
    tl.fromTo("#s6-c3", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 5.90);

    // Beat 11 -> Beat 12
    tl.fromTo("#s6-beat11", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 8.56);
    tl.fromTo("#s6-beat12", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.32, ease: "power2.inOut" }}, 8.74);
    tl.fromTo("#s6-qterm", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.42, ease: "power3.out" }}, 8.84);
    tl.fromTo("#s6-checks", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.42, ease: "power3.out" }}, 9.20);

    // Beat 12 -> Beat 13 End Card (hide top progress rail cleanly on final card)
    tl.fromTo("#s6-beat12", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 12.08);
    tl.fromTo(".progress-rail", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 12.08);
    tl.fromTo("#s6-beat13", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 12.26);
    tl.fromTo(["#s6-e-track", "#s6-e-title", "#s6-e-rule", "#s6-e-tag", "#s6-e-repo", "#s6-e-disc"],
      {{ opacity: 0, y: 10 }},
      {{ opacity: 1, y: 0, duration: 0.45, stagger: 0.06, ease: "power3.out" }}, 12.35);

    window.__timelines["s6_closing_endcard"] = tl;
  </script>
</template>
"""


# ---------------------------------------------------------------------------
# 8. Burned-In Captions (0.00 -> 165.00 s): Square Midnight plate, Mona Sans 500
# ---------------------------------------------------------------------------
def build_captions_comp(cues: list[dict]) -> str:
    cue_divs = []
    for c in cues:
        inner = "<br/>".join(html.escape(ln) for ln in c["lines"])
        cue_divs.append(f'      <div id="cap-{c["id"]}" class="cap-box" data-layout-allow-caption-zone>{inner}</div>')
    cues_js = json.dumps([{"id": c["id"], "s": c["start"], "e": c["end"]} for c in cues])

    return f"""<template>
  <style>
    {build_stamp("captions", copy_verbatim=True)}
    {MIDNIGHT_TOKENS_AND_BASE}

    html, body, #root {{
      background: var(--color-transparent);
      pointer-events: none;
    }}
    .cap-stage {{
      position: absolute;
      left: var(--safe-x);
      right: var(--safe-x);
      bottom: var(--safe-bottom);
      height: 112px;
      display: flex;
      align-items: flex-end;
      justify-content: center;
      pointer-events: none;
    }}
    .cap-box {{
      position: absolute;
      bottom: 0;
      background: var(--color-scrim);
      border-top: var(--rule-hair) solid var(--color-rule-2);
      border-radius: var(--radius-card);
      padding: var(--space-xs) var(--space-lg);
      font-family: var(--font-body);
      font-size: var(--type-caption);
      font-weight: 500;
      font-stretch: 100%;
      line-height: 1.28;
      color: var(--color-ink);
      text-align: center;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }}
    .js .cap-box {{
      opacity: 0;
    }}
  </style>

  <div id="root" data-composition-id="captions" data-width="1920" data-height="1080">
    <div class="cap-stage" data-layout-allow-caption-zone>
{chr(10).join(cue_divs)}
    </div>
  </div>

  <script>
    document.documentElement.classList.add("js");
    const cues = {cues_js};
    const tl = gsap.timeline({{ paused: true }});
    cues.forEach((c) => {{
      const sel = "#cap-" + c.id;
      const fadeIn = 0.14;
      const fadeOut = 0.14;
      tl.fromTo(sel, {{ opacity: 0, y: 4 }}, {{ opacity: 1, y: 0, duration: fadeIn, ease: "power2.out" }}, c.s);
      tl.fromTo(sel, {{ opacity: 1, y: 0 }}, {{ opacity: 0, y: -3, duration: fadeOut, ease: "power2.in", immediateRender: false }}, Math.max(c.s + fadeIn + 0.1, c.e - fadeOut));
    }});
    window.__timelines["captions"] = tl;
  </script>
</template>
"""


# ---------------------------------------------------------------------------
# 9. Root index.html (165.00 s, Preset B audio, Full-Res Square Midnight PiP)
# ---------------------------------------------------------------------------
def build_index_html() -> str:
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <meta name="description" content="Deterministic 6-DoF ROV flight control and active-set QP allocator across five QNX 8.0 microkernel processes." />
    <link rel="icon" href="data:," />
    <title>QNX 8.0 6-DoF ROV Flight Control Demo</title>
    <script src="assets/vendor/gsap.min.js"></script>
    <style>
      {build_stamp("main_root")}
      {MIDNIGHT_TOKENS_AND_BASE}

      html, body {{
        width: 1920px;
        height: 1080px;
      }}
      #root {{
        position: relative;
        width: 1920px;
        height: 1080px;
      }}
      .base-bg {{
        position: absolute;
        inset: 0;
        background: var(--color-paper);
        z-index: 1;
      }}
      .scene-host {{
        position: absolute;
        inset: 0;
        z-index: 10;
      }}
      .caption-host {{
        position: absolute;
        inset: 0;
        z-index: 40;
        pointer-events: none;
      }}
      /* Midnight square presenter PiP: 0px radius, subtle 1px inset hairline, soft dark shadow */
      .pip-frame {{
        position: absolute;
        left: 1480px;
        top: 366px;
        width: 344px;
        height: 344px;
        border-radius: var(--radius-card);
        overflow: hidden;
        outline: var(--rule-hair) solid var(--color-inset);
        outline-offset: calc(-1 * var(--rule-hair));
        box-shadow: var(--shadow-card);
        z-index: 30;
        background: var(--color-paper-2);
      }}
      .js .pip-hidden {{
        opacity: 0;
      }}
      .pip-video {{
        position: absolute;
        left: 0;
        top: 0;
        width: 344px;
        height: 344px;
        object-fit: cover;
        border-radius: var(--radius-card);
      }}
    </style>
  </head>
  <body>
    <div
      id="root"
      data-composition-id="main"
      data-start="0"
      data-duration="165"
      data-fps="30"
      data-width="1920"
      data-height="1080"
    >
      <div class="base-bg" data-layout-ignore></div>

      <!-- TRACK 0: Locked Mastered Narration Audio (Preset B: -14.2 LUFS, -1.0 dBTP) -->
      <audio
        id="narration-main"
        class="clip"
        src="assets/audio/narration_mastered_B_strong.wav"
        data-start="0"
        data-duration="161.22"
        data-volume="1"
        data-track-index="0"
      ></audio>

      <!-- TRACK 1: Modular HyperFrames Visual Sub-Compositions (Midnight v2) -->
      <div id="s1_intro" class="scene-host" data-composition-id="s1_intro" data-composition-src="compositions/s1_intro.html" data-start="0" data-duration="22.86" data-width="1920" data-height="1080" data-track-index="1" data-track-kind="graphics"></div>
      <div id="s2_core_ipc" class="scene-host" data-composition-id="s2_core_ipc" data-composition-src="compositions/s2_core_ipc.html" data-start="22.86" data-duration="27.30" data-width="1920" data-height="1080" data-track-index="1" data-track-kind="graphics"></div>
      <div id="s3_r4_stress" class="scene-host" data-composition-id="s3_r4_stress" data-composition-src="compositions/s3_r4_stress.html" data-start="50.16" data-duration="32.31" data-width="1920" data-height="1080" data-track-index="1" data-track-kind="graphics"></div>
      <div id="s4_r5_fault" class="scene-host" data-composition-id="s4_r5_fault" data-composition-src="compositions/s4_r5_fault.html" data-start="82.47" data-duration="31.78" data-width="1920" data-height="1080" data-track-index="1" data-track-kind="graphics"></div>
      <div id="s5_proof_parity" class="scene-host" data-composition-id="s5_proof_parity" data-composition-src="compositions/s5_proof_parity.html" data-start="114.25" data-duration="34.59" data-width="1920" data-height="1080" data-track-index="1" data-track-kind="graphics"></div>
      <div id="s6_closing_endcard" class="scene-host" data-composition-id="s6_closing_endcard" data-composition-src="compositions/s6_closing_endcard.html" data-start="148.84" data-duration="16.16" data-width="1920" data-height="1080" data-track-index="1" data-track-kind="graphics"></div>

      <!-- TRACK 2: Full-Res 1080x1080 Synced Presenter PiP Clips (Beats 01-02 & Beat 11 ONLY) -->
      <div id="pip-stage-intro" class="pip-frame" data-layout-ignore>
        <video id="pip-intro" class="clip pip-video" src="assets/media/pip_intro_fullres.mp4" poster="assets/media/pip_intro_poster.jpg" muted playsinline data-start="0" data-duration="22.86" data-track-index="2"></video>
      </div>
      <div id="pip-stage-closing" class="pip-frame pip-hidden" data-layout-ignore>
        <video id="pip-closing" class="clip pip-video" src="assets/media/pip_closing_fullres.mp4" poster="assets/media/pip_closing_poster.jpg" muted playsinline data-start="148.84" data-duration="8.86" data-track-index="2"></video>
      </div>

      <!-- TRACK 3: Verbatim Burned-In Captions (Mona Sans 500, matches qnx-rov-demo-v1.srt) -->
      <div id="captions" class="caption-host" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="165" data-width="1920" data-height="1080" data-track-index="3" data-track-kind="captions"></div>
    </div>

    <script>
      document.documentElement.classList.add("js");
      const tl = gsap.timeline({{ paused: true }});
      tl.fromTo("#pip-stage-intro", {{ opacity: 1, y: 0 }}, {{ opacity: 0, y: 8, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 22.56);
      tl.fromTo("#pip-stage-closing", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.40, ease: "power3.out" }}, 148.84);
      tl.fromTo("#pip-stage-closing", {{ opacity: 1, y: 0 }}, {{ opacity: 0, y: 8, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 157.40);
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""


def main() -> int:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    with open(CAPTIONS_JSON, "r", encoding="utf-8") as f:
        cues = json.load(f)

    os.makedirs(COMP_DIR, exist_ok=True)
    files = {
        os.path.join(COMP_DIR, "s1_intro.html"): build_s1_intro(),
        os.path.join(COMP_DIR, "s2_core_ipc.html"): build_s2_core_ipc(),
        os.path.join(COMP_DIR, "s3_r4_stress.html"): build_s3_r4_stress(data["r4"]),
        os.path.join(COMP_DIR, "s4_r5_fault.html"): build_s4_r5_fault(data["demo_c"]),
        os.path.join(COMP_DIR, "s5_proof_parity.html"): build_s5_proof_parity(data["closed_loop"], data["math_and_parity"]),
        os.path.join(COMP_DIR, "s6_closing_endcard.html"): build_s6_closing_endcard(),
        os.path.join(COMP_DIR, "captions.html"): build_captions_comp(cues),
        INDEX_PATH: build_index_html(),
    }
    for path, content in files.items():
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        print(f"Wrote {os.path.relpath(path, VIDEO_DIR):36s} ({len(content):6d} B)")

    print(f"Midnight v2 generated cleanly (preserved qnx-rov-demo-v1.srt with {len(cues)} cues).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
