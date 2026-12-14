#!/usr/bin/env python3
"""
Phase 3 — Motion Design Generator for the QNX 8.0 6-DoF ROV Hackathon Demo.

Generates modular, offline-ready HyperFrames sub-compositions under video/compositions/,
root video/index.html, synchronized burned-in captions (video/compositions/captions.html),
video/data/captions.json, and verbatim matching video/qnx-rov-demo-v1.srt.

All technical numbers and curves are pulled verbatim from video/data/verified_telemetry.json
and video/data/timeline_spec.json (Zero-Leak compliant; no local absolute paths).
"""

import html
import json
import math
import os

VIDEO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH = os.path.join(VIDEO_DIR, "data", "verified_telemetry.json")
SPEC_PATH = os.path.join(VIDEO_DIR, "data", "timeline_spec.json")
COMP_DIR = os.path.join(VIDEO_DIR, "compositions")
CAPTIONS_JSON = os.path.join(VIDEO_DIR, "data", "captions.json")
SRT_PATH = os.path.join(VIDEO_DIR, "qnx-rov-demo-v1.srt")
INDEX_PATH = os.path.join(VIDEO_DIR, "index.html")


# ---------------------------------------------------------------------------
# 1. Word-Timestamp-Synced Verbatim Captions (42 cues, 100% clean narration)
#    Rules: <= 42 chars/line, max 2 lines, >= 2 words/line (no orphans),
#           hold >= 1.0 s, 0 Take-1/flub remnants, verbatim technical terms.
# ---------------------------------------------------------------------------
CAPTIONS = [
    # Scene 1 (0.00 -> 22.86)
    (0.40, 2.74, ["Autonomous underwater ROVs face", "ocean current pulses,"]),
    (2.74, 4.65, ["thruster failures, and software faults."]),
    (4.65, 9.65, ["In a monolithic controller, one crashed", "estimator takes down the whole vehicle."]),
    (9.65, 15.05, ["We built a zero-heap C11", "6-DoF ROV flight-control stack"]),
    (15.05, 19.43, ["split into five isolated", "QNX 8.0 microkernel processes"]),
    (19.43, 22.86, ["communicating over native", "MsgSend and MsgReply IPC."]),
    # Scene 2 (22.86 -> 50.16)
    (22.95, 25.05, ["All flight math—quaternion control,"]),
    (25.05, 30.02, ["a bounded active-set QP thruster", "allocator, and a 3D Disturbance Observer—"]),
    (30.02, 35.02, ["is pure zero-heap C11 compiled cleanly", "with QNX SDP 8.0 qcc."]),
    (35.02, 39.20, ["Each node registers a QNX channel", "via name_attach,"]),
    (39.20, 43.00, ["exchanging fixed-size structs", "above _IO_MAX,"]),
    (43.00, 47.70, ["paced by a 200 Hz", "timer_create pulse loop"]),
    (47.70, 50.10, ["with ClockCycles() instrumentation."]),
    # Scene 3 (50.16 -> 82.47)
    (50.25, 52.00, ["First, real-time scheduling", "under heavy load."]),
    (52.00, 57.02, ["With 20 CPU-bound background processes", "fighting for CPU at 200 Hz,"]),
    (57.02, 60.10, ["default priority misses", "every single deadline—"]),
    (60.10, 64.02, ["3,000 out of 3,000—with", "52 millisecond IPC round-trips."]),
    (64.02, 69.40, ["Turning on QNX SCHED_FIFO priority"]),
    (69.40, 71.60, ["drops deadline misses to", "zero out of 3,000,"]),
    (71.60, 74.02, ["with 16 microsecond median", "3-hop IPC latency."]),
    (74.02, 78.00, ["Note that all timing numbers are", "measured on QEMU emulation"]),
    (78.00, 82.35, ["and explicitly labeled as emulated,", "not bare-metal."]),
    # Scene 4 (82.47 -> 114.25)
    (82.55, 84.10, ["Second, microkernel fault isolation."]),
    (84.10, 88.95, ["At three seconds—right in the middle", "of an ocean-current pulse—"]),
    (88.95, 91.85, ["the supervisor sends SIGKILL", "to dob_node."]),
    (91.85, 96.20, ["Because each node lives in", "its own address space,"]),
    (96.20, 99.40, ["plant_sim, ctrl_node, and alloc_node"]),
    (99.40, 102.35, ["keep running with zero crashes", "and zero deadline misses."]),
    (102.35, 105.45, ["plant_sim enters a safe fallback", "for five ticks,"]),
    (105.45, 111.35, ["our general waitpid watchdog respawns", "dob_node in 7 milliseconds,"]),
    (111.35, 114.20, ["and IPC automatically reconnects."]),
    # Scene 5 (114.25 -> 148.84)
    (114.30, 118.60, ["For closed-loop verification across", "100 paired Monte Carlo seeds,"]),
    (118.60, 124.10, ["our QP allocator and Disturbance", "Observer beat naive clipping"]),
    (124.10, 127.78, ["in 99 out of 100 current-pulse runs,"]),
    (127.78, 133.78, ["and keep zero attitude error even", "when thruster T0 dies mid-flight."]),
    (133.78, 137.78, ["Against SciPy's BVLS solver", "over 10,000 cases,"]),
    (137.78, 142.60, ["the objective gap is 5.6 times", "10 to the minus 9—"]),
    (142.60, 148.75, ["and our 4-process QNX build matches the", "single-process host to 8 decimal places."]),
    # Scene 6 (148.84 -> 161.22; End Card 161.22 -> 165.00 silent)
    (148.90, 152.95, ["Everything—including our V&V40-adapted", "verification suite,"]),
    (152.95, 157.08, ["Google Colab notebook, and", "step-by-step QNX 8.0 Codelab—"]),
    (157.08, 159.24, ["is open-source and reproducible."]),
    (159.24, 161.05, ["Thank you for watching!"]),
]


def fmt_srt_time(sec: float) -> str:
    ms = int(round(sec * 1000))
    hh = ms // 3600000
    ms %= 3600000
    mm = ms // 60000
    ms %= 60000
    ss = ms // 1000
    ms %= 1000
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def validate_captions() -> list[dict]:
    out = []
    prev_end = 0.0
    for idx, (s, e, lines) in enumerate(CAPTIONS, 1):
        dur = e - s
        assert dur >= 1.0, f"Cue {idx} duration too short: {dur:.2f}s"
        assert s >= prev_end - 1e-6, f"Cue {idx} overlaps previous ({s} < {prev_end})"
        assert 1 <= len(lines) <= 2, f"Cue {idx} must have 1-2 lines"
        for ln in lines:
            assert len(ln) <= 42, f"Cue {idx} line > 42 chars ({len(ln)}): {ln}"
            assert len(ln.split()) >= 2, f"Cue {idx} orphan single word: {ln}"
        out.append({"id": idx, "start": round(s, 3), "end": round(e, 3), "lines": lines})
        prev_end = e
    return out


# ---------------------------------------------------------------------------
# 2. Shared Local OFL @font-face & Deep-Sea Real-Time Telemetry Dark CSS
#    Golden Ratio Typography Scale (phi = 1.618, sqrt(phi) = 1.272, base 23 px):
#      Hero KPI: 68-72 px | H1: 46 px | Captions: 35 px | Card/Chart Title: 28-30 px
#      Body & Code/Terminal: 22-24 px (lh 1.55-1.65) | Meta/Badge/Ticks/Disc: 18-20 px
#    Strict 5% safe margins (96 px L/R, 54 px T/B).
# ---------------------------------------------------------------------------
FONT_CSS = """
  @font-face {
    font-family: "Space Grotesk";
    src: url("assets/fonts/SpaceGrotesk-SemiBold.woff2") format("woff2");
    font-weight: 600;
  }
  @font-face {
    font-family: "Space Grotesk";
    src: url("assets/fonts/SpaceGrotesk-Bold.woff2") format("woff2");
    font-weight: 700;
  }
  @font-face {
    font-family: "Inter";
    src: url("assets/fonts/Inter-Regular.woff2") format("woff2");
    font-weight: 400;
  }
  @font-face {
    font-family: "Inter";
    src: url("assets/fonts/Inter-Medium.woff2") format("woff2");
    font-weight: 500;
  }
  @font-face {
    font-family: "Inter";
    src: url("assets/fonts/Inter-SemiBold.woff2") format("woff2");
    font-weight: 600;
  }
  @font-face {
    font-family: "Inter";
    src: url("assets/fonts/Inter-Bold.woff2") format("woff2");
    font-weight: 700;
  }
  @font-face {
    font-family: "JetBrains Mono";
    src: url("assets/fonts/JetBrainsMono-Regular.woff2") format("woff2");
    font-weight: 400;
  }
  @font-face {
    font-family: "JetBrains Mono";
    src: url("assets/fonts/JetBrainsMono-Medium.woff2") format("woff2");
    font-weight: 500;
  }
  @font-face {
    font-family: "JetBrains Mono";
    src: url("assets/fonts/JetBrainsMono-Bold.woff2") format("woff2");
    font-weight: 700;
  }
"""

COMMON_SCENE_CSS = FONT_CSS + """
  * { margin: 0; padding: 0; box-sizing: border-box; }
  #root {
    position: absolute;
    inset: 0;
    overflow: hidden;
    color: #F1F5F9;
    font-family: "Inter", sans-serif;
  }
  .scene-surface {
    position: absolute;
    inset: 0;
    background:
      radial-gradient(ellipse 85% 65% at 15% 8%, rgba(34, 211, 238, 0.085), transparent 60%),
      radial-gradient(ellipse 75% 60% at 88% 92%, rgba(16, 185, 129, 0.065), transparent 60%),
      linear-gradient(180deg, #050B14 0%, #07101E 100%);
  }
  .scene-grid {
    position: absolute;
    inset: 0;
    opacity: 0.035;
    background-image:
      linear-gradient(rgba(125, 211, 252, 1) 1px, transparent 1px),
      linear-gradient(90deg, rgba(125, 211, 252, 1) 1px, transparent 1px);
    background-size: 64px 64px;
    pointer-events: none;
  }
  .wipe-line {
    position: absolute;
    top: 0;
    bottom: 0;
    left: 0;
    width: 4px;
    background: linear-gradient(180deg, transparent 0%, #22D3EE 25%, #67E8F9 50%, #10B981 75%, transparent 100%);
    box-shadow: 0 0 28px rgba(34, 211, 238, 0.75);
    pointer-events: none;
    z-index: 40;
  }
  /* Beat layer strictly inside 5% safe zone (96px L/R, 54px T, 184px B caption reserve) */
  .beat-layer {
    position: absolute;
    inset: 0;
    padding: 54px 96px 184px 96px;
    display: flex;
    flex-direction: column;
  }
  .beat-hidden {
    opacity: 0;
  }
  .top-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    height: 36px;
    margin-bottom: 14px;
  }
  .kicker {
    display: flex;
    align-items: center;
    gap: 10px;
    font-family: "JetBrains Mono", monospace;
    font-size: 19px;
    font-weight: 700;
    letter-spacing: 0.10em;
    color: #94A3B8;
  }
  .kicker-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: #22D3EE;
    box-shadow: 0 0 12px rgba(34, 211, 238, 0.85);
    flex-shrink: 0;
  }
  .badge-pill {
    font-family: "JetBrains Mono", monospace;
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 0.09em;
    padding: 5px 16px;
    border-radius: 999px;
    border: 1.5px solid rgba(34, 211, 238, 0.42);
    background: rgba(34, 211, 238, 0.11);
    color: #67E8F9;
    white-space: nowrap;
  }
  .badge-teal {
    border-color: rgba(16, 185, 129, 0.45);
    background: rgba(16, 185, 129, 0.13);
    color: #6EE7B7;
  }
  .badge-amber {
    border-color: rgba(245, 158, 11, 0.48);
    background: rgba(245, 158, 11, 0.13);
    color: #FCD34D;
  }
  .h1 {
    font-family: "Space Grotesk", sans-serif;
    font-size: 46px;
    font-weight: 700;
    line-height: 1.12;
    letter-spacing: -0.02em;
    color: #F1F5F9;
    margin-bottom: 24px;
    white-space: nowrap;
  }
  .txt-cyan { color: #22D3EE; }
  .txt-teal { color: #10B981; }
  .txt-amber { color: #F59E0B; }
  .txt-crimson { color: #F43F5E; }
  .txt-muted { color: #94A3B8; }
  .mono { font-family: "JetBrains Mono", monospace; }
  .tnum { font-variant-numeric: tabular-nums; }
  .body {
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 18px;
    min-height: 0;
  }
  .pip-clear {
    width: 1336px;
  }
  .panel {
    background: #0B1525;
    border: 1px solid rgba(125, 211, 252, 0.14);
    border-radius: 20px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.36);
  }
  .term-panel {
    background: #070E1A;
    border: 1px solid rgba(125, 211, 252, 0.22);
    border-radius: 20px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    height: auto;
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.46);
  }
  .term-head {
    background: #0F1D32;
    padding: 12px 22px;
    display: flex;
    align-items: center;
    gap: 10px;
    border-bottom: 1px solid rgba(125, 211, 252, 0.14);
    font-family: "JetBrains Mono", monospace;
    font-size: 19px;
    font-weight: 500;
    letter-spacing: 0.04em;
    color: #94A3B8;
  }
  .tdot { width: 11px; height: 11px; border-radius: 50%; flex-shrink: 0; }
  .tdot-r { background: #F43F5E; }
  .tdot-y { background: #F59E0B; }
  .tdot-g { background: #10B981; }
  .term-body {
    padding: 26px 32px;
    font-family: "JetBrains Mono", monospace;
    font-size: 23px;
    line-height: 1.55;
    color: #E2E8F0;
    display: flex;
    flex-direction: column;
    justify-content: flex-start;
    gap: 10px;
  }
  .t-line { white-space: pre; }
  .t-prompt { color: #22D3EE; font-weight: 700; }
  .t-dim { color: #94A3B8; }
  .t-ok { color: #10B981; font-weight: 700; }
  .t-hi { color: #67E8F9; font-weight: 700; }
  .t-warn { color: #FCD34D; font-weight: 700; }
  .t-err { color: #FB7185; font-weight: 700; }
  .t-kw { color: #38BDF8; font-weight: 700; }
  /* Subtle continuous telemetry progress strip along top safe rail */
  .progress-rail {
    position: absolute;
    top: 26px;
    left: 96px;
    width: 1728px;
    height: 3px;
    background: rgba(125, 211, 252, 0.12);
    border-radius: 2px;
    overflow: hidden;
    z-index: 30;
  }
  .progress-fill {
    height: 100%;
    width: 100%;
    background: linear-gradient(90deg, #22D3EE, #10B981);
    transform-origin: left center;
  }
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
    return pt_str, int(math.ceil(length)) + 20


# ---------------------------------------------------------------------------
# 3. Scene Builders (6 Modular HyperFrames Sub-Compositions)
# ---------------------------------------------------------------------------

def build_s1_intro() -> str:
    """Scene 1 (0.00 -> 22.86 s): Beat 01 Hook + Beat 02 5-Process Architecture (PiP ON)."""
    return f"""<template>
  <style>
    {COMMON_SCENE_CSS}
    .s1-b1-wrap {{
      width: 840px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }}
    .s1-haz-stack {{
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}
    .s1-haz-row {{
      display: grid;
      grid-template-columns: 42px 320px 1fr;
      align-items: center;
      gap: 18px;
      padding: 20px 28px;
      border-left: 3px solid #F59E0B;
    }}
    .s1-haz-row.s1-crit {{
      border-left-color: #F43F5E;
    }}
    .s1-haz-num {{
      font-family: "JetBrains Mono", monospace;
      font-size: 20px;
      font-weight: 700;
      letter-spacing: 0.08em;
      color: #FCD34D;
    }}
    .s1-haz-row.s1-crit .s1-haz-num {{ color: #FB7185; }}
    .s1-haz-name {{
      font-family: "Space Grotesk", sans-serif;
      font-size: 28px;
      font-weight: 700;
      color: #F1F5F9;
      white-space: nowrap;
    }}
    .s1-haz-sub {{
      font-size: 22px;
      line-height: 1.45;
      color: #CBD5E1;
      text-align: left;
      white-space: nowrap;
    }}
    .s1-crash {{
      margin-top: 6px;
      background: rgba(244, 63, 94, 0.10);
      border: 1px solid rgba(244, 63, 94, 0.44);
      border-radius: 18px;
      padding: 20px 28px;
      display: flex;
      align-items: center;
      justify-content: flex-start;
      gap: 22px;
    }}
    .s1-crash-tag {{
      font-family: "JetBrains Mono", monospace;
      font-size: 19px;
      font-weight: 700;
      letter-spacing: 0.08em;
      color: #FECDD3;
      background: rgba(244, 63, 94, 0.24);
      border: 1px solid rgba(244, 63, 94, 0.72);
      padding: 7px 16px;
      border-radius: 10px;
      white-space: nowrap;
    }}
    .s1-crash-msg {{
      font-family: "Space Grotesk", sans-serif;
      font-size: 27px;
      font-weight: 700;
      color: #FDA4AF;
      white-space: nowrap;
    }}
    .s1-arch-wrap {{
      width: 100%;
      height: auto;
      padding: 0;
    }}
  </style>

  <div id="root" data-composition-id="s1_intro" data-width="1920" data-height="1080">
    <div class="scene-surface" data-layout-ignore></div>
    <div class="scene-grid" data-layout-ignore></div>
    <div class="progress-rail" data-layout-ignore><div id="s1-prog" class="progress-fill"></div></div>

    <!-- BEAT 01: 0.00 -> 9.77 -->
    <div id="s1-beat01" class="beat-layer">
      <div class="top-bar">
        <div class="kicker"><span class="kicker-dot"></span>QNX 8.0 • 6-DOF ROV</div>
        <div class="badge-pill">01 • THE PROBLEM</div>
      </div>
      <div id="s1-b1-h1" class="h1">When One Crash <span class="txt-crimson">Sinks the Whole ROV</span></div>
      <div class="body pip-clear">
        <div class="s1-b1-wrap">
          <div class="s1-haz-stack">
            <div id="s1-h1" class="panel s1-haz-row">
              <span class="s1-haz-num">01</span>
              <span class="s1-haz-name">Ocean Current Pulses</span>
              <div class="s1-haz-sub">Nonlinear 3D surges</div>
            </div>
            <div id="s1-h2" class="panel s1-haz-row s1-crit">
              <span class="s1-haz-num">02</span>
              <span class="s1-haz-name">Thruster Failure</span>
              <div class="s1-haz-sub">Dead actuator mid-dive</div>
            </div>
            <div id="s1-h3" class="panel s1-haz-row s1-crit">
              <span class="s1-haz-num">03</span>
              <span class="s1-haz-name">Software Fault</span>
              <div class="s1-haz-sub">Crashed estimator loop</div>
            </div>
          </div>
          <div id="s1-crash" class="s1-crash">
            <div class="s1-crash-tag">Estimator CRASH</div>
            <div class="s1-crash-msg">Monolithic stack → Whole ROV fails</div>
          </div>
        </div>
      </div>
    </div>

    <!-- BEAT 02: 9.77 -> 22.86 -->
    <div id="s1-beat02" class="beat-layer beat-hidden">
      <div class="top-bar">
        <div class="kicker"><span class="kicker-dot"></span>QNX 8.0 • 6-DOF ROV</div>
        <div class="badge-pill badge-teal">ZERO-HEAP C11 • 5 PROCESSES</div>
      </div>
      <div id="s1-b2-h1" class="h1" data-hold>Isolated <span class="txt-cyan">QNX 8.0 Microkernel</span> Architecture</div>
      <div class="body pip-clear">
        <div class="s1-arch-wrap" data-layout-ignore>
          <svg viewBox="0 0 1296 588" width="1296" height="588" style="display:block;width:100%;height:auto;" aria-label="5-Process QNX Architecture">
            <defs>
              <marker id="s1ArrCyan" markerWidth="10" markerHeight="10" refX="8" refY="3.5" orient="auto">
                <path d="M0,0 L9,3.5 L0,7 Z" fill="#22D3EE" />
              </marker>
              <marker id="s1ArrTeal" markerWidth="10" markerHeight="10" refX="8" refY="3.5" orient="auto">
                <path d="M0,0 L9,3.5 L0,7 Z" fill="#10B981" />
              </marker>
              <marker id="s1ArrAmber" markerWidth="10" markerHeight="10" refX="8" refY="3.5" orient="auto">
                <path d="M0,0 L9,3.5 L0,7 Z" fill="#F59E0B" />
              </marker>
            </defs>

            <!-- Node 1: plant_sim -->
            <g id="s1-n-plant">
              <rect x="4" y="14" width="384" height="172" rx="18" fill="#0E1B2F" stroke="#22D3EE" stroke-width="2" />
              <text x="32" y="64" fill="#22D3EE" font-size="29" font-weight="700" font-family="JetBrains Mono">plant_sim</text>
              <text x="32" y="108" fill="#E2E8F0" font-size="23" font-family="Inter">6-DoF RK4 • 8 Thrusters</text>
              <text x="32" y="146" fill="#94A3B8" font-size="19" font-family="JetBrains Mono">200 Hz timer pulse</text>
            </g>

            <!-- Node 2: dob_node -->
            <g id="s1-n-dob">
              <rect x="528" y="14" width="364" height="172" rx="18" fill="#0B1525" stroke="#10B981" stroke-width="2" />
              <text x="556" y="64" fill="#6EE7B7" font-size="29" font-weight="700" font-family="JetBrains Mono">dob_node</text>
              <text x="556" y="108" fill="#E2E8F0" font-size="23" font-family="Inter">3D Disturbance Observer</text>
              <text x="556" y="146" fill="#94A3B8" font-size="19" font-family="JetBrains Mono">channel "rov_dob"</text>
            </g>

            <!-- Node 3: ctrl_node -->
            <g id="s1-n-ctrl">
              <rect x="4" y="396" width="384" height="172" rx="18" fill="#0B1525" stroke="rgba(34,211,238,0.72)" stroke-width="1.8" />
              <text x="32" y="446" fill="#67E8F9" font-size="29" font-weight="700" font-family="JetBrains Mono">ctrl_node</text>
              <text x="32" y="490" fill="#E2E8F0" font-size="23" font-family="Inter">Quaternion 6-DoF PD+FF</text>
              <text x="32" y="528" fill="#94A3B8" font-size="19" font-family="JetBrains Mono">channel "rov_ctrl"</text>
            </g>

            <!-- Node 4: alloc_node -->
            <g id="s1-n-alloc">
              <rect x="528" y="396" width="364" height="172" rx="18" fill="#0B1525" stroke="rgba(34,211,238,0.72)" stroke-width="1.8" />
              <text x="556" y="446" fill="#67E8F9" font-size="29" font-weight="700" font-family="JetBrains Mono">alloc_node</text>
              <text x="556" y="490" fill="#E2E8F0" font-size="23" font-family="Inter">Active-Set QP (6×8 B)</text>
              <text x="556" y="528" fill="#94A3B8" font-size="19" font-family="JetBrains Mono">channel "rov_alloc"</text>
            </g>

            <!-- Node 5: supervisor -->
            <g id="s1-n-sup">
              <rect x="954" y="14" width="338" height="226" rx="18" fill="rgba(245,158,11,0.09)" stroke="rgba(245,158,11,0.78)" stroke-width="2" />
              <text x="982" y="64" fill="#FCD34D" font-size="29" font-weight="700" font-family="JetBrains Mono">supervisor</text>
              <text x="982" y="110" fill="#E2E8F0" font-size="23" font-family="Inter">posix_spawn launcher</text>
              <text x="982" y="154" fill="#CBD5E1" font-size="20" font-family="JetBrains Mono">waitpid() watchdog</text>
              <text x="982" y="196" fill="#FDA4AF" font-size="20" font-family="JetBrains Mono">R4 stress • R5 SIGKILL</text>
            </g>

            <!-- Native QNX MsgSend / MsgReply IPC Paths -->
            <g id="s1-ipc-1">
              <line x1="388" y1="78" x2="516" y2="78" stroke="#22D3EE" stroke-width="3.2" marker-end="url(#s1ArrCyan)" />
              <line x1="528" y1="132" x2="400" y2="132" stroke="#10B981" stroke-width="3.2" marker-end="url(#s1ArrTeal)" />
              <text x="458" y="62" fill="#67E8F9" font-size="20" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">MsgSend</text>
              <text x="458" y="166" fill="#6EE7B7" font-size="20" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">f_ext</text>
            </g>
            <g id="s1-ipc-2">
              <line x1="160" y1="186" x2="160" y2="384" stroke="#22D3EE" stroke-width="3.2" marker-end="url(#s1ArrCyan)" />
              <text x="142" y="294" fill="#67E8F9" font-size="20" font-weight="700" font-family="JetBrains Mono" text-anchor="end">state</text>
              <line x1="388" y1="482" x2="516" y2="482" stroke="#22D3EE" stroke-width="3.2" marker-end="url(#s1ArrCyan)" />
              <text x="458" y="464" fill="#67E8F9" font-size="20" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">w_des</text>
            </g>
            <g id="s1-ipc-3">
              <path d="M 710 396 L 710 304 L 292 304 L 292 198" fill="none" stroke="#10B981" stroke-width="3.2" marker-end="url(#s1ArrTeal)" />
              <text x="506" y="286" fill="#6EE7B7" font-size="20" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">MsgReply u_cmd[8]</text>
              <line x1="954" y1="102" x2="904" y2="102" stroke="#F59E0B" stroke-width="2.8" stroke-dasharray="7 6" marker-end="url(#s1ArrAmber)" />
            </g>
          </svg>
        </div>
      </div>
    </div>
  </div>

  <script>
    const tl = gsap.timeline({{ paused: true }});
    // Continuous subtle progress scrub (0 -> 22.86 / 165)
    tl.fromTo("#s1-prog", {{ scaleX: 0 }}, {{ scaleX: 22.86 / 165, duration: 22.86, ease: "none" }}, 0);

    // Beat 01 immediate hook (Frame 0 already shows headline + top chrome + PiP — never blank!)
    tl.fromTo("#s1-h1", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.50, ease: "power3.out" }}, 0.70);
    tl.fromTo("#s1-h2", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.50, ease: "power3.out" }}, 2.40);
    tl.fromTo("#s1-h3", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.50, ease: "power3.out" }}, 3.55);
    tl.fromTo("#s1-crash", {{ opacity: 0, y: 22 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, 4.75);
    tl.fromTo("#s1-crash", {{ scale: 1.0 }}, {{ scale: 1.018, duration: 0.60, ease: "power2.inOut", immediateRender: false }}, 7.10);

    // Soft cross-dissolve (300 ms) Beat 01 -> Beat 02 at 9.55
    tl.fromTo("#s1-beat01", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 9.55);
    tl.fromTo("#s1-beat02", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 9.70);

    // Beat 02 evenly paced 5-process entrance + IPC flow (every ~1.5 s, zero dead stretches)
    tl.fromTo("#s1-b2-h1", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 9.85);
    tl.fromTo("#s1-n-plant", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 10.60);
    tl.fromTo("#s1-n-dob",   {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 12.10);
    tl.fromTo("#s1-n-ctrl",  {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 13.60);
    tl.fromTo("#s1-n-alloc", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 15.10);
    tl.fromTo("#s1-n-sup",   {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 16.60);
    tl.fromTo("#s1-ipc-1",   {{ opacity: 0 }}, {{ opacity: 1, duration: 0.50, ease: "power3.out" }}, 18.20);
    tl.fromTo("#s1-ipc-2",   {{ opacity: 0 }}, {{ opacity: 1, duration: 0.50, ease: "power3.out" }}, 19.60);
    tl.fromTo("#s1-ipc-3",   {{ opacity: 0 }}, {{ opacity: 1, duration: 0.55, ease: "power3.out" }}, 20.90);

    // Soft dissolve exit into Scene 2
    tl.fromTo("#s1-beat02", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 22.56);

    window.__timelines["s1_intro"] = tl;
  </script>
</template>
"""


def build_s2_core_ipc() -> str:
    """Scene 2 (22.86 -> 50.16, dur 27.30 s): Beat 03 Zero-Heap C11 & qcc + Beat 04 IPC & 200 Hz Loop."""
    return f"""<template>
  <style>
    {COMMON_SCENE_CSS}
    .s2-split-b3 {{
      display: grid;
      grid-template-columns: 580px 1fr;
      gap: 40px;
      align-items: center;
      height: auto;
    }}
    .s2-split-b4 {{
      display: grid;
      grid-template-columns: 1050px 1fr;
      gap: 40px;
      align-items: center;
      height: auto;
    }}
    .s2-col {{
      display: flex;
      flex-direction: column;
      gap: 16px;
      height: auto;
    }}
    .s2-mod {{
      padding: 20px 26px;
      border-left: 3px solid rgba(34, 211, 238, 0.85);
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 6px;
      height: auto;
    }}
    .s2-mod.s2-teal {{ border-left-color: rgba(16, 185, 129, 0.85); }}
    .s2-file {{
      font-family: "JetBrains Mono", monospace;
      font-size: 19px;
      font-weight: 700;
      letter-spacing: 0.04em;
      color: #67E8F9;
    }}
    .s2-mod.s2-teal .s2-file {{ color: #6EE7B7; }}
    .s2-mod-name {{
      font-family: "Space Grotesk", sans-serif;
      font-size: 28px;
      font-weight: 700;
      color: #F1F5F9;
      line-height: 1.2;
    }}
    .s2-mod-desc {{
      font-size: 22px;
      line-height: 1.45;
      color: #94A3B8;
    }}
    .s2-hl {{
      background: rgba(34, 211, 238, 0.10);
      border-left: 3px solid #22D3EE;
      border-radius: 10px;
      padding: 12px 18px;
      margin: 6px -14px;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .s2-step {{
      padding: 16px 22px;
      display: flex;
      align-items: center;
      gap: 18px;
      height: auto;
    }}
    .s2-num {{
      min-width: 46px;
      height: 46px;
      border-radius: 11px;
      background: rgba(34, 211, 238, 0.12);
      border: 1px solid rgba(34, 211, 238, 0.40);
      color: #22D3EE;
      font-family: "JetBrains Mono", monospace;
      font-size: 20px;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }}
    .s2-step-txt {{
      display: flex;
      flex-direction: column;
      gap: 3px;
    }}
    .s2-step-k {{
      font-family: "JetBrains Mono", monospace;
      font-size: 27px;
      font-weight: 700;
      color: #F1F5F9;
    }}
    .s2-step-v {{
      font-size: 22px;
      line-height: 1.4;
      color: #94A3B8;
    }}
  </style>

  <div id="root" data-composition-id="s2_core_ipc" data-width="1920" data-height="1080">
    <div class="scene-surface" data-layout-ignore></div>
    <div class="scene-grid" data-layout-ignore></div>
    <div class="progress-rail" data-layout-ignore><div id="s2-prog" class="progress-fill"></div></div>

    <!-- BEAT 03: local 0.00 -> 13.04 -->
    <div id="s2-beat03" class="beat-layer">
      <div class="top-bar">
        <div class="kicker"><span class="kicker-dot"></span>QNX 8.0 • 6-DOF ROV</div>
        <div class="badge-pill badge-teal">QNX SDP 8.0 • 0 WARNINGS</div>
      </div>
      <div id="s2-b3-h1" class="h1">Pure <span class="txt-cyan">Zero-Heap C11</span> Built with QNX <span class="mono">qcc</span></div>
      <div class="body">
        <div class="s2-split-b3">
          <div class="s2-col">
            <div id="s2-m1" class="panel s2-mod">
              <div class="s2-file">controller_6dof.c</div>
              <div class="s2-mod-name">Quaternion 6-DoF PD+FF</div>
              <div class="s2-mod-desc">Attitude + 3D position wrench law</div>
            </div>
            <div id="s2-m2" class="panel s2-mod s2-teal">
              <div class="s2-file">allocator_qp.c</div>
              <div class="s2-mod-name">Active-Set QP (6×8 B)</div>
              <div class="s2-mod-desc">Bounded thruster box constraints</div>
            </div>
            <div id="s2-m3" class="panel s2-mod">
              <div class="s2-file">dob.c</div>
              <div class="s2-mod-name">3D Disturbance Observer</div>
              <div class="s2-mod-desc">Static stack state • zero malloc()</div>
            </div>
          </div>
          <div id="s2-term3" class="term-panel">
            <div class="term-head">
              <span class="tdot tdot-r"></span><span class="tdot tdot-y"></span><span class="tdot tdot-g"></span>
              <span>qnx-sdp-8.0 • x86_64</span>
            </div>
            <div class="term-body">
              <div id="s2-t3-1" class="t-line"><span class="t-prompt">$</span> make -f Makefile.qnx all</div>
              <div id="s2-t3-2" class="t-line"><span class="t-dim">qcc -Vgcc_ntox86_64 -std=c11 -O2 \\</span></div>
              <div id="s2-t3-3" class="t-line"><span class="t-dim">  -Wall -Wextra -Werror -pedantic</span></div>
              <div id="s2-t3-4" class="t-line"><span class="t-ok">✓</span> <span class="t-hi">dob_node</span>     <span class="t-ok">✓</span> <span class="t-hi">ctrl_node</span></div>
              <div id="s2-t3-5" class="t-line"><span class="t-ok">✓</span> <span class="t-hi">alloc_node</span>   <span class="t-ok">✓</span> <span class="t-hi">plant_sim</span></div>
              <div id="s2-t3-6" class="t-line"><span class="t-ok">✓</span> <span class="t-hi">supervisor</span>   (5 ELFs)</div>
              <div id="s2-t3-7" class="t-line"><span class="t-ok">COMPLETE • 0 warn • 0 malloc()</span></div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- BEAT 04: local 13.04 -> 27.30 -->
    <div id="s2-beat04" class="beat-layer beat-hidden">
      <div class="top-bar">
        <div class="kicker"><span class="kicker-dot"></span>QNX 8.0 • 6-DOF ROV</div>
        <div class="badge-pill">IPC &gt; _IO_MAX • 200 HZ</div>
      </div>
      <div id="s2-b4-h1" class="h1">QNX IPC Above <span class="mono txt-cyan">_IO_MAX</span> &amp; 200 Hz Pulse Loop</div>
      <div class="body">
        <div class="s2-split-b4">
          <div id="s2-term4" class="term-panel">
            <div class="term-head">
              <span class="tdot tdot-r"></span><span class="tdot tdot-y"></span><span class="tdot tdot-g"></span>
              <span>include/ipc_protocol.h</span>
            </div>
            <div class="term-body">
              <div id="s2-c1" class="t-line"><span class="t-kw">#define</span> <span class="t-hi">ROV_SVC_DOB</span>   <span class="t-ok">"rov_dob"</span></div>
              <div id="s2-c2" class="t-line"><span class="t-kw">#define</span> <span class="t-hi">ROV_SVC_CTRL</span>  <span class="t-ok">"rov_ctrl"</span></div>
              <div id="s2-c3" class="t-line"><span class="t-kw">#define</span> <span class="t-hi">ROV_SVC_ALLOC</span> <span class="t-ok">"rov_alloc"</span></div>
              <div id="s2-c4" class="s2-hl">
                <div class="t-line"><span class="t-dim">// Strictly &gt; _IO_MAX (0x1FF)</span></div>
                <div class="t-line"><span class="t-kw">#define</span> <span class="t-hi">ROV_MSG_DOB_STEP</span>   <span class="t-warn">0x1001U</span></div>
                <div class="t-line"><span class="t-kw">#define</span> <span class="t-hi">ROV_MSG_CTRL_STEP</span>  <span class="t-warn">0x1003U</span></div>
                <div class="t-line"><span class="t-kw">#define</span> <span class="t-hi">ROV_MSG_ALLOC_STEP</span> <span class="t-warn">0x1004U</span></div>
              </div>
              <div id="s2-c5" class="t-line"><span class="t-kw">typedef struct</span> &#123;...&#125; <span class="t-hi">rov_ipc_dob_req_t</span>;</div>
            </div>
          </div>
          <div class="s2-col">
            <div id="s2-p1" class="panel s2-step">
              <div class="s2-num">01</div>
              <div class="s2-step-txt">
                <div class="s2-step-k">name_attach()</div>
                <div class="s2-step-v">Global QNX channels</div>
              </div>
            </div>
            <div id="s2-p2" class="panel s2-step">
              <div class="s2-num">02</div>
              <div class="s2-step-txt">
                <div class="s2-step-k">timer_create()</div>
                <div class="s2-step-v">200 Hz (5,000 µs) pulse</div>
              </div>
            </div>
            <div id="s2-p3" class="panel s2-step">
              <div class="s2-num">03</div>
              <div class="s2-step-txt">
                <div class="s2-step-k">MsgSend / Reply</div>
                <div class="s2-step-v">3-hop sync IPC</div>
              </div>
            </div>
            <div id="s2-p4" class="panel s2-step">
              <div class="s2-num">04</div>
              <div class="s2-step-txt">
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
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#s2-prog", {{ scaleX: 22.86 / 165 }}, {{ scaleX: 50.16 / 165, duration: 27.30, ease: "none" }}, 0);

    // Beat 03 (0.00 -> 13.04)
    tl.fromTo("#s2-beat03", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.30, ease: "power2.inOut" }}, 0);
    tl.fromTo("#s2-b3-h1", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 0.10);
    tl.fromTo("#s2-m1", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.50, ease: "power3.out" }}, 0.55);
    tl.fromTo("#s2-m2", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.50, ease: "power3.out" }}, 2.40);
    tl.fromTo("#s2-m3", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.50, ease: "power3.out" }}, 4.80);
    tl.fromTo("#s2-term3", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, 6.60);
    ["#s2-t3-1","#s2-t3-2","#s2-t3-3","#s2-t3-4","#s2-t3-5","#s2-t3-6","#s2-t3-7"].forEach((sel, idx) => {{
      tl.fromTo(sel, {{ opacity: 0, x: -12 }}, {{ opacity: 1, x: 0, duration: 0.35, ease: "power3.out" }}, 7.10 + idx * 0.52);
    }});

    // Soft cross-dissolve Beat 03 -> Beat 04 at 12.75
    tl.fromTo("#s2-beat03", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 12.75);
    tl.fromTo("#s2-beat04", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 12.90);

    // Beat 04 (13.04 -> 27.30)
    tl.fromTo("#s2-b4-h1", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 13.00);
    tl.fromTo("#s2-term4", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 13.20);
    tl.fromTo("#s2-p1", {{ opacity: 0, x: 24 }}, {{ opacity: 1, x: 0, duration: 0.50, ease: "power3.out" }}, 13.80);
    tl.fromTo("#s2-c4", {{ scale: 1.0, opacity: 0.85 }}, {{ scale: 1.02, opacity: 1, duration: 0.60, ease: "power2.inOut" }}, 16.50);
    tl.fromTo("#s2-c5", {{ opacity: 0.7 }}, {{ opacity: 1, duration: 0.50, ease: "power2.out" }}, 18.60);
    tl.fromTo("#s2-p2", {{ opacity: 0, x: 24 }}, {{ opacity: 1, x: 0, duration: 0.50, ease: "power3.out" }}, 20.10);
    tl.fromTo("#s2-p3", {{ opacity: 0, x: 24 }}, {{ opacity: 1, x: 0, duration: 0.50, ease: "power3.out" }}, 22.20);
    tl.fromTo("#s2-p4", {{ opacity: 0, x: 24 }}, {{ opacity: 1, x: 0, duration: 0.50, ease: "power3.out" }}, 24.40);

    window.__timelines["s2_core_ipc"] = tl;
  </script>
</template>
"""


def build_s3_r4_stress(r4: dict) -> str:
    """Scene 3 (50.16 -> 82.47, dur 32.31 s): Signature Wipe #1 + Beat 05 Default Prio + Beat 06 SCHED_FIFO Histogram."""
    # Build real R4 SVG histogram (1668x430 viewport — Golden Ratio 19-22 px labels)
    w, h = 1668, 430
    px0, py0, pw, ph = 92, 26, 1516, 336
    h_stress = r4["hist_fifo_stress_0_200us"]
    h_noload = r4["hist_fifo_noload_0_200us"]
    max_c = 1250.0
    n_bins = len(h_stress)
    bw = pw / n_bins

    grid = []
    for v in [0, 400, 800, 1200]:
        y = py0 + ph - (v / max_c) * ph
        grid.append(f'<line x1="{px0}" y1="{y:.1f}" x2="{px0+pw}" y2="{y:.1f}" stroke="rgba(148,163,184,0.16)" stroke-width="1.5"/>')
        grid.append(f'<text x="{px0-14}" y="{y+7:.1f}" fill="#94A3B8" font-size="19" font-family="JetBrains Mono" text-anchor="end">{v}</text>')
    for tick in [0, 50, 100, 150, 200]:
        x = px0 + (tick / 200.0) * pw
        grid.append(f'<text x="{x:.1f}" y="{py0+ph+34}" fill="#94A3B8" font-size="19" font-family="JetBrains Mono" text-anchor="middle">{tick} µs</text>')

    bars_nl = []
    bars_st = []
    for i, b in enumerate(h_noload):
        bh = (b["count"] / max_c) * ph
        if bh < 1.0:
            continue
        x = px0 + i * bw + 1
        y = py0 + ph - bh
        bars_nl.append(f'<rect class="s3-bar-nl" x="{x:.1f}" y="{y:.1f}" width="{bw-2:.1f}" height="{bh:.1f}" rx="3" fill="rgba(34,211,238,0.34)" stroke="rgba(34,211,238,0.68)" stroke-width="1"/>')
    for i, b in enumerate(h_stress):
        bh = (b["count"] / max_c) * ph
        if bh < 1.0:
            continue
        x = px0 + i * bw + 3
        y = py0 + ph - bh
        bars_st.append(f'<rect class="s3-bar-st" x="{x:.1f}" y="{y:.1f}" width="{max(3, bw-6):.1f}" height="{bh:.1f}" rx="3" fill="rgba(16,185,129,0.84)"/>')

    p50_x = px0 + (16.01 / 200.0) * pw
    p99_x = px0 + (53.64 / 200.0) * pw

    hist_svg = f"""
    <svg viewBox="0 0 {w} {h}" width="100%" height="100%" aria-label="R4 IPC RTT Histogram">
      {''.join(grid)}
      <g id="s3-bars-nl">{''.join(bars_nl)}</g>
      <g id="s3-bars-st">{''.join(bars_st)}</g>
      <g id="s3-hist-ann">
        <line x1="{p50_x:.1f}" y1="{py0}" x2="{p50_x:.1f}" y2="{py0+ph}" stroke="#10B981" stroke-width="3" stroke-dasharray="7 5"/>
        <line x1="{p50_x:.1f}" y1="{py0+30}" x2="{p50_x+44:.1f}" y2="{py0+30}" stroke="#10B981" stroke-width="2"/>
        <rect x="{p50_x+44:.1f}" y="{py0+8}" width="376" height="44" rx="10" fill="rgba(16,185,129,0.18)" stroke="#10B981" stroke-width="1.5"/>
        <text x="{p50_x+60:.1f}" y="{py0+37}" fill="#6EE7B7" font-size="22" font-weight="700" font-family="JetBrains Mono">p50 = 16.01 µs (Stress)</text>
        <line x1="{p99_x:.1f}" y1="{py0+66}" x2="{p99_x:.1f}" y2="{py0+ph}" stroke="#22D3EE" stroke-width="2.5" stroke-dasharray="6 5"/>
        <text x="{p99_x+14:.1f}" y="{py0+96}" fill="#67E8F9" font-size="22" font-weight="700" font-family="JetBrains Mono">p99 = 53.64 µs</text>
      </g>
      <g transform="translate({px0+pw-510},{py0+12})">
        <rect x="0" y="4" width="18" height="18" rx="4" fill="rgba(16,185,129,0.88)"/>
        <text x="28" y="20" fill="#E2E8F0" font-size="20" font-weight="600" font-family="Inter">20-CPU Stress FIFO</text>
        <rect x="278" y="4" width="18" height="18" rx="4" fill="rgba(34,211,238,0.45)" stroke="#22D3EE" stroke-width="1.5"/>
        <text x="306" y="20" fill="#CBD5E1" font-size="20" font-family="Inter">No-Load FIFO</text>
      </g>
    </svg>"""

    return f"""<template>
  <style>
    {COMMON_SCENE_CSS}
    .s3-wipe-host {{
      position: absolute;
      inset: 0;
    }}
    .s3-split {{
      display: grid;
      grid-template-columns: 1060px 1fr;
      gap: 40px;
      align-items: center;
      height: auto;
    }}
    .s3-kpi-col {{
      display: flex;
      flex-direction: column;
      gap: 20px;
      height: auto;
    }}
    .s3-kpi {{
      border-radius: 20px;
      background: rgba(244, 63, 94, 0.09);
      border: 1.5px solid rgba(244, 63, 94, 0.44);
      padding: 24px 30px;
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 6px;
      height: auto;
    }}
    .s3-kpi-k {{
      font-family: "JetBrains Mono", monospace;
      font-size: 19px;
      font-weight: 700;
      letter-spacing: 0.09em;
      color: #FDA4AF;
    }}
    .s3-kpi-v {{
      font-family: "Space Grotesk", sans-serif;
      font-size: 66px;
      font-weight: 700;
      line-height: 1.06;
      color: #F43F5E;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }}
    .s3-kpi-s {{
      font-size: 22px;
      line-height: 1.45;
      color: #CBD5E1;
    }}
    .s3-b6-wrap {{
      display: flex;
      flex-direction: column;
      gap: 18px;
      height: 100%;
    }}
    .s3-ab {{
      display: grid;
      grid-template-columns: 1fr auto 1.15fr;
      gap: 20px;
      align-items: center;
    }}
    .s3-pill {{
      border-radius: 18px;
      padding: 15px 28px;
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 16px;
      font-size: 23px;
    }}
    .s3-pill .mono {{
      font-size: 20px;
      letter-spacing: 0.05em;
    }}
    .s3-bad {{
      background: rgba(244, 63, 94, 0.11);
      border: 1.5px solid rgba(244, 63, 94, 0.48);
      color: #FDA4AF;
    }}
    .s3-good {{
      background: rgba(16, 185, 129, 0.13);
      border: 2px solid rgba(16, 185, 129, 0.56);
      color: #6EE7B7;
    }}
    .s3-pill strong {{
      font-family: "Space Grotesk", sans-serif;
      font-size: 38px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }}
    .s3-arrow {{
      font-size: 34px;
      font-weight: 700;
      color: #22D3EE;
    }}
    .s3-chart {{
      flex: 1;
      padding: 18px 24px;
      min-height: 0;
      border: 1.5px solid rgba(125, 211, 252, 0.18);
      border-radius: 22px;
    }}
    .s3-disc {{
      background: rgba(245, 158, 11, 0.11);
      border: 1.5px solid rgba(245, 158, 11, 0.48);
      border-radius: 14px;
      padding: 12px 22px;
      font-size: 20px;
      font-weight: 600;
      color: #FEF3C7;
      display: flex;
      align-items: center;
      gap: 14px;
    }}
    .s3-disc-b {{
      min-width: 30px;
      height: 30px;
      border-radius: 50%;
      background: #F59E0B;
      color: #050B14;
      font-weight: 800;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 18px;
      flex-shrink: 0;
    }}
    .s3-bar-nl, .s3-bar-st {{
      transform-box: fill-box;
      transform-origin: bottom center;
    }}
  </style>

  <div id="root" data-composition-id="s3_r4_stress" data-width="1920" data-height="1080">
    <div id="s3-wipe" class="s3-wipe-host">
      <div class="scene-surface" data-layout-ignore></div>
      <div class="scene-grid" data-layout-ignore></div>
      <div class="progress-rail" data-layout-ignore><div id="s3-prog" class="progress-fill"></div></div>

      <!-- BEAT 05: local 0.00 -> 14.50 -->
      <div id="s3-beat05" class="beat-layer">
        <div class="top-bar">
          <div class="kicker"><span class="kicker-dot"></span>QNX 8.0 • 6-DOF ROV</div>
          <div class="badge-pill badge-amber">VERIFIED QEMU • EMULATED</div>
        </div>
        <div id="s3-b5-h1" class="h1">Demo 1 (R4): 20 CPU Stressors — <span class="txt-crimson">Default Prio</span></div>
        <div class="body">
          <div class="s3-split">
            <div id="s3-term5" class="term-panel">
              <div class="term-head">
                <span class="tdot tdot-r"></span><span class="tdot tdot-y"></span><span class="tdot tdot-g"></span>
                <span>qnxuser@qnx • QEMU KVM</span>
              </div>
              <div class="term-body">
                <div id="s3-l1" class="t-line"><span class="t-prompt">$</span> supervisor --rate-hz 200 \\</div>
                <div id="s3-l2" class="t-line">  --steps 3000 <span class="t-err">--prio 0 --stress 20</span></div>
                <div id="s3-l3" class="t-line"><span class="t-dim">=== QNX 8.0 Report (emulated) ===</span></div>
                <div id="s3-l4" class="t-line">deadline_misses = <span class="t-err">3000 / 3000</span></div>
                <div id="s3-l5" class="t-line">ipc_rtt p50     = <span class="t-err">52,034.21 µs</span></div>
                <div id="s3-l6" class="t-line">ipc_rtt max     = <span class="t-err">87,945.12 µs</span></div>
                <div id="s3-l7" class="t-line">wake_drift max  = <span class="t-err">145.7 s</span></div>
              </div>
            </div>
            <div class="s3-kpi-col">
              <div id="s3-k1" class="s3-kpi">
                <div class="s3-kpi-k">DEADLINE MISSES (200 HZ)</div>
                <div id="s3-miss-num" class="s3-kpi-v">3,000 / 3,000</div>
                <div class="s3-kpi-s">100% of 5,000 µs periods</div>
              </div>
              <div id="s3-k2" class="s3-kpi">
                <div class="s3-kpi-k">MEDIAN 3-HOP IPC RTT</div>
                <div id="s3-rtt-num" class="s3-kpi-v">52.0 ms</div>
                <div class="s3-kpi-s">max 87.9 ms (emulated)</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- BEAT 06: local 14.50 -> 32.31 -->
      <div id="s3-beat06" class="beat-layer beat-hidden">
        <div class="top-bar">
          <div class="kicker"><span class="kicker-dot"></span>QNX 8.0 • 6-DOF ROV</div>
          <div class="badge-pill badge-amber">VERIFIED QEMU • EMULATED</div>
        </div>
        <div id="s3-b6-h1" class="h1">QNX <span class="txt-cyan">SCHED_FIFO (prio=20)</span> → Zero Misses</div>
        <div class="body">
          <div class="s3-b6-wrap">
            <div id="s3-ab" class="s3-ab">
              <div id="s3-pill-bad" class="s3-pill s3-bad"><span class="mono">prio=0</span><strong>3,000/3,000</strong><span class="mono">52.0 ms</span></div>
              <div class="s3-arrow">→</div>
              <div id="s3-pill-good" class="s3-pill s3-good"><span class="mono">FIFO 20</span><strong>0/3,000</strong><span class="mono">16.01 µs</span></div>
            </div>
            <div id="s3-chart-box" class="panel s3-chart" data-layout-ignore>{hist_svg}</div>
            <div id="s3-disc" class="s3-disc" data-hold>
              <span class="s3-disc-b">!</span>
              <span>QEMU x86_64 KVM — Emulated timing, not bare-metal QNX.</span>
            </div>
          </div>
        </div>
      </div>
    </div>
    <div id="s3-wipe-line" class="wipe-line" data-layout-ignore></div>
  </div>

  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#s3-prog", {{ scaleX: 50.16 / 165 }}, {{ scaleX: 82.47 / 165, duration: 32.31, ease: "none" }}, 0);

    // Signature Section Wipe #1 (700 ms)
    tl.fromTo("#s3-wipe", {{ clipPath: "inset(0 100% 0 0)" }}, {{ clipPath: "inset(0 0% 0 0)", duration: 0.70, ease: "power2.inOut" }}, 0);
    tl.fromTo("#s3-wipe-line", {{ x: 0, opacity: 1 }}, {{ x: 1924, opacity: 0, duration: 0.72, ease: "power2.inOut" }}, 0);

    // Beat 05 (0.00 -> 14.50)
    tl.fromTo("#s3-b5-h1", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 0.35);
    tl.fromTo("#s3-term5", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 0.65);
    ["#s3-l1","#s3-l2","#s3-l3","#s3-l4","#s3-l5","#s3-l6","#s3-l7"].forEach((sel, idx) => {{
      tl.fromTo(sel, {{ opacity: 0, x: -12 }}, {{ opacity: 1, x: 0, duration: 0.35, ease: "power3.out" }}, 1.10 + idx * 0.55);
    }});

    tl.fromTo("#s3-k1", {{ opacity: 0, x: 24 }}, {{ opacity: 1, x: 0, duration: 0.55, ease: "power3.out" }}, 6.80);
    const missObj = {{ v: 0 }};
    const missEl = document.getElementById("s3-miss-num");
    tl.fromTo(missObj, {{ v: 0 }}, {{
      v: 3000,
      duration: 1.40,
      ease: "power3.out",
      onUpdate: () => {{ missEl.textContent = Math.round(missObj.v).toLocaleString("en-US") + " / 3,000"; }}
    }}, 8.20);

    tl.fromTo("#s3-k2", {{ opacity: 0, x: 24 }}, {{ opacity: 1, x: 0, duration: 0.55, ease: "power3.out" }}, 11.00);
    const rttObj = {{ v: 0 }};
    const rttEl = document.getElementById("s3-rtt-num");
    tl.fromTo(rttObj, {{ v: 0 }}, {{
      v: 52.0,
      duration: 1.10,
      ease: "power3.out",
      onUpdate: () => {{ rttEl.textContent = rttObj.v.toFixed(1) + " ms"; }}
    }}, 11.40);

    // Soft dissolve Beat 05 -> Beat 06 at 14.15
    tl.fromTo("#s3-beat05", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 14.15);
    tl.fromTo("#s3-beat06", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 14.30);

    // Beat 06 (14.50 -> 32.31) — paced cleanly across narration with zero dead stretch
    tl.fromTo("#s3-b6-h1", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 14.45);
    tl.fromTo("#s3-ab", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, 14.85);
    tl.fromTo("#s3-pill-good", {{ scale: 1.0 }}, {{ scale: 1.022, duration: 0.65, ease: "power2.inOut", immediateRender: false }}, 16.50);
    tl.fromTo("#s3-chart-box", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, 17.60);
    tl.fromTo(".s3-bar-nl", {{ scaleY: 0 }}, {{ scaleY: 1, duration: 0.75, stagger: 0.02, ease: "power3.out" }}, 18.20);
    tl.fromTo(".s3-bar-st", {{ scaleY: 0 }}, {{ scaleY: 1, duration: 0.80, stagger: 0.025, ease: "power3.out" }}, 19.40);
    tl.fromTo("#s3-hist-ann", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.55, ease: "power3.out" }}, 21.40);
    tl.fromTo("#s3-disc", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, 23.80);
    tl.fromTo("#s3-disc", {{ scale: 1.0 }}, {{ scale: 1.018, duration: 0.65, ease: "power2.inOut", immediateRender: false }}, 26.50);
    tl.fromTo("#s3-disc", {{ scale: 1.018 }}, {{ scale: 1.0, duration: 0.65, ease: "power2.inOut", immediateRender: false }}, 29.20);

    window.__timelines["s3_r4_stress"] = tl;
  </script>
</template>
"""


def build_s4_r5_fault(democ: dict) -> str:
    """Scene 4 (82.47 -> 114.25, dur 31.78 s): Signature Wipe #2 + Beat 07 SIGKILL + Beat 08 Real demo_c_fault.csv."""
    w, h = 1668, 424
    px0, py0, pw, ph = 112, 24, 1516, 330
    y_max = 5500.0
    pts, trace_len = svg_polyline_and_len(democ["step_total_envelope"], 0.0, 12.0, 0.0, y_max, px0, py0, pw, ph)
    y_dl = py0 + ph - (5000.0 / y_max) * ph
    x_kill = px0 + (3.0 / 12.0) * pw
    area_pts = f"{px0},{py0+ph} {pts} {px0+pw},{py0+ph}"

    grid = []
    for v in [0, 2500, 5000]:
        y = py0 + ph - (v / y_max) * ph
        grid.append(f'<line x1="{px0}" y1="{y:.1f}" x2="{px0+pw}" y2="{y:.1f}" stroke="rgba(148,163,184,0.16)" stroke-width="1.5"/>')
        grid.append(f'<text x="{px0-14}" y="{y+7:.1f}" fill="#94A3B8" font-size="19" font-family="JetBrains Mono" text-anchor="end">{v} µs</text>')
    for t in [0, 3, 6, 9, 12]:
        x = px0 + (t / 12.0) * pw
        col = "#FB7185" if t == 3 else "#94A3B8"
        grid.append(f'<text x="{x:.1f}" y="{py0+ph+34}" fill="{col}" font-size="19" font-family="JetBrains Mono" text-anchor="middle">{t}s</text>')

    trace_svg = f"""
    <svg viewBox="0 0 {w} {h}" width="100%" height="100%" aria-label="Demo C 2400-Step Latency Trace">
      <defs>
        <linearGradient id="s4AreaGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#22D3EE" stop-opacity="0.38"/>
          <stop offset="100%" stop-color="#22D3EE" stop-opacity="0.02"/>
        </linearGradient>
      </defs>
      {''.join(grid)}
      <line x1="{px0}" y1="{y_dl:.1f}" x2="{px0+pw}" y2="{y_dl:.1f}" stroke="#F43F5E" stroke-width="3" stroke-dasharray="10 7"/>
      <text x="{px0+pw-6}" y="{y_dl-10:.1f}" fill="#FDA4AF" font-size="20" font-weight="700" font-family="JetBrains Mono" text-anchor="end">5,000 µs Deadline (200 Hz) • 0 Misses</text>
      <polygon id="s4-area" points="{area_pts}" fill="url(#s4AreaGrad)"/>
      <polyline id="s4-trace" points="{pts}" fill="none" stroke="#22D3EE" stroke-width="3.5" stroke-dasharray="{trace_len}" stroke-dashoffset="{trace_len}"/>
      <g id="s4-kill-ann">
        <line x1="{x_kill:.1f}" y1="{py0}" x2="{x_kill:.1f}" y2="{py0+ph}" stroke="#F43F5E" stroke-width="3" stroke-dasharray="7 5"/>
        <rect x="{x_kill+16:.1f}" y="{py0+74}" width="348" height="76" rx="12" fill="rgba(244,63,94,0.16)" stroke="#F43F5E" stroke-width="1.5"/>
        <text x="{x_kill+32:.1f}" y="{py0+106}" fill="#FDA4AF" font-size="22" font-weight="700" font-family="JetBrains Mono">SIGKILL dob @ 3.0 s</text>
        <text x="{x_kill+32:.1f}" y="{py0+136}" fill="#E2E8F0" font-size="20" font-family="Inter">5 fallback ticks • 7.017 ms</text>
      </g>
      <g id="s4-max-ann">
        <rect x="{px0+pw-426}" y="{py0+84}" width="420" height="54" rx="12" fill="rgba(16,185,129,0.15)" stroke="#10B981" stroke-width="1.5"/>
        <text x="{px0+pw-216}" y="{py0+119}" fill="#6EE7B7" font-size="21" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">Max 674.00 µs (p50 26.19 µs)</text>
      </g>
    </svg>"""

    return f"""<template>
  <style>
    {COMMON_SCENE_CSS}
    .s4-wipe-host {{ position: absolute; inset: 0; }}
    .s4-split {{
      display: grid;
      grid-template-columns: 1040px 1fr;
      gap: 40px;
      align-items: center;
      height: auto;
    }}
    .s4-iso-col {{
      display: flex;
      flex-direction: column;
      gap: 14px;
      height: auto;
    }}
    .s4-node {{
      border-radius: 16px;
      padding: 16px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      height: auto;
    }}
    .s4-dead {{
      background: rgba(244, 63, 94, 0.11);
      border: 1.5px solid rgba(244, 63, 94, 0.72);
      padding: 18px 24px;
      flex-direction: column;
      align-items: stretch;
      justify-content: center;
      gap: 6px;
    }}
    .s4-dead-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}
    .s4-alive {{
      background: rgba(16, 185, 129, 0.08);
      border: 1px solid rgba(16, 185, 129, 0.38);
    }}
    .s4-n-name {{
      font-family: "JetBrains Mono", monospace;
      font-size: 27px;
      font-weight: 700;
      color: #F1F5F9;
    }}
    .s4-pill {{
      font-family: "JetBrains Mono", monospace;
      font-size: 18px;
      font-weight: 700;
      letter-spacing: 0.08em;
      padding: 5px 14px;
      border-radius: 999px;
      white-space: nowrap;
    }}
    .s4-pill-err {{ background: #F43F5E; color: #FFFFFF; }}
    .s4-pill-ok {{ background: rgba(16, 185, 129, 0.16); color: #6EE7B7; border: 1px solid rgba(16, 185, 129, 0.65); }}
    .s4-dead-sub {{
      font-size: 22px;
      line-height: 1.4;
      color: #FDA4AF;
    }}
    .s4-b8-wrap {{
      display: flex;
      flex-direction: column;
      gap: 18px;
      height: 100%;
    }}
    .s4-kpi4 {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 22px;
    }}
    .s4-mk {{
      background: #0B1525;
      border: 1.5px solid rgba(125, 211, 252, 0.22);
      border-radius: 18px;
      padding: 16px 24px;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .s4-mk-t {{ border-color: rgba(16, 185, 129, 0.48); }}
    .s4-mk-a {{ border-color: rgba(245, 158, 11, 0.48); }}
    .s4-mk-c {{ border-color: rgba(34, 211, 238, 0.48); }}
    .s4-mk span {{
      font-family: "JetBrains Mono", monospace;
      font-size: 18px;
      font-weight: 700;
      letter-spacing: 0.10em;
      color: #94A3B8;
    }}
    .s4-mk strong {{
      font-family: "Space Grotesk", sans-serif;
      font-size: 42px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      line-height: 1.1;
    }}
    .s4-chart {{
      flex: 1;
      padding: 16px 22px;
      min-height: 0;
    }}
    .s4-wd {{
      background: #0B1525;
      border: 1.5px solid rgba(125, 211, 252, 0.22);
      border-radius: 14px;
      padding: 13px 26px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-family: "JetBrains Mono", monospace;
      font-size: 20px;
      letter-spacing: 0.03em;
      color: #E2E8F0;
    }}
  </style>

  <div id="root" data-composition-id="s4_r5_fault" data-width="1920" data-height="1080">
    <div id="s4-wipe" class="s4-wipe-host">
      <div class="scene-surface" data-layout-ignore></div>
      <div class="scene-grid" data-layout-ignore></div>
      <div class="progress-rail" data-layout-ignore><div id="s4-prog" class="progress-fill"></div></div>

      <!-- BEAT 07: local 0.00 -> 14.68 -->
      <div id="s4-beat07" class="beat-layer">
        <div class="top-bar">
          <div class="kicker"><span class="kicker-dot"></span>QNX 8.0 • 6-DOF ROV</div>
          <div class="badge-pill badge-amber">VERIFIED QEMU • EMULATED</div>
        </div>
        <div id="s4-b7-h1" class="h1">Demo 2 (R5): Mid-Flight <span class="txt-crimson">SIGKILL</span> to <span class="mono">dob_node</span></div>
        <div class="body">
          <div class="s4-split">
            <div id="s4-term7" class="term-panel">
              <div class="term-head">
                <span class="tdot tdot-r"></span><span class="tdot tdot-y"></span><span class="tdot tdot-g"></span>
                <span>qnxuser@qnx • Demo C / R5</span>
              </div>
              <div class="term-body">
                <div id="s4-l1" class="t-line"><span class="t-prompt">$</span> supervisor --scenario demo_c \\</div>
                <div id="s4-l2" class="t-line">  --rate-hz 200 --steps 2400 \\</div>
                <div id="s4-l3" class="t-line">  <span class="t-err">--prio 20 --kill-target dob</span></div>
                <div id="s4-l4" class="t-line"><span class="t-warn">[2.0 s]</span> Current pulse [2–7 s]</div>
                <div id="s4-l5" class="t-line"><span class="t-err">[3.0 s] SIGKILL dob (1753117)</span></div>
                <div id="s4-l6" class="t-line"><span class="t-hi">[3.0 s]</span> ESRCH → safe fallback</div>
              </div>
            </div>
            <div class="s4-iso-col">
              <div id="s4-nd-dob" class="s4-node s4-dead">
                <div class="s4-dead-top">
                  <span class="s4-n-name">dob_node</span>
                  <span class="s4-pill s4-pill-err">SIGKILL 3.0s</span>
                </div>
                <div class="s4-dead-sub">PID 1753117 • Isolated MMU space</div>
              </div>
              <div id="s4-nd-plant" class="s4-node s4-alive">
                <span class="s4-n-name">plant_sim</span>
                <span class="s4-pill s4-pill-ok">ALIVE • 200 Hz</span>
              </div>
              <div id="s4-nd-ctrl" class="s4-node s4-alive">
                <span class="s4-n-name">ctrl_node</span>
                <span class="s4-pill s4-pill-ok">ALIVE • 6-DoF</span>
              </div>
              <div id="s4-nd-alloc" class="s4-node s4-alive">
                <span class="s4-n-name">alloc_node</span>
                <span class="s4-pill s4-pill-ok">ALIVE • QP</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- BEAT 08: local 14.68 -> 31.78 -->
      <div id="s4-beat08" class="beat-layer beat-hidden">
        <div class="top-bar">
          <div class="kicker"><span class="kicker-dot"></span>QNX 8.0 • 6-DOF ROV</div>
          <div class="badge-pill badge-amber">VERIFIED QEMU • EMULATED</div>
        </div>
        <div id="s4-b8-h1" class="h1"><span class="txt-teal">0 Crashes</span>, 5-Tick Fallback &amp; <span class="txt-cyan">7.0 ms</span> Respawn</div>
        <div class="body">
          <div class="s4-b8-wrap">
            <div class="s4-kpi4">
              <div id="s4-mk1" class="s4-mk s4-mk-t"><span>MISSES</span><strong class="txt-teal">0 / 2,400</strong></div>
              <div id="s4-mk2" class="s4-mk s4-mk-a"><span>FALLBACK</span><strong class="txt-amber">5 ticks</strong></div>
              <div id="s4-mk3" class="s4-mk s4-mk-c"><span>RESPAWN</span><strong id="s4-ms-num" class="txt-cyan">7.017 ms</strong></div>
              <div id="s4-mk4" class="s4-mk s4-mk-t"><span>IPC LINK</span><strong class="txt-teal">Auto (1)</strong></div>
            </div>
            <div id="s4-chart-box" class="panel s4-chart" data-layout-ignore>{trace_svg}</div>
            <div id="s4-wd" class="s4-wd">
              <span class="txt-cyan">R5 (emulated):</span>
              <span>dob <strong class="txt-cyan">7.017ms</strong></span>
              <span>alloc <strong class="txt-cyan">6.909ms</strong></span>
              <span>ctrl <strong class="txt-cyan">7.328ms</strong></span>
            </div>
          </div>
        </div>
      </div>
    </div>
    <div id="s4-wipe-line" class="wipe-line" data-layout-ignore></div>
  </div>

  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#s4-prog", {{ scaleX: 82.47 / 165 }}, {{ scaleX: 114.25 / 165, duration: 31.78, ease: "none" }}, 0);

    // Signature Section Wipe #2 (700 ms)
    tl.fromTo("#s4-wipe", {{ clipPath: "inset(0 100% 0 0)" }}, {{ clipPath: "inset(0 0% 0 0)", duration: 0.70, ease: "power2.inOut" }}, 0);
    tl.fromTo("#s4-wipe-line", {{ x: 0, opacity: 1 }}, {{ x: 1924, opacity: 0, duration: 0.72, ease: "power2.inOut" }}, 0);

    // Beat 07 (0.00 -> 14.68)
    tl.fromTo("#s4-b7-h1", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 0.35);
    tl.fromTo("#s4-term7", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 0.65);
    ["#s4-l1","#s4-l2","#s4-l3","#s4-l4","#s4-l5","#s4-l6"].forEach((sel, idx) => {{
      tl.fromTo(sel, {{ opacity: 0, x: -12 }}, {{ opacity: 1, x: 0, duration: 0.35, ease: "power3.out" }}, 1.15 + idx * 1.15);
    }});
    tl.fromTo("#s4-nd-dob",   {{ opacity: 0, x: 24 }}, {{ opacity: 1, x: 0, duration: 0.55, ease: "power3.out" }}, 6.40);
    tl.fromTo("#s4-nd-plant", {{ opacity: 0, x: 24 }}, {{ opacity: 1, x: 0, duration: 0.48, ease: "power3.out" }}, 9.80);
    tl.fromTo("#s4-nd-ctrl",  {{ opacity: 0, x: 24 }}, {{ opacity: 1, x: 0, duration: 0.48, ease: "power3.out" }}, 10.60);
    tl.fromTo("#s4-nd-alloc", {{ opacity: 0, x: 24 }}, {{ opacity: 1, x: 0, duration: 0.48, ease: "power3.out" }}, 11.40);

    // Soft cross-dissolve Beat 07 -> Beat 08 at 14.35
    tl.fromTo("#s4-beat07", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 14.35);
    tl.fromTo("#s4-beat08", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 14.50);

    // Beat 08 (14.68 -> 31.78)
    tl.fromTo("#s4-b8-h1", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 14.65);
    tl.fromTo(["#s4-mk1","#s4-mk2","#s4-mk3","#s4-mk4"],
      {{ opacity: 0, y: 18 }},
      {{ opacity: 1, y: 0, duration: 0.50, stagger: 0.12, ease: "power3.out" }}, 15.00);
    tl.fromTo("#s4-chart-box", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 16.00);
    tl.fromTo("#s4-trace", {{ strokeDashoffset: {trace_len} }}, {{ strokeDashoffset: 0, duration: 2.20, ease: "power2.inOut" }}, 16.60);
    tl.fromTo("#s4-area", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.90, ease: "power2.out" }}, 17.80);
    tl.fromTo("#s4-kill-ann", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.50, ease: "power3.out" }}, 19.60);
    tl.fromTo("#s4-max-ann", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.50, ease: "power3.out" }}, 22.00);

    const msObj = {{ v: 0 }};
    const msEl = document.getElementById("s4-ms-num");
    tl.fromTo(msObj, {{ v: 0 }}, {{
      v: 7.017,
      duration: 1.00,
      ease: "power3.out",
      onUpdate: () => {{ msEl.textContent = msObj.v.toFixed(3) + " ms"; }}
    }}, 25.00);
    tl.fromTo("#s4-wd", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, 26.80);

    window.__timelines["s4_r5_fault"] = tl;
  </script>
</template>
"""


def build_s5_proof_parity(cl: dict, mp: dict) -> str:
    """Scene 5 (114.25 -> 148.84, dur 34.59 s): Signature Wipe #3 + Beat 09 S2/S4 SVG Curves + Beat 10 M4 & R6."""
    # Demo A (S2) SVG — Golden Ratio 19-20 px axis & legend typography
    wa, ha = 796, 434
    pxa, pya, pwa, pha = 76, 22, 696, 354
    p_an, len_an = svg_polyline_and_len(cl["demo_a_err_naive"], 0.0, 12.0, 0.0, 2.4, pxa, pya, pwa, pha)
    p_aq, len_aq = svg_polyline_and_len(cl["demo_a_err_qp"], 0.0, 12.0, 0.0, 2.4, pxa, pya, pwa, pha)
    x_p0 = pxa + (2.0 / 12.0) * pwa
    x_p1 = pxa + (7.0 / 12.0) * pwa
    grid_a = []
    for v in [0.0, 1.2, 2.4]:
        y = pya + pha - (v / 2.4) * pha
        grid_a.append(f'<line x1="{pxa}" y1="{y:.1f}" x2="{pxa+pwa}" y2="{y:.1f}" stroke="rgba(148,163,184,0.16)" stroke-width="1.5"/>')
        grid_a.append(f'<text x="{pxa-12}" y="{y+7:.1f}" fill="#94A3B8" font-size="19" font-family="JetBrains Mono" text-anchor="end">{v:.1f}m</text>')
    for t in [0, 4, 8, 12]:
        x = pxa + (t / 12.0) * pwa
        grid_a.append(f'<text x="{x:.1f}" y="{pya+pha+34}" fill="#94A3B8" font-size="19" font-family="JetBrains Mono" text-anchor="middle">{t}s</text>')

    svg_a = f"""
    <svg viewBox="0 0 {wa} {ha}" width="100%" height="100%" aria-label="Demo A Position Error">
      {''.join(grid_a)}
      <rect x="{x_p0:.1f}" y="{pya}" width="{x_p1-x_p0:.1f}" height="{pha}" fill="rgba(245,158,11,0.12)"/>
      <text x="{(x_p0+x_p1)/2:.1f}" y="{pya+28}" fill="#FCD34D" font-size="20" font-weight="700" font-family="Inter" text-anchor="middle">Current [2–7 s]</text>
      <polyline id="s5-an" points="{p_an}" fill="none" stroke="#F59E0B" stroke-width="4" stroke-dasharray="10 7"/>
      <polyline id="s5-aq" points="{p_aq}" fill="none" stroke="#22D3EE" stroke-width="4.5" stroke-dasharray="{len_aq}" stroke-dashoffset="{len_aq}"/>
      <g transform="translate({pxa+pwa-280},{pya+44})">
        <rect x="0" y="0" width="272" height="74" rx="12" fill="rgba(5,11,20,0.88)" stroke="rgba(148,163,184,0.28)"/>
        <line x1="16" y1="25" x2="46" y2="25" stroke="#22D3EE" stroke-width="4.5"/>
        <text x="58" y="32" fill="#F1F5F9" font-size="20" font-weight="700" font-family="Inter">QP+DOB (0.779m)</text>
        <line x1="16" y1="54" x2="46" y2="54" stroke="#F59E0B" stroke-width="4" stroke-dasharray="7 5"/>
        <text x="58" y="61" fill="#CBD5E1" font-size="20" font-family="Inter">Naive (0.864m)</text>
      </g>
    </svg>"""

    # Demo B (S4) SVG
    wb, hb = 796, 434
    pxb, pyb, pwb, phb = 76, 22, 696, 354
    p_bn, len_bn = svg_polyline_and_len(cl["demo_b_att_naive"], 0.0, 12.0, 0.0, 0.70, pxb, pyb, pwb, phb)
    p_bq, len_bq = svg_polyline_and_len(cl["demo_b_att_qp"], 0.0, 12.0, 0.0, 0.70, pxb, pyb, pwb, phb)
    x_f = pxb + (4.0 / 12.0) * pwb
    grid_b = []
    for v in [0.0, 0.3, 0.6]:
        y = pyb + phb - (v / 0.70) * phb
        grid_b.append(f'<line x1="{pxb}" y1="{y:.1f}" x2="{pxb+pwb}" y2="{y:.1f}" stroke="rgba(148,163,184,0.16)" stroke-width="1.5"/>')
        grid_b.append(f'<text x="{pxb-12}" y="{y+7:.1f}" fill="#94A3B8" font-size="19" font-family="JetBrains Mono" text-anchor="end">{v:.1f}</text>')
    for t in [0, 4, 8, 12]:
        x = pxb + (t / 12.0) * pwb
        col = "#FB7185" if t == 4 else "#94A3B8"
        grid_b.append(f'<text x="{x:.1f}" y="{pyb+phb+34}" fill="{col}" font-size="19" font-family="JetBrains Mono" text-anchor="middle">{t}s</text>')

    svg_b = f"""
    <svg viewBox="0 0 {wb} {hb}" width="100%" height="100%" aria-label="Demo B Attitude Error">
      {''.join(grid_b)}
      <line x1="{x_f:.1f}" y1="{pyb}" x2="{x_f:.1f}" y2="{pyb+phb}" stroke="#F43F5E" stroke-width="3" stroke-dasharray="8 5"/>
      <text x="{x_f+12:.1f}" y="{pyb+28}" fill="#FDA4AF" font-size="20" font-weight="700" font-family="JetBrains Mono">T0 Dies @ 4.0 s</text>
      <polyline id="s5-bn" points="{p_bn}" fill="none" stroke="#F43F5E" stroke-width="4" stroke-dasharray="10 7"/>
      <polyline id="s5-bq" points="{p_bq}" fill="none" stroke="#10B981" stroke-width="4.5" stroke-dasharray="{len_bq}" stroke-dashoffset="{len_bq}"/>
      <g transform="translate({pxb+pwb-294},{pyb+44})">
        <rect x="0" y="0" width="286" height="74" rx="12" fill="rgba(5,11,20,0.88)" stroke="rgba(148,163,184,0.28)"/>
        <line x1="16" y1="25" x2="46" y2="25" stroke="#10B981" stroke-width="4.5"/>
        <text x="58" y="32" fill="#F1F5F9" font-size="20" font-weight="700" font-family="Inter">QP (0.0000 rad)</text>
        <line x1="16" y1="54" x2="46" y2="54" stroke="#F43F5E" stroke-width="4" stroke-dasharray="7 5"/>
        <text x="58" y="61" fill="#CBD5E1" font-size="20" font-family="Inter">Unaware (0.0997)</text>
      </g>
    </svg>"""

    parity_rows = "".join(
        f'<tr><td class="mono txt-cyan">{html.escape(s["id"])}</td><td class="mono">{html.escape(s["pos_rmse_m"])} m</td><td class="mono txt-teal"><strong>{html.escape(s["diff"])}</strong></td></tr>'
        for s in mp["r6_scenarios"]
    )

    return f"""<template>
  <style>
    {COMMON_SCENE_CSS}
    .s5-wipe-host {{ position: absolute; inset: 0; }}
    .s5-b9-wrap {{
      display: flex;
      flex-direction: column;
      gap: 16px;
      height: 100%;
    }}
    .s5-grid2 {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 36px;
      flex: 1;
      min-height: 0;
    }}
    .s5-pcard {{
      padding: 22px 28px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      min-height: 0;
    }}
    .s5-phead {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
    }}
    .s5-pk {{
      font-family: "Space Grotesk", sans-serif;
      font-size: 28px;
      font-weight: 700;
      color: #F1F5F9;
    }}
    .s5-pv {{
      font-family: "Space Grotesk", sans-serif;
      font-size: 40px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }}
    .s5-psvg {{ flex: 1; min-height: 0; }}
    .s5-sim-note {{
      background: rgba(245, 158, 11, 0.10);
      border: 1.5px solid rgba(245, 158, 11, 0.42);
      border-radius: 14px;
      padding: 11px 22px;
      font-size: 20px;
      font-weight: 500;
      color: #FEF3C7;
      text-align: center;
    }}
    .s5-b10-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 36px;
      align-items: stretch;
      height: auto;
    }}
    .s5-hero {{
      padding: 30px 36px;
      display: flex;
      flex-direction: column;
      justify-content: flex-start;
      gap: 14px;
      border-top: 4px solid #22D3EE;
      height: auto;
    }}
    .s5-hero.s5-ht {{ border-top-color: #10B981; }}
    .s5-hk {{
      font-family: "JetBrains Mono", monospace;
      font-size: 19px;
      font-weight: 700;
      letter-spacing: 0.09em;
      color: #67E8F9;
    }}
    .s5-hero.s5-ht .s5-hk {{ color: #6EE7B7; }}
    .s5-giant {{
      font-family: "Space Grotesk", sans-serif;
      font-size: 68px;
      font-weight: 700;
      letter-spacing: -0.03em;
      font-variant-numeric: tabular-nums;
      line-height: 1.06;
      margin-top: 4px;
    }}
    .s5-sub {{
      font-size: 24px;
      color: #E2E8F0;
      line-height: 1.45;
    }}
    .s5-box {{
      margin-top: auto;
      background: #112036;
      border: 1px solid rgba(125, 211, 252, 0.14);
      border-radius: 14px;
      padding: 18px 24px;
      display: flex;
      flex-direction: column;
      gap: 6px;
      font-size: 23px;
      line-height: 1.45;
    }}
    .s5-box .txt-amber {{
      font-size: 20px;
    }}
    .s5-tbl {{
      margin-top: 8px;
      width: 100%;
      border-collapse: collapse;
      font-size: 23px;
    }}
    .s5-tbl th {{
      text-align: left;
      color: #94A3B8;
      padding: 10px 8px;
      border-bottom: 1.5px solid rgba(148, 163, 184, 0.30);
      font-family: "JetBrains Mono", monospace;
      font-size: 18px;
      letter-spacing: 0.09em;
      text-transform: uppercase;
    }}
    .s5-tbl td {{
      padding: 14px 8px;
      border-bottom: 1px solid rgba(148, 163, 184, 0.16);
      color: #E2E8F0;
      white-space: nowrap;
    }}
  </style>

  <div id="root" data-composition-id="s5_proof_parity" data-width="1920" data-height="1080">
    <div id="s5-wipe" class="s5-wipe-host">
      <div class="scene-surface" data-layout-ignore></div>
      <div class="scene-grid" data-layout-ignore></div>
      <div class="progress-rail" data-layout-ignore><div id="s5-prog" class="progress-fill"></div></div>

      <!-- BEAT 09: local 0.00 -> 20.28 -->
      <div id="s5-beat09" class="beat-layer">
        <div class="top-bar">
          <div class="kicker"><span class="kicker-dot"></span>QNX 8.0 • 6-DOF ROV</div>
          <div class="badge-pill badge-amber">100 SEEDS • SIM ONLY</div>
        </div>
        <div id="s5-b9-h1" class="h1">Closed-Loop Proof: <span class="txt-cyan">Currents</span> &amp; <span class="txt-teal">Thruster Fault</span></div>
        <div class="body">
          <div class="s5-b9-wrap">
            <div class="s5-grid2">
              <div id="s5-pa" class="panel s5-pcard" data-hold>
                <div class="s5-phead">
                  <div class="s5-pk">S2 • Current Pulse</div>
                  <div id="s5-win-num" class="s5-pv txt-cyan">99 / 100</div>
                </div>
                <div class="s5-psvg" data-layout-ignore>{svg_a}</div>
              </div>
              <div id="s5-pb" class="panel s5-pcard" data-hold>
                <div class="s5-phead">
                  <div class="s5-pk">S4 • Thruster T0 Loss</div>
                  <div class="s5-pv txt-teal">0.0000 rad</div>
                </div>
                <div class="s5-psvg" data-layout-ignore>{svg_b}</div>
              </div>
            </div>
            <div id="s5-sim-note" class="s5-sim-note">Self-made 6-DoF ROV sim (not real vehicle) • 900 runs: 0 NaNs</div>
          </div>
        </div>
      </div>

      <!-- BEAT 10: local 20.28 -> 34.59 -->
      <div id="s5-beat10" class="beat-layer beat-hidden">
        <div class="top-bar">
          <div class="kicker"><span class="kicker-dot"></span>QNX 8.0 • 6-DOF ROV</div>
          <div class="badge-pill badge-teal">M4 SCIPY • R6 PARITY</div>
        </div>
        <div id="s5-b10-h1" class="h1">SciPy Reference Check &amp; <span class="txt-teal">8-Decimal QNX Parity</span></div>
        <div class="body">
          <div class="s5-b10-grid">
            <div id="s5-m4" class="panel s5-hero">
              <div class="s5-hk">M4 • VS SCIPY BVLS (10K)</div>
              <div id="s5-gap-num" class="s5-giant txt-cyan">5.588e-09</div>
              <div class="s5-sub">Max objective gap (&lt; 1e-6 PASS)</div>
              <div id="s5-m4-sub" class="s5-box">
                <div class="mono txt-cyan">R1b (100k): max 13 iters • 0 fail</div>
                <div class="txt-amber">Empirical max — not formal WCET</div>
              </div>
            </div>
            <div id="s5-r6" class="panel s5-hero s5-ht">
              <div class="s5-hk">R6 • HOST VS 4-PROC QNX</div>
              <div class="s5-giant txt-teal">Δ = 0.00000000</div>
              <table class="s5-tbl">
                <thead><tr><th>Case</th><th>Pos RMSE</th><th>Delta</th></tr></thead>
                <tbody>{parity_rows}</tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
    <div id="s5-wipe-line" class="wipe-line" data-layout-ignore></div>
  </div>

  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#s5-prog", {{ scaleX: 114.25 / 165 }}, {{ scaleX: 148.84 / 165, duration: 34.59, ease: "none" }}, 0);

    // Signature Section Wipe #3 (700 ms — 3rd and final wipe!)
    tl.fromTo("#s5-wipe", {{ clipPath: "inset(0 100% 0 0)" }}, {{ clipPath: "inset(0 0% 0 0)", duration: 0.70, ease: "power2.inOut" }}, 0);
    tl.fromTo("#s5-wipe-line", {{ x: 0, opacity: 1 }}, {{ x: 1924, opacity: 0, duration: 0.72, ease: "power2.inOut" }}, 0);

    // Beat 09 (0.00 -> 20.28) — smooth curve draws paced across full narration
    tl.fromTo("#s5-b9-h1", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 0.35);
    tl.fromTo("#s5-sim-note", {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, 1.25);
    tl.fromTo("#s5-pa", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, 0.85);
    tl.fromTo("#s5-an", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.70, ease: "power2.out" }}, 2.00);
    tl.fromTo("#s5-aq", {{ strokeDashoffset: {len_aq} }}, {{ strokeDashoffset: 0, duration: 4.40, ease: "power2.inOut" }}, 3.20);
    tl.fromTo("#s5-pa", {{ scale: 1.0 }}, {{ scale: 1.014, duration: 0.55, ease: "power2.inOut", immediateRender: false }}, 6.20);
    const winObj = {{ v: 0 }};
    const winEl = document.getElementById("s5-win-num");
    tl.fromTo(winObj, {{ v: 0 }}, {{
      v: 99,
      duration: 1.40,
      ease: "power3.out",
      onUpdate: () => {{ winEl.textContent = Math.round(winObj.v) + " / 100"; }}
    }}, 9.40);

    tl.fromTo("#s5-pb", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, 12.20);
    tl.fromTo("#s5-bn", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.70, ease: "power2.out" }}, 13.10);
    tl.fromTo("#s5-bq", {{ strokeDashoffset: {len_bq} }}, {{ strokeDashoffset: 0, duration: 3.40, ease: "power2.inOut" }}, 14.10);
    tl.fromTo("#s5-pb", {{ scale: 1.0 }}, {{ scale: 1.014, duration: 0.55, ease: "power2.inOut", immediateRender: false }}, 15.80);

    // Soft cross-dissolve Beat 09 -> Beat 10 at 19.65
    tl.fromTo("#s5-beat09", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 19.65);
    tl.fromTo("#s5-beat10", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 19.80);

    // Beat 10 (20.28 -> 34.59)
    tl.fromTo("#s5-b10-h1", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 19.95);
    tl.fromTo("#s5-m4", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.55, ease: "power3.out" }}, 20.30);
    const gapObj = {{ v: 0 }};
    const gapEl = document.getElementById("s5-gap-num");
    tl.fromTo(gapObj, {{ v: 0 }}, {{
      v: 5.588,
      duration: 1.25,
      ease: "power3.out",
      onUpdate: () => {{ gapEl.textContent = gapObj.v.toFixed(3) + "e-09"; }}
    }}, 23.40);
    tl.fromTo("#s5-m4-sub", {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, 25.80);

    tl.fromTo("#s5-r6", {{ opacity: 0, x: 24 }}, {{ opacity: 1, x: 0, duration: 0.55, ease: "power3.out" }}, 28.00);
    tl.fromTo("#s5-r6", {{ scale: 1.0 }}, {{ scale: 1.018, duration: 0.60, ease: "power2.inOut", immediateRender: false }}, 31.20);

    // Soft dissolve exit into Scene 6
    tl.fromTo("#s5-beat10", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 34.29);

    window.__timelines["s5_proof_parity"] = tl;
  </script>
</template>
"""


def build_s6_closing_endcard() -> str:
    """Scene 6 (148.84 -> 165.00, dur 16.16 s): Beat 11 Pillars (PiP ON) + Beat 12 Concise Large Quickstart (3.52 s) + Beat 13 End Card (3.78 s)."""
    return f"""<template>
  <style>
    {COMMON_SCENE_CSS}
    .s6-pillars {{
      width: 820px;
      display: flex;
      flex-direction: column;
      gap: 18px;
      height: auto;
    }}
    .s6-pcard {{
      padding: 20px 28px;
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 6px;
      border-left: 3px solid rgba(34, 211, 238, 0.85);
      height: auto;
    }}
    .s6-pcard.s6-pa {{ border-left-color: rgba(245, 158, 11, 0.85); }}
    .s6-pcard.s6-pt {{ border-left-color: rgba(16, 185, 129, 0.85); }}
    .s6-ptag {{
      font-family: "JetBrains Mono", monospace;
      font-size: 19px;
      font-weight: 700;
      letter-spacing: 0.04em;
      color: #67E8F9;
    }}
    .s6-pcard.s6-pa .s6-ptag {{ color: #FCD34D; }}
    .s6-pcard.s6-pt .s6-ptag {{ color: #6EE7B7; }}
    .s6-ptitle {{
      font-family: "Space Grotesk", sans-serif;
      font-size: 29px;
      font-weight: 700;
      color: #F1F5F9;
    }}
    .s6-pdesc {{
      font-size: 22px;
      line-height: 1.45;
      color: #94A3B8;
    }}
    /* Beat 12: Concise, scannable Quickstart readable in 3.5 s */
    .s6-qwrap {{
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 24px;
      height: auto;
    }}
    .s6-qterm .term-body {{
      font-size: 27px;
      line-height: 1.65;
      padding: 28px 36px;
      justify-content: center;
      gap: 10px;
    }}
    .s6-checks {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 24px;
    }}
    .s6-cpill {{
      background: rgba(16, 185, 129, 0.11);
      border: 1px solid rgba(16, 185, 129, 0.44);
      border-radius: 16px;
      padding: 18px 24px;
      text-align: center;
      font-family: "Space Grotesk", sans-serif;
      font-size: 26px;
      font-weight: 700;
      color: #6EE7B7;
    }}
    /* Beat 13: Branded End Card (full 5% safe zone, no captions) */
    .s6-end-layer {{
      position: absolute;
      inset: 0;
      padding: 54px 96px;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      text-align: center;
      gap: 30px;
    }}
    .s6-end-track {{
      font-family: "JetBrains Mono", monospace;
      font-size: 19px;
      font-weight: 700;
      letter-spacing: 0.11em;
      color: #67E8F9;
      background: rgba(34, 211, 238, 0.11);
      border: 1.5px solid rgba(34, 211, 238, 0.44);
      padding: 9px 26px;
      border-radius: 999px;
    }}
    .s6-end-title {{
      font-family: "Space Grotesk", sans-serif;
      font-size: 72px;
      font-weight: 700;
      line-height: 1.08;
      letter-spacing: -0.03em;
      color: #F1F5F9;
    }}
    .s6-end-tag {{
      font-size: 28px;
      font-weight: 500;
      color: #CBD5E1;
      max-width: 1520px;
      line-height: 1.45;
    }}
    .s6-end-repo {{
      font-family: "JetBrains Mono", monospace;
      font-size: 30px;
      font-weight: 700;
      color: #F1F5F9;
      background: #0B1525;
      border: 2px solid #22D3EE;
      padding: 18px 40px;
      border-radius: 18px;
      box-shadow: 0 0 38px rgba(34, 211, 238, 0.22);
    }}
    .s6-end-disc {{
      font-size: 19px;
      letter-spacing: 0.02em;
      color: #94A3B8;
    }}
  </style>

  <div id="root" data-composition-id="s6_closing_endcard" data-width="1920" data-height="1080">
    <div class="scene-surface" data-layout-ignore></div>
    <div class="scene-grid" data-layout-ignore></div>
    <div class="progress-rail" data-layout-ignore><div id="s6-prog" class="progress-fill"></div></div>

    <!-- BEAT 11: local 0.00 -> 8.86 (PiP ON) -->
    <div id="s6-beat11" class="beat-layer">
      <div class="top-bar">
        <div class="kicker"><span class="kicker-dot"></span>QNX 8.0 • 6-DOF ROV</div>
        <div class="badge-pill badge-teal">OPEN SOURCE • REPRODUCIBLE</div>
      </div>
      <div id="s6-b11-h1" class="h1">V&amp;V40 Suite, <span class="txt-cyan">Colab</span> &amp; <span class="txt-teal">QNX 8.0 Codelab</span></div>
      <div class="body pip-clear">
        <div class="s6-pillars">
          <div id="s6-c1" class="panel s6-pcard">
            <div class="s6-ptag">docs/VERIFICATION.md</div>
            <div class="s6-ptitle">4-Layer V&amp;V40 Verification Suite</div>
            <div class="s6-pdesc">Unit tests, paired Monte Carlo &amp; QNX QEMU checks</div>
          </div>
          <div id="s6-c2" class="panel s6-pcard s6-pa">
            <div class="s6-ptag">montecarlo_s1_s5_colab.ipynb</div>
            <div class="s6-ptitle">1-Click Google Colab (100 Seeds)</div>
            <div class="s6-pdesc">Reproduce S1–S5 closed-loop sweeps in browser</div>
          </div>
          <div id="s6-c3" class="panel s6-pcard s6-pt">
            <div class="s6-ptag">docs/CODELAB.md</div>
            <div class="s6-ptitle">7-Step QNX 8.0 Developer Codelab</div>
            <div class="s6-pdesc">Build, spawn &amp; verify all 5 processes end-to-end</div>
          </div>
        </div>
      </div>
    </div>

    <!-- BEAT 12: local 8.86 -> 12.38 (3.52 s — Concise Large-Font Quickstart, PiP OFF) -->
    <div id="s6-beat12" class="beat-layer beat-hidden">
      <div class="top-bar">
        <div class="kicker"><span class="kicker-dot"></span>QNX 8.0 • 6-DOF ROV</div>
        <div class="badge-pill badge-teal">QUICKSTART REPRODUCTION</div>
      </div>
      <div id="s6-b12-h1" class="h1">Open-Source &amp; <span class="txt-teal">Reproducible</span> End-to-End</div>
      <div class="body">
        <div class="s6-qwrap">
          <div id="s6-qterm" class="term-panel s6-qterm">
            <div class="term-head">
              <span class="tdot tdot-r"></span><span class="tdot tdot-y"></span><span class="tdot tdot-g"></span>
              <span>Build &amp; Verify (Zero External Deps)</span>
            </div>
            <div class="term-body">
              <div class="t-line"><span class="t-prompt">$</span> git clone github.com/Teaquilla/qnx-rov-6dof-control</div>
              <div class="t-line"><span class="t-prompt">$</span> make all &amp;&amp; make test &amp;&amp; make mc</div>
              <div class="t-line"><span class="t-prompt">$</span> make -f Makefile.qnx all &amp;&amp; bash tools/run_qnx_bench.sh</div>
            </div>
          </div>
          <div id="s6-checks" class="s6-checks">
            <div class="s6-cpill">✓ 0 Compiler Warnings</div>
            <div class="s6-cpill">✓ 900 MC Episodes</div>
            <div class="s6-cpill">✓ 0 Bound / NaN</div>
          </div>
        </div>
      </div>
    </div>

    <!-- BEAT 13: local 12.38 -> 16.16 (3.78 s — Branded End Card, No Captions) -->
    <div id="s6-beat13" class="s6-end-layer beat-hidden" data-hold>
      <div id="s6-e-track" class="s6-end-track">QNX GLOBAL HACKATHON 2026 • ROBOTICS &amp; MEDICAL</div>
      <div id="s6-e-title" class="s6-end-title">Deterministic 6-DoF ROV Control<br/><span class="txt-cyan">on QNX 8.0</span></div>
      <div id="s6-e-tag" class="s6-end-tag">Zero-heap C11 • 5 isolated QNX 8.0 processes • live fault recovery</div>
      <div id="s6-e-repo" class="s6-end-repo">github.com/Teaquilla/qnx-rov-6dof-control</div>
      <div id="s6-e-disc" class="s6-end-disc">Simulated ROV plant • QEMU timing is emulated, not bare-metal</div>
    </div>
  </div>

  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#s6-prog", {{ scaleX: 148.84 / 165 }}, {{ scaleX: 1.0, duration: 16.16, ease: "none" }}, 0);

    // Beat 11 (0.00 -> 8.86)
    tl.fromTo("#s6-beat11", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.30, ease: "power2.inOut" }}, 0);
    tl.fromTo("#s6-b11-h1", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.50, ease: "power3.out" }}, 0.10);
    tl.fromTo("#s6-c1", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.50, ease: "power3.out" }}, 0.70);
    tl.fromTo("#s6-c2", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.50, ease: "power3.out" }}, 3.60);
    tl.fromTo("#s6-c3", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.50, ease: "power3.out" }}, 5.90);

    // Soft dissolve Beat 11 -> Beat 12 (8.56 -> 8.95)
    tl.fromTo("#s6-beat11", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 8.56);
    tl.fromTo("#s6-beat12", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.32, ease: "power2.inOut" }}, 8.74);
    tl.fromTo("#s6-qterm", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 8.84);
    tl.fromTo("#s6-checks", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, 9.20);

    // Soft dissolve Beat 12 -> Beat 13 End Card (12.08 -> 12.50)
    tl.fromTo("#s6-beat12", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 12.08);
    tl.fromTo("#s6-beat13", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, ease: "power2.inOut" }}, 12.26);
    tl.fromTo(["#s6-e-track", "#s6-e-title", "#s6-e-tag", "#s6-e-repo", "#s6-e-disc"],
      {{ opacity: 0, y: 16 }},
      {{ opacity: 1, y: 0, duration: 0.50, stagger: 0.08, ease: "power3.out" }}, 12.35);

    window.__timelines["s6_closing_endcard"] = tl;
  </script>
</template>
"""


def build_captions_comp(cues: list[dict]) -> str:
    """Captions sub-composition (0.00 -> 165.00 s): 35 px Inter SemiBold, slim pill, 5% safe zone."""
    cue_divs = []
    for c in cues:
        inner = "<br/>".join(html.escape(ln) for ln in c["lines"])
        cue_divs.append(f'      <div id="cap-{c["id"]}" class="cap-box" data-layout-allow-caption-zone>{inner}</div>')
    cues_js = json.dumps([{"id": c["id"], "s": c["start"], "e": c["end"]} for c in cues])

    return f"""<template>
  <style>
    {FONT_CSS}
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    #root {{
      position: absolute;
      inset: 0;
      overflow: hidden;
      pointer-events: none;
    }}
    .cap-stage {{
      position: absolute;
      left: 96px;
      right: 96px;
      bottom: 54px;
      height: 112px;
      display: flex;
      align-items: flex-end;
      justify-content: center;
    }}
    .cap-box {{
      position: absolute;
      bottom: 0;
      background: rgba(5, 11, 20, 0.90);
      border: 1.5px solid rgba(148, 163, 184, 0.28);
      padding: 8px 24px;
      border-radius: 14px;
      font-family: "Inter", sans-serif;
      font-size: 35px;
      font-weight: 600;
      line-height: 1.28;
      color: #F8FAFC;
      text-align: center;
      box-shadow: 0 10px 26px rgba(0, 0, 0, 0.58);
      white-space: nowrap;
      opacity: 0;
    }}
  </style>

  <div id="root" data-composition-id="captions" data-width="1920" data-height="1080">
    <div class="cap-stage" data-layout-allow-caption-zone>
{chr(10).join(cue_divs)}
    </div>
  </div>

  <script>
    const cues = {cues_js};
    const tl = gsap.timeline({{ paused: true }});
    cues.forEach((c) => {{
      const sel = "#cap-" + c.id;
      const fadeIn = 0.14;
      const fadeOut = 0.14;
      tl.fromTo(sel, {{ opacity: 0, y: 6 }}, {{ opacity: 1, y: 0, duration: fadeIn, ease: "power2.out" }}, c.s);
      tl.fromTo(sel, {{ opacity: 1, y: 0 }}, {{ opacity: 0, y: -4, duration: fadeOut, ease: "power2.in", immediateRender: false }}, Math.max(c.s + fadeIn + 0.1, c.e - fadeOut));
    }});
    window.__timelines["captions"] = tl;
  </script>
</template>
"""


def build_index_html() -> str:
    """Clean root index.html mounting 6 visual scenes, narration audio, 2 PiP clips, and captions."""
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <link rel="icon" href="data:," />
    <title>QNX 8.0 6-DoF ROV Flight Control — Hackathon Demo</title>
    <script src="assets/vendor/gsap.min.js"></script>
    <style>
      {FONT_CSS}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{
        width: 1920px;
        height: 1080px;
        overflow: hidden;
        background: #050B14;
        color: #F1F5F9;
        font-family: "Inter", sans-serif;
      }}
      #root {{
        position: relative;
        width: 1920px;
        height: 1080px;
        overflow: hidden;
        background: #050B14;
      }}
      .base-bg {{
        position: absolute;
        inset: 0;
        background: #050B14;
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
      /* Synced Presenter PiP (Beats 01-02 & Beat 11 ONLY — vertically centered with .body & inside 5% safe margin) */
      .pip-frame {{
        position: absolute;
        left: 1480px;
        top: 366px;
        width: 344px;
        height: 344px;
        border-radius: 32px;
        overflow: hidden;
        border: 2.5px solid rgba(34, 211, 238, 0.56);
        box-shadow: 0 24px 56px rgba(0, 0, 0, 0.64), 0 0 0 1px rgba(255, 255, 255, 0.08);
        z-index: 30;
        background: #0B1525;
      }}
      .pip-hidden {{
        opacity: 0;
      }}
      .pip-video {{
        position: absolute;
        left: 0;
        top: 0;
        width: 344px;
        height: 344px;
        object-fit: cover;
        border-radius: 29px;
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

      <!-- TRACK 0: Phase 4 Approved Mastered Narration Audio (Preset B: Stronger Static Removal, -14.2 LUFS, -1.0 dBTP) -->
      <audio
        id="narration-main"
        class="clip"
        src="assets/audio/narration_mastered_B_strong.wav"
        data-start="0"
        data-duration="161.22"
        data-volume="1"
        data-track-index="0"
      ></audio>

      <!-- TRACK 1: Modular HyperFrames Visual Sub-Compositions (back-to-back, 0 gaps) -->
      <div
        id="s1_intro"
        class="scene-host"
        data-composition-id="s1_intro"
        data-composition-src="compositions/s1_intro.html"
        data-start="0"
        data-duration="22.86"
        data-width="1920"
        data-height="1080"
        data-track-index="1"
        data-track-kind="graphics"
      ></div>
      <div
        id="s2_core_ipc"
        class="scene-host"
        data-composition-id="s2_core_ipc"
        data-composition-src="compositions/s2_core_ipc.html"
        data-start="22.86"
        data-duration="27.30"
        data-width="1920"
        data-height="1080"
        data-track-index="1"
        data-track-kind="graphics"
      ></div>
      <div
        id="s3_r4_stress"
        class="scene-host"
        data-composition-id="s3_r4_stress"
        data-composition-src="compositions/s3_r4_stress.html"
        data-start="50.16"
        data-duration="32.31"
        data-width="1920"
        data-height="1080"
        data-track-index="1"
        data-track-kind="graphics"
      ></div>
      <div
        id="s4_r5_fault"
        class="scene-host"
        data-composition-id="s4_r5_fault"
        data-composition-src="compositions/s4_r5_fault.html"
        data-start="82.47"
        data-duration="31.78"
        data-width="1920"
        data-height="1080"
        data-track-index="1"
        data-track-kind="graphics"
      ></div>
      <div
        id="s5_proof_parity"
        class="scene-host"
        data-composition-id="s5_proof_parity"
        data-composition-src="compositions/s5_proof_parity.html"
        data-start="114.25"
        data-duration="34.59"
        data-width="1920"
        data-height="1080"
        data-track-index="1"
        data-track-kind="graphics"
      ></div>
      <div
        id="s6_closing_endcard"
        class="scene-host"
        data-composition-id="s6_closing_endcard"
        data-composition-src="compositions/s6_closing_endcard.html"
        data-start="148.84"
        data-duration="16.16"
        data-width="1920"
        data-height="1080"
        data-track-index="1"
        data-track-kind="graphics"
      ></div>

      <!-- TRACK 2: Full-Res 1080x1080 Synced Presenter PiP Video Clips (Beats 01-02 & Beat 11 ONLY) -->
      <div id="pip-stage-intro" class="pip-frame" data-layout-ignore>
        <video
          id="pip-intro"
          class="clip pip-video"
          src="assets/media/pip_intro_fullres.mp4"
          muted
          playsinline
          data-start="0"
          data-duration="22.86"
          data-track-index="2"
        ></video>
      </div>
      <div id="pip-stage-closing" class="pip-frame pip-hidden" data-layout-ignore>
        <video
          id="pip-closing"
          class="clip pip-video"
          src="assets/media/pip_closing_fullres.mp4"
          muted
          playsinline
          data-start="148.84"
          data-duration="8.86"
          data-track-index="2"
        ></video>
      </div>

      <!-- TRACK 3: Word-Accurate Burned-In Captions (35 px Inter, matches .srt verbatim) -->
      <div
        id="captions"
        class="caption-host"
        data-composition-id="captions"
        data-composition-src="compositions/captions.html"
        data-start="0"
        data-duration="165"
        data-width="1920"
        data-height="1080"
        data-track-index="3"
        data-track-kind="captions"
      ></div>
    </div>

    <script>
      const tl = gsap.timeline({{ paused: true }});
      // Presenter PiP visible immediately on Frame 0 (Beat 01 hook), exits cleanly at Beat 02 end
      tl.fromTo("#pip-stage-intro", {{ opacity: 1, y: 0 }}, {{ opacity: 0, y: 10, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 22.56);

      // Presenter PiP returns smoothly for Beat 11 and exits before Flub #4 / Beat 12
      tl.fromTo("#pip-stage-closing", {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.40, ease: "power3.out" }}, 148.84);
      tl.fromTo("#pip-stage-closing", {{ opacity: 1, y: 0 }}, {{ opacity: 0, y: 10, duration: 0.30, ease: "power2.inOut", immediateRender: false }}, 157.40);

      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""


def main() -> int:
    data = json.load(open(DATA_PATH, "r", encoding="utf-8"))
    cues = validate_captions()
    os.makedirs(COMP_DIR, exist_ok=True)

    # Save captions JSON + verbatim SRT
    with open(CAPTIONS_JSON, "w", encoding="utf-8") as f:
        json.dump(cues, f, indent=2, ensure_ascii=False)

    srt_blocks = []
    for c in cues:
        srt_blocks.append(f"{c['id']}\n{fmt_srt_time(c['start'])} --> {fmt_srt_time(c['end'])}\n" + "\n".join(c["lines"]))
    with open(SRT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n\n".join(srt_blocks) + "\n")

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

    print(f"Captions validated: {len(cues)} cues -> {os.path.relpath(SRT_PATH, VIDEO_DIR)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
