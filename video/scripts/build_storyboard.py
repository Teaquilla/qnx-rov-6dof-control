#!/usr/bin/env python3
"""
Build the Phase 1 Still-Frame HTML Storyboard (video/storyboard.html) from
verified project telemetry (video/data/verified_telemetry.json) and local OFL fonts.
Produces 13 full-resolution 1920x1080 frames (1 per beat), scaled for browser review
and capturable 1:1 for visual QA.
"""

import html
import json
import os

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA_PATH = os.path.join(REPO_ROOT, "video", "data", "verified_telemetry.json")
OUT_HTML = os.path.join(REPO_ROOT, "video", "storyboard.html")


def svg_polyline(pts, x_min, x_max, y_min, y_max, px0, py0, pw, ph):
    out = []
    for x, y in pts:
        nx = px0 + ((x - x_min) / (x_max - x_min)) * pw
        ny = py0 + ph - ((y - y_min) / (y_max - y_min)) * ph
        out.append(f"{nx:.1f},{ny:.1f}")
    return " ".join(out)


def build_r4_histogram_svg(r4: dict) -> str:
    w, h = 1620, 390
    px0, py0, pw, ph = 95, 34, 1480, 275
    h_stress = r4["hist_fifo_stress_0_200us"]
    h_noload = r4["hist_fifo_noload_0_200us"]
    max_c = max(max(b["count"] for b in h_stress), max(b["count"] for b in h_noload), 1200)
    max_c = 1250
    n_bins = len(h_stress)
    bw = pw / n_bins

    grid = []
    for v in [0, 300, 600, 900, 1200]:
        y = py0 + ph - (v / max_c) * ph
        grid.append(f'<line x1="{px0}" y1="{y:.1f}" x2="{px0+pw}" y2="{y:.1f}" stroke="rgba(148,163,184,0.16)" stroke-width="1.5"/>')
        grid.append(f'<text x="{px0-14}" y="{y+7:.1f}" fill="#94A3B8" font-size="22" font-family="JetBrains Mono" text-anchor="end">{v}</text>')
    for tick in [0, 25, 50, 75, 100, 125, 150, 175, 200]:
        x = px0 + (tick / 200.0) * pw
        grid.append(f'<text x="{x:.1f}" y="{py0+ph+34}" fill="#94A3B8" font-size="22" font-family="JetBrains Mono" text-anchor="middle">{tick} µs</text>')

    bars_nl = []
    bars_st = []
    for i, b in enumerate(h_noload):
        bh = (b["count"] / max_c) * ph
        x = px0 + i * bw + 1
        y = py0 + ph - bh
        bars_nl.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw-2:.1f}" height="{bh:.1f}" rx="3" fill="rgba(34,211,238,0.34)" stroke="rgba(34,211,238,0.65)" stroke-width="1"/>')
    for i, b in enumerate(h_stress):
        bh = (b["count"] / max_c) * ph
        x = px0 + i * bw + 3
        y = py0 + ph - bh
        bars_st.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(2, bw-6):.1f}" height="{bh:.1f}" rx="3" fill="rgba(16,185,129,0.78)"/>')

    p50_x = px0 + (16.01 / 200.0) * pw
    p99_x = px0 + (53.64 / 200.0) * pw

    return f"""
    <svg viewBox="0 0 {w} {h}" width="100%" height="100%" aria-label="R4 IPC RTT Histogram">
      {''.join(grid)}
      {''.join(bars_nl)}
      {''.join(bars_st)}
      <line x1="{p50_x:.1f}" y1="{py0}" x2="{p50_x:.1f}" y2="{py0+ph}" stroke="#10B981" stroke-width="3" stroke-dasharray="7 6"/>
      <rect x="{p50_x+10:.1f}" y="{py0+8}" width="376" height="44" rx="10" fill="rgba(16,185,129,0.18)" stroke="#10B981" stroke-width="1.5"/>
      <text x="{p50_x+24:.1f}" y="{py0+38}" fill="#6EE7B7" font-size="23" font-weight="700" font-family="JetBrains Mono">p50 = 16.01 µs (Stress)</text>
      <line x1="{p99_x:.1f}" y1="{py0+62}" x2="{p99_x:.1f}" y2="{py0+ph}" stroke="#22D3EE" stroke-width="2.5" stroke-dasharray="6 6"/>
      <text x="{p99_x+12:.1f}" y="{py0+92}" fill="#67E8F9" font-size="22" font-weight="600" font-family="JetBrains Mono">p99 = 53.64 µs</text>
      <text x="{px0+pw}" y="{py0+28}" fill="#94A3B8" font-size="22" font-family="Inter" text-anchor="end">N = 3,000 cycles @ 200 Hz • 3-Hop QNX IPC RTT (clipped 0–200 µs)</text>
      <g transform="translate({px0+pw-585},{py0+50})">
        <rect x="0" y="0" width="18" height="18" rx="4" fill="rgba(16,185,129,0.85)"/>
        <text x="28" y="16" fill="#E2E8F0" font-size="21" font-family="Inter">20-CPU Stress SCHED_FIFO</text>
        <rect x="368" y="0" width="18" height="18" rx="4" fill="rgba(34,211,238,0.45)" stroke="#22D3EE"/>
        <text x="396" y="16" fill="#CBD5E1" font-size="21" font-family="Inter">No-Load FIFO</text>
      </g>
    </svg>"""


def build_democ_trace_svg(democ: dict) -> str:
    w, h = 1620, 355
    px0, py0, pw, ph = 115, 28, 1465, 250
    y_max = 5500.0
    pts = svg_polyline(democ["step_total_envelope"], 0.0, 12.0, 0.0, y_max, px0, py0, pw, ph)
    y_dl = py0 + ph - (5000.0 / y_max) * ph
    x_kill = px0 + (3.0 / 12.0) * pw

    grid = []
    for v in [0, 1000, 2000, 3000, 4000, 5000]:
        y = py0 + ph - (v / y_max) * ph
        grid.append(f'<line x1="{px0}" y1="{y:.1f}" x2="{px0+pw}" y2="{y:.1f}" stroke="rgba(148,163,184,0.14)" stroke-width="1.5"/>')
        grid.append(f'<text x="{px0-14}" y="{y+7:.1f}" fill="#94A3B8" font-size="22" font-family="JetBrains Mono" text-anchor="end">{v} µs</text>')
    for t in [0, 2, 3, 4, 6, 8, 10, 12]:
        x = px0 + (t / 12.0) * pw
        col = "#FB7185" if t == 3 else "#94A3B8"
        grid.append(f'<text x="{x:.1f}" y="{py0+ph+34}" fill="{col}" font-size="22" font-family="JetBrains Mono" text-anchor="middle">{t}s</text>')

    area_pts = f"{px0},{py0+ph} {pts} {px0+pw},{py0+ph}"
    return f"""
    <svg viewBox="0 0 {w} {h}" width="100%" height="100%" aria-label="Demo C Step Time Trace">
      <defs>
        <linearGradient id="democFill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#22D3EE" stop-opacity="0.40"/>
          <stop offset="100%" stop-color="#22D3EE" stop-opacity="0.02"/>
        </linearGradient>
      </defs>
      {''.join(grid)}
      <line x1="{px0}" y1="{y_dl:.1f}" x2="{px0+pw}" y2="{y_dl:.1f}" stroke="#F43F5E" stroke-width="3" stroke-dasharray="10 8"/>
      <text x="{px0+pw-12}" y="{y_dl-12:.1f}" fill="#FDA4AF" font-size="24" font-weight="700" font-family="JetBrains Mono" text-anchor="end">5,000 µs Hard Period (200 Hz) — 0 Misses</text>
      <polygon points="{area_pts}" fill="url(#democFill)"/>
      <polyline points="{pts}" fill="none" stroke="#22D3EE" stroke-width="3"/>
      <line x1="{x_kill:.1f}" y1="{py0}" x2="{x_kill:.1f}" y2="{py0+ph}" stroke="#F43F5E" stroke-width="3" stroke-dasharray="6 6"/>
      <rect x="{x_kill+14:.1f}" y="{py0+66}" width="445" height="76" rx="12" fill="rgba(244,63,94,0.16)" stroke="#F43F5E" stroke-width="1.5"/>
      <text x="{x_kill+30:.1f}" y="{py0+100}" fill="#FDA4AF" font-size="24" font-weight="700" font-family="JetBrains Mono">SIGKILL dob_node @ t = 3.0 s</text>
      <text x="{x_kill+30:.1f}" y="{py0+130}" fill="#E2E8F0" font-size="22" font-family="Inter">5 fallback ticks • respawn 7.017 ms</text>
      <rect x="{px0+pw-565}" y="{py0+106}" width="555" height="60" rx="12" fill="rgba(16,185,129,0.14)" stroke="#10B981" stroke-width="1.5"/>
      <text x="{px0+pw-288}" y="{py0+144}" fill="#6EE7B7" font-size="23" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">Max Step: 674.00 µs (p50: 26.19 µs)</text>
    </svg>"""


def build_demo_a_svg(cl: dict) -> str:
    w, h = 760, 390
    px0, py0, pw, ph = 82, 24, 650, 295
    y_max = 2.4
    p_n = svg_polyline(cl["demo_a_err_naive"], 0.0, 12.0, 0.0, y_max, px0, py0, pw, ph)
    p_q = svg_polyline(cl["demo_a_err_qp"], 0.0, 12.0, 0.0, y_max, px0, py0, pw, ph)
    x_p0 = px0 + (2.0 / 12.0) * pw
    x_p1 = px0 + (7.0 / 12.0) * pw

    grid = []
    for v in [0.0, 0.6, 1.2, 1.8, 2.4]:
        y = py0 + ph - (v / y_max) * ph
        grid.append(f'<line x1="{px0}" y1="{y:.1f}" x2="{px0+pw}" y2="{y:.1f}" stroke="rgba(148,163,184,0.16)" stroke-width="1.5"/>')
        grid.append(f'<text x="{px0-12}" y="{y+7:.1f}" fill="#94A3B8" font-size="21" font-family="JetBrains Mono" text-anchor="end">{v:.1f}m</text>')
    for t in [0, 2, 4, 6, 8, 10, 12]:
        x = px0 + (t / 12.0) * pw
        grid.append(f'<text x="{x:.1f}" y="{py0+ph+32}" fill="#94A3B8" font-size="21" font-family="JetBrains Mono" text-anchor="middle">{t}s</text>')

    return f"""
    <svg viewBox="0 0 {w} {h}" width="100%" height="100%" aria-label="Demo A Position Error">
      {''.join(grid)}
      <rect x="{x_p0:.1f}" y="{py0}" width="{x_p1-x_p0:.1f}" height="{ph}" fill="rgba(245,158,11,0.11)"/>
      <text x="{(x_p0+x_p1)/2:.1f}" y="{py0+28}" fill="#FCD34D" font-size="21" font-weight="600" font-family="Inter" text-anchor="middle">Ocean Current Pulse [2–7 s]</text>
      <polyline points="{p_n}" fill="none" stroke="#F59E0B" stroke-width="4" stroke-dasharray="10 7"/>
      <polyline points="{p_q}" fill="none" stroke="#22D3EE" stroke-width="4.5"/>
      <g transform="translate({px0+pw-305},{py0+48})">
        <rect x="0" y="0" width="295" height="82" rx="12" fill="rgba(5,11,20,0.85)" stroke="rgba(148,163,184,0.22)"/>
        <line x1="16" y1="28" x2="54" y2="28" stroke="#22D3EE" stroke-width="4.5"/>
        <text x="66" y="35" fill="#F1F5F9" font-size="21" font-weight="600" font-family="Inter">QP + DOB (0.779 m)</text>
        <line x1="16" y1="60" x2="54" y2="60" stroke="#F59E0B" stroke-width="4" stroke-dasharray="8 5"/>
        <text x="66" y="67" fill="#CBD5E1" font-size="21" font-family="Inter">Naive Clip (0.864 m)</text>
      </g>
    </svg>"""


def build_demo_b_svg(cl: dict) -> str:
    w, h = 760, 390
    px0, py0, pw, ph = 92, 24, 640, 295
    y_max = 0.70
    p_n = svg_polyline(cl["demo_b_att_naive"], 0.0, 12.0, 0.0, y_max, px0, py0, pw, ph)
    p_q = svg_polyline(cl["demo_b_att_qp"], 0.0, 12.0, 0.0, y_max, px0, py0, pw, ph)
    x_f = px0 + (4.0 / 12.0) * pw

    grid = []
    for v in [0.0, 0.2, 0.4, 0.6]:
        y = py0 + ph - (v / y_max) * ph
        grid.append(f'<line x1="{px0}" y1="{y:.1f}" x2="{px0+pw}" y2="{y:.1f}" stroke="rgba(148,163,184,0.16)" stroke-width="1.5"/>')
        grid.append(f'<text x="{px0-12}" y="{y+7:.1f}" fill="#94A3B8" font-size="21" font-family="JetBrains Mono" text-anchor="end">{v:.1f}</text>')
    for t in [0, 2, 4, 6, 8, 10, 12]:
        x = px0 + (t / 12.0) * pw
        col = "#FB7185" if t == 4 else "#94A3B8"
        grid.append(f'<text x="{x:.1f}" y="{py0+ph+32}" fill="{col}" font-size="21" font-family="JetBrains Mono" text-anchor="middle">{t}s</text>')

    return f"""
    <svg viewBox="0 0 {w} {h}" width="100%" height="100%" aria-label="Demo B Attitude Error">
      {''.join(grid)}
      <line x1="{x_f:.1f}" y1="{py0}" x2="{x_f:.1f}" y2="{py0+ph}" stroke="#F43F5E" stroke-width="3" stroke-dasharray="7 6"/>
      <text x="{x_f+12:.1f}" y="{py0+28}" fill="#FDA4AF" font-size="21" font-weight="700" font-family="JetBrains Mono">Thruster T0 Dies @ 4.0 s</text>
      <polyline points="{p_n}" fill="none" stroke="#F43F5E" stroke-width="4" stroke-dasharray="10 7"/>
      <polyline points="{p_q}" fill="none" stroke="#10B981" stroke-width="4.5"/>
      <g transform="translate({px0+pw-335},{py0+48})">
        <rect x="0" y="0" width="325" height="82" rx="12" fill="rgba(5,11,20,0.85)" stroke="rgba(148,163,184,0.22)"/>
        <line x1="16" y1="28" x2="54" y2="28" stroke="#10B981" stroke-width="4.5"/>
        <text x="66" y="35" fill="#F1F5F9" font-size="21" font-weight="600" font-family="Inter">QP Realloc (0.0000 rad)</text>
        <line x1="16" y1="60" x2="54" y2="60" stroke="#F43F5E" stroke-width="4" stroke-dasharray="8 5"/>
        <text x="66" y="67" fill="#CBD5E1" font-size="21" font-family="Inter">Unaware (0.0997 rad)</text>
      </g>
    </svg>"""


def pip_card(label: str = "PRESENTER") -> str:
    return f"""
    <div class="pip-card">
      <img src="./proxies/pip_preview.jpg" alt="Presenter PiP (cropped 1:1 from 1440x1080 active webcam)" />
      <div class="pip-tag">{label}</div>
    </div>"""


def caption_bar(line1: str, line2: str = "") -> str:
    l2 = f"<br/>{html.escape(line2)}" if line2 else ""
    return f"""
    <div class="caption-wrap">
      <div class="caption-box">{html.escape(line1)}{l2}</div>
    </div>"""


def frame_shell(num: str, meta: str, badge_html: str, headline: str, body_html: str, cap_html: str = "", pip_html: str = "", extra_class: str = "") -> str:
    return f"""
  <section class="beat-block" id="beat-{num}">
    <div class="beat-meta">
      <span class="beat-id">BEAT {num}</span>
      <span class="beat-desc">{html.escape(meta)}</span>
    </div>
    <div class="stage-scaler">
      <div class="stage {extra_class}">
        <div class="safe-guides" aria-hidden="true"></div>
        <header class="stage-top">
          <div class="brand-kicker"><span class="dot"></span>QNX 8.0 • 6-DOF ROV FLIGHT STACK</div>
          <div class="top-right">{badge_html}</div>
        </header>
        {f'<h1 class="stage-h1">{headline}</h1>' if headline else ''}
        <div class="stage-body">{body_html}</div>
        {pip_html}
        {cap_html}
      </div>
    </div>
  </section>"""


def main() -> int:
    data = json.load(open(DATA_PATH, "r", encoding="utf-8"))
    r4 = data["r4"]
    democ = data["demo_c"]
    cl = data["closed_loop"]
    mp = data["math_and_parity"]

    qemu_badge = '<span class="badge badge-cyan">Verified QNX 8.0 QEMU Output</span><span class="badge badge-amber">Emulated</span>'

    beats = []

    # BEAT 01 — Hook + Problem Schematic + Presenter PiP
    beats.append(frame_shell(
        "01", "0:00.00 – 0:09.77 (9.77 s) | Src 00:05.38–00:15.15 (Take 2) | Presenter PiP ON",
        '<span class="badge badge-cyan">01 • THE PROBLEM</span>',
        'When One Crash <span class="txt-crimson">Sinks the Whole ROV</span>',
        """
        <div class="grid-pip-left">
          <div class="hazard-row">
            <div class="card card-amber">
              <div class="card-kicker txt-amber">HAZARD 01</div>
              <div class="card-title">Ocean Current Pulses</div>
              <div class="card-copy">Nonlinear 3D hydrodynamic drag &amp; sudden lateral surges</div>
            </div>
            <div class="card card-crimson">
              <div class="card-kicker txt-crimson">HAZARD 02</div>
              <div class="card-title">Thruster Failure</div>
              <div class="card-copy">Saturation or dead actuator mid-dive drifts attitude</div>
            </div>
            <div class="card card-crimson">
              <div class="card-kicker txt-crimson">HAZARD 03</div>
              <div class="card-title">Software Fault</div>
              <div class="card-copy">Estimator crash or OS scheduling starvation</div>
            </div>
          </div>
          <div class="mono-crash-banner">
            <div class="mono-box">
              <div class="mono-label">MONOLITHIC FLIGHT BINARY</div>
              <div class="mono-pills"><span>Estimator (CRASH)</span><span>Controller</span><span>Allocator</span><span>Plant</span></div>
            </div>
            <div class="mono-arrow">→</div>
            <div class="mono-fail">SINGLE POINT OF FAILURE<br/><small>Entire vehicle loop terminates</small></div>
          </div>
        </div>""",
        caption_bar("In a monolithic controller, one crashed", "estimator takes down the whole vehicle."),
        pip_card("PRESENTER")
    ))

    # BEAT 02 — 5-Process QNX 8.0 Architecture + Presenter PiP
    beats.append(frame_shell(
        "02", "0:09.77 – 0:22.90 (13.13 s) | Src 00:15.15–00:28.28 | Presenter PiP ON (fades out at exit)",
        '<span class="badge badge-teal">Zero-Heap C11</span><span class="badge badge-cyan">5 QNX 8.0 Processes</span>',
        'Isolated <span class="txt-cyan">QNX 8.0 Microkernel</span> Architecture',
        """
        <div class="grid-pip-left">
          <div class="arch-card">
            <svg viewBox="0 0 1280 510" width="100%" height="100%">
              <defs>
                <marker id="arrCyan" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L9,3 L0,6 Z" fill="#22D3EE"/></marker>
                <marker id="arrTeal" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L9,3 L0,6 Z" fill="#10B981"/></marker>
                <marker id="arrAmber" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L9,3 L0,6 Z" fill="#F59E0B"/></marker>
              </defs>
              <!-- plant_sim -->
              <rect x="16" y="28" width="368" height="170" rx="22" fill="#112036" stroke="#22D3EE" stroke-width="2.5"/>
              <text x="42" y="76" fill="#22D3EE" font-size="31" font-weight="700" font-family="JetBrains Mono">plant_sim</text>
              <text x="42" y="118" fill="#E2E8F0" font-size="22" font-family="Inter">6-DoF RK4 Plant (8 Thrusters)</text>
              <text x="42" y="156" fill="#94A3B8" font-size="19" font-family="JetBrains Mono">200 Hz timer_create • pulse</text>

              <!-- dob_node -->
              <rect x="536" y="28" width="332" height="150" rx="22" fill="#0B1525" stroke="#10B981" stroke-width="2.5"/>
              <text x="562" y="76" fill="#6EE7B7" font-size="31" font-weight="700" font-family="JetBrains Mono">dob_node</text>
              <text x="562" y="116" fill="#E2E8F0" font-size="22" font-family="Inter">3D Disturbance Observer</text>
              <text x="562" y="150" fill="#94A3B8" font-size="19" font-family="JetBrains Mono">name_attach("rov_dob")</text>

              <!-- ctrl_node -->
              <rect x="16" y="310" width="368" height="150" rx="22" fill="#0B1525" stroke="#22D3EE" stroke-width="2"/>
              <text x="42" y="358" fill="#67E8F9" font-size="31" font-weight="700" font-family="JetBrains Mono">ctrl_node</text>
              <text x="42" y="398" fill="#E2E8F0" font-size="22" font-family="Inter">Quaternion 6-DoF PD + FF</text>
              <text x="42" y="432" fill="#94A3B8" font-size="19" font-family="JetBrains Mono">name_attach("rov_ctrl")</text>

              <!-- alloc_node -->
              <rect x="536" y="310" width="368" height="150" rx="22" fill="#0B1525" stroke="#22D3EE" stroke-width="2"/>
              <text x="562" y="358" fill="#67E8F9" font-size="31" font-weight="700" font-family="JetBrains Mono">alloc_node</text>
              <text x="562" y="398" fill="#E2E8F0" font-size="22" font-family="Inter">Bounded Active-Set QP (6×8)</text>
              <text x="562" y="432" fill="#94A3B8" font-size="19" font-family="JetBrains Mono">name_attach("rov_alloc")</text>

              <!-- supervisor -->
              <rect x="942" y="28" width="322" height="215" rx="22" fill="rgba(245,158,11,0.10)" stroke="#F59E0B" stroke-width="2.5"/>
              <text x="966" y="76" fill="#FCD34D" font-size="30" font-weight="700" font-family="JetBrains Mono">supervisor</text>
              <text x="966" y="118" fill="#E2E8F0" font-size="21" font-family="Inter">posix_spawn + Watchdog</text>
              <text x="966" y="156" fill="#CBD5E1" font-size="19" font-family="JetBrains Mono">waitpid(-1, WNOHANG)</text>
              <text x="966" y="194" fill="#FDA4AF" font-size="19" font-family="JetBrains Mono">R4 Stress • R5 SIGKILL</text>

              <!-- IPC Arrows -->
              <line x1="384" y1="82" x2="526" y2="82" stroke="#22D3EE" stroke-width="3.5" marker-end="url(#arrCyan)"/>
              <line x1="536" y1="132" x2="394" y2="132" stroke="#10B981" stroke-width="3.5" marker-end="url(#arrTeal)"/>
              <text x="460" y="66" fill="#67E8F9" font-size="19" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">MsgSend</text>
              <text x="460" y="162" fill="#6EE7B7" font-size="19" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">f_ext_hat[3]</text>

              <line x1="168" y1="198" x2="168" y2="300" stroke="#22D3EE" stroke-width="3.5" marker-end="url(#arrCyan)"/>
              <text x="152" y="256" fill="#67E8F9" font-size="18" font-weight="700" font-family="JetBrains Mono" text-anchor="end">state</text>

              <line x1="384" y1="385" x2="526" y2="385" stroke="#22D3EE" stroke-width="3.5" marker-end="url(#arrCyan)"/>
              <text x="460" y="368" fill="#67E8F9" font-size="19" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">w_des[6]</text>

              <path d="M 720 310 L 720 250 L 296 250 L 296 208" fill="none" stroke="#10B981" stroke-width="3.5" marker-end="url(#arrTeal)"/>
              <text x="510" y="236" fill="#6EE7B7" font-size="20" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">MsgReply u_cmd[8]</text>

              <!-- Watchdog dashed line -->
              <line x1="942" y1="108" x2="878" y2="108" stroke="#F59E0B" stroke-width="3" stroke-dasharray="7 6" marker-end="url(#arrAmber)"/>
            </svg>
          </div>
        </div>""",
        caption_bar("Split into five isolated QNX 8.0 processes", "over native MsgSend and MsgReply IPC."),
        pip_card("PRESENTER")
    ))

    # BEAT 03 — Zero-Heap C11 Core & qcc Build (Full-Screen, PiP OFF)
    beats.append(frame_shell(
        "03", "0:22.90 – 0:35.94 (13.04 s) | Src 00:28.86–00:41.90 | Full-Screen Motion Graphics (PiP OFF)",
        '<span class="badge badge-teal">0 Warnings</span><span class="badge badge-cyan">Verified QNX SDP 8.0 Build</span>',
        'Pure <span class="txt-cyan">Zero-Heap C11</span> Compiled with QNX <span class="mono-inline">qcc</span>',
        """
        <div class="split-2">
          <div class="stack-col">
            <div class="card card-cyan">
              <div class="card-kicker txt-cyan">src/core/controller_6dof.c</div>
              <div class="card-title">6-DoF Quaternion PD + Feedforward</div>
              <div class="card-copy">Coupled attitude error + damped translation • fixed stack arrays</div>
            </div>
            <div class="card card-teal">
              <div class="card-kicker txt-teal">src/core/allocator_qp.c</div>
              <div class="card-title">Bounded Active-Set QP Allocator</div>
              <div class="card-copy">6×8 effectiveness matrix B • strict [u_min, u_max] + fault mask</div>
            </div>
            <div class="card card-cyan">
              <div class="card-kicker txt-cyan">src/core/dob.c</div>
              <div class="card-title">3D Disturbance Observer</div>
              <div class="card-copy">Fixed-capacity ring buffer + LPF • zero malloc / zero ROS</div>
            </div>
          </div>
          <div class="terminal-card">
            <div class="term-bar">
              <span class="t-dot r"></span><span class="t-dot y"></span><span class="t-dot g"></span>
              <span class="term-title">qnx-sdp-8.0 • cross-compile (x86_64)</span>
            </div>
            <pre class="term-pre"><span class="t-prompt">$</span> make -f Makefile.qnx all
<span class="t-dim">qcc -Vgcc_ntox86_64 -std=c11 -D_QNX_SOURCE \\
    -O2 -Wall -Wextra -Werror -pedantic -Iinclude</span>

<span class="t-ok">✓</span> build/qnx/gcc_ntox86_64/<span class="t-hi">dob_node</span>     (41 KB ELF)
<span class="t-ok">✓</span> build/qnx/gcc_ntox86_64/<span class="t-hi">ctrl_node</span>    (37 KB ELF)
<span class="t-ok">✓</span> build/qnx/gcc_ntox86_64/<span class="t-hi">alloc_node</span>   (37 KB ELF)
<span class="t-ok">✓</span> build/qnx/gcc_ntox86_64/<span class="t-hi">plant_sim</span>    (50 KB ELF)
<span class="t-ok">✓</span> build/qnx/gcc_ntox86_64/<span class="t-hi">supervisor</span>   (41 KB ELF)

<span class="t-ok">COMPLETE — 5 ELF binaries • 0 warnings • 0 malloc()</span></pre>
          </div>
        </div>""",
        caption_bar("Pure zero-heap C11 compiled cleanly", "with QNX SDP 8.0 qcc.")
    ))

    # BEAT 04 — ipc_protocol.h & 200 Hz Timer Loop (Full-Screen)
    beats.append(frame_shell(
        "04", "0:35.94 – 0:50.24 (14.30 s) | Src 00:41.90–00:56.20 | Section Wipe #1 at exit",
        '<span class="badge badge-cyan">include/ipc_protocol.h</span><span class="badge badge-teal">200 Hz Pulse Loop</span>',
        'Native QNX IPC Above <span class="mono-inline">_IO_MAX</span> &amp; Deterministic Pacing',
        """
        <div class="split-2">
          <div class="terminal-card">
            <div class="term-bar">
              <span class="t-dot r"></span><span class="t-dot y"></span><span class="t-dot g"></span>
              <span class="term-title">include/ipc_protocol.h (verbatim)</span>
            </div>
            <pre class="term-pre code-pre"><span class="t-dim">/* Service names via name_attach() */</span>
<span class="t-kw">#define</span> <span class="t-hi">ROV_SVC_DOB</span>      <span class="t-ok">"rov_dob"</span>
<span class="t-kw">#define</span> <span class="t-hi">ROV_SVC_CTRL</span>     <span class="t-ok">"rov_ctrl"</span>
<span class="t-kw">#define</span> <span class="t-hi">ROV_SVC_ALLOC</span>    <span class="t-ok">"rov_alloc"</span>

<span class="code-hl"><span class="t-dim">/* Strictly above QNX _IO_MAX (0x1FF) */</span>
<span class="t-kw">#define</span> <span class="t-hi">ROV_MSG_DOB_STEP</span>   <span class="t-warn">0x1001U</span>
<span class="t-kw">#define</span> <span class="t-hi">ROV_MSG_CTRL_STEP</span>  <span class="t-warn">0x1003U</span>
<span class="t-kw">#define</span> <span class="t-hi">ROV_MSG_ALLOC_STEP</span> <span class="t-warn">0x1004U</span></span>

<span class="t-kw">typedef struct</span> {
  uint16_t type, flags; uint32_t seq;
  double dt; rov_quat_t quat;
  double u_applied[8];
} <span class="t-hi">rov_ipc_dob_req_t</span>; <span class="t-dim">/* Fixed-size POD */</span></pre>
          </div>
          <div class="stack-col">
            <div class="cadence-card">
              <div class="cadence-step"><span class="step-num">01</span><div><strong>name_attach() / name_open()</strong><br/><span class="muted">Global service lookup — clean reconnect after respawn</span></div></div>
              <div class="cadence-step"><span class="step-num">02</span><div><strong>timer_create(CLOCK_MONOTONIC)</strong><br/><span class="muted">200 Hz periodic pulse (5,000 µs) via MsgReceivePulse()</span></div></div>
              <div class="cadence-step"><span class="step-num">03</span><div><strong>3-Hop Synchronous MsgSend / MsgReply</strong><br/><span class="muted">plant_sim → dob → ctrl → alloc with priority inheritance</span></div></div>
              <div class="cadence-step"><span class="step-num">04</span><div><strong>ClockCycles() Instrumentation</strong><br/><span class="muted">Cycle-accurate IPC RTT, compute &amp; wake-jitter logs</span></div></div>
            </div>
          </div>
        </div>""",
        caption_bar("Paced by a 200 Hz timer_create pulse loop", "with ClockCycles instrumentation.")
    ))

    # BEAT 05 — Demo 1a (R4): Default Priority Starvation (Full-Screen)
    beats.append(frame_shell(
        "05", "0:50.24 – 1:04.74 (14.50 s) | Src 00:57.15–01:11.65 | Verified QNX 8.0 QEMU Output",
        qemu_badge,
        'Demo 1 (R4): 20 CPU Stressors — <span class="txt-crimson">Default Priority</span>',
        """
        <div class="split-60-40">
          <div class="terminal-card">
            <div class="term-bar">
              <span class="t-dot r"></span><span class="t-dot y"></span><span class="t-dot g"></span>
              <span class="term-title">qnxuser@qnx • /tmp/rov (QEMU x86_64 KVM)</span>
            </div>
            <pre class="term-pre"><span class="t-prompt">$</span> sudo /tmp/rov/supervisor --scenario demo_a \\
    --rate-hz 200 --steps 3000 <span class="t-err">--prio 0 --stress 20</span>

=== QNX 8.0 plant_sim Report (emulated, not representative) ===
scenario=demo_a rate_hz=200 steps=3000 prio=0 qp=1 dob=1
fault_isolation: <span class="t-err">deadline_misses=3000</span>
wake_jitter_us (emulated): p50=72,152,923  max=<span class="t-err">145.7 s</span>
ipc_rtt_us     (emulated): p50=<span class="t-err">52,034.21</span>  max=<span class="t-err">87,945.12</span>
step_total_us  (emulated): p50=52,041.18  max=87,961.03</pre>
          </div>
          <div class="stack-col">
            <div class="kpi-card kpi-crimson">
              <div class="kpi-label">DEADLINE MISSES @ 200 Hz</div>
              <div class="kpi-big txt-crimson">3,000 / 3,000</div>
              <div class="kpi-sub">100% of 5,000 µs control periods missed</div>
            </div>
            <div class="kpi-card kpi-crimson">
              <div class="kpi-label">MEDIAN 3-HOP IPC RTT</div>
              <div class="kpi-big txt-crimson">52.0 ms</div>
              <div class="kpi-sub">max 87.9 ms • wake drift 145.7 s (emulated)</div>
            </div>
          </div>
        </div>""",
        caption_bar("Default priority misses every single deadline:", "3,000 out of 3,000, with 52 ms IPC round-trips.")
    ))

    # BEAT 06 — Demo 1b (R4): SCHED_FIFO Contrast + Real SVG Histogram + Disclaimer
    beats.append(frame_shell(
        "06", "1:04.74 – 1:22.59 (17.85 s) | Src 01:11.65–01:29.50 | Real CSV Histogram + Emulation Disclaimer | Wipe #2 at exit",
        qemu_badge,
        'QNX <span class="txt-cyan">SCHED_FIFO (prio=20)</span> Eliminates Deadline Misses',
        f"""
        <div class="r4-layout">
          <div class="ab-strip">
            <div class="ab-pill ab-bad"><span class="ab-k">Default (prio=0)</span><strong>3,000 / 3,000 misses</strong><span>52.0 ms p50 RTT</span></div>
            <div class="ab-arrow">→</div>
            <div class="ab-pill ab-good"><span class="ab-k">SCHED_FIFO (prio=20)</span><strong>0 / 3,000 misses</strong><span>16.01 µs p50 • 53.64 µs p99</span></div>
          </div>
          <div class="chart-card">{build_r4_histogram_svg(r4)}</div>
          <div class="disclaimer-bar">
            <span class="disc-icon">!</span>
            <span><strong>ASME V&amp;V40 Credibility Note:</strong> All timing metrics measured on QEMU x86_64 KVM emulation and explicitly labeled <em>emulated, not representative of bare-metal QNX</em>.</span>
          </div>
        </div>""",
        caption_bar("SCHED_FIFO drops deadline misses to 0/3,000", "with 16 µs median 3-hop IPC latency.")
    ))

    # BEAT 07 — Demo 2a (Demo C / R5): Mid-Flight SIGKILL Injection
    beats.append(frame_shell(
        "07", "1:22.59 – 1:37.27 (14.68 s) | Src 01:30.62–01:45.30 | Verified QNX 8.0 QEMU Output",
        qemu_badge,
        'Demo 2 (R5): Mid-Flight <span class="txt-crimson">SIGKILL</span> to <span class="mono-inline">dob_node</span>',
        """
        <div class="split-2">
          <div class="terminal-card">
            <div class="term-bar">
              <span class="t-dot r"></span><span class="t-dot y"></span><span class="t-dot g"></span>
              <span class="term-title">qnxuser@qnx • Demo C / R5 Fault Injection</span>
            </div>
            <pre class="term-pre"><span class="t-prompt">$</span> sudo /tmp/rov/supervisor --scenario demo_c \\
    --rate-hz 200 --steps 2400 --prio 20 \\
    <span class="t-err">--fault-test --kill-delay-ms 3000 --kill-target dob</span>

<span class="t-dim">[t = 0.0 s]</span> 5 QNX processes ready (SCHED_FIFO prio=20)
<span class="t-warn">[t = 2.0 s]</span> Ocean current pulse active [2.0 s – 7.0 s]
<span class="t-err">[t = 3.0 s] SIGKILL → dob_node (old_pid=1753117)</span>
<span class="t-hi">[t = 3.0 s]</span> plant_sim MsgSend() → ESRCH → safe fallback</pre>
          </div>
          <div class="iso-grid">
            <div class="iso-node iso-dead">
              <div class="iso-head"><span>dob_node</span><span class="iso-pill err">SIGKILL @ 3.0 s</span></div>
              <div class="iso-sub">PID 1753117 • Isolated MMU Address Space</div>
              <div class="iso-foot">Terminated cleanly — zero memory corruption to peers</div>
            </div>
            <div class="iso-row-3">
              <div class="iso-node iso-ok"><div class="iso-head"><span>plant_sim</span><span class="iso-pill ok">ALIVE</span></div><div class="iso-sub">200 Hz loop uninterrupted</div></div>
              <div class="iso-node iso-ok"><div class="iso-head"><span>ctrl_node</span><span class="iso-pill ok">ALIVE</span></div><div class="iso-sub">6-DoF control active</div></div>
              <div class="iso-node iso-ok"><div class="iso-head"><span>alloc_node</span><span class="iso-pill ok">ALIVE</span></div><div class="iso-sub">QP thruster solver active</div></div>
            </div>
          </div>
        </div>""",
        caption_bar("At 3 seconds—mid current pulse—supervisor", "sends SIGKILL to dob_node.")
    ))

    # BEAT 08 — Demo 2b (Demo C / R5): Real CSV Step-Time Trace & 7.017 ms Respawn
    beats.append(frame_shell(
        "08", "1:37.27 – 1:54.45 (17.18 s) | Src 01:45.30–02:02.95 (-0.47 s Flub #1) | Real demo_c_fault.csv | Wipe #3 at exit",
        qemu_badge,
        '<span class="txt-teal">0 Crashes</span>, 5-Tick Fallback &amp; <span class="txt-cyan">7.0 ms</span> Watchdog Respawn',
        f"""
        <div class="democ-layout">
          <div class="kpi-row-4">
            <div class="mini-kpi kpi-teal"><span>DEADLINE MISSES</span><strong class="txt-teal">0 / 2,400</strong></div>
            <div class="mini-kpi kpi-amber"><span>SAFE FALLBACK</span><strong class="txt-amber">5 ticks</strong></div>
            <div class="mini-kpi kpi-cyan"><span>KILL → READY</span><strong class="txt-cyan">7.017 ms</strong></div>
            <div class="mini-kpi kpi-teal"><span>AUTO-RECONNECT</span><strong class="txt-teal">1 (name_open)</strong></div>
          </div>
          <div class="chart-card">{build_democ_trace_svg(democ)}</div>
          <div class="watchdog-strip">
            <span class="mono-inline txt-cyan">[supervisor R5/watchdog]</span>
            <span>All 3 workers verified (0 misses, emulated):</span>
            <span class="w-pill">dob_node <strong>7.017 ms</strong> (5 ticks)</span>
            <span class="w-pill">alloc_node <strong>6.909 ms</strong> (4 ticks)</span>
            <span class="w-pill">ctrl_node <strong>7.328 ms</strong> (4 ticks)</span>
          </div>
        </div>""",
        caption_bar("Our waitpid watchdog respawns dob_node", "in 7 ms, and IPC automatically reconnects.")
    ))

    # BEAT 09 — Closed-Loop Proof (S2 Current Pulse & S4 Thruster T0 Failure)
    beats.append(frame_shell(
        "09", "1:54.45 – 2:14.77 (20.32 s) | Src 02:03.68–02:24.77 (-0.77 s Flub #2) | Real Demo A & B CSVs",
        '<span class="badge badge-teal">100 Paired Monte Carlo Seeds</span><span class="badge badge-amber">Simulation Only</span>',
        'Closed-Loop Proof: <span class="txt-cyan">Current Pulses</span> &amp; <span class="txt-teal">Thruster Failure</span>',
        f"""
        <div class="split-2">
          <div class="proof-card">
            <div class="proof-head">
              <div><div class="card-kicker txt-cyan">DEMO A / S2 • OCEAN CURRENT PULSES</div><div class="proof-title">Position Tracking Error</div></div>
              <div class="proof-stat txt-cyan">99 / 100<small>99.0% Wins</small></div>
            </div>
            <div class="proof-svg">{build_demo_a_svg(cl)}</div>
          </div>
          <div class="proof-card">
            <div class="proof-head">
              <div><div class="card-kicker txt-teal">DEMO B / S4 • THRUSTER T0 FAILURE</div><div class="proof-title">Post-Fault Attitude Error</div></div>
              <div class="proof-stat txt-teal">0.0000<small>rad • 0 Div.</small></div>
            </div>
            <div class="proof-svg">{build_demo_b_svg(cl)}</div>
          </div>
        </div>
        <div class="footnote-line">Self-made 6-DoF ROV plant (not validated against real vehicle) • Verified across 900 Monte Carlo rows: 0 bound violations, 0 NaNs.</div>""",
        caption_bar("QP + DOB beats naive clipping in 99/100 runs", "and keeps 0 attitude error when T0 dies.")
    ))

    # BEAT 10 — M4 SciPy BVLS & R6 Host-vs-QNX Parity (Full-Screen, hides 02:30 hand)
    parity_rows = "".join(
        f'<tr><td class="mono-inline txt-cyan nowrap">{s["id"]}</td><td>{html.escape(s["label"])}</td><td class="mono-inline nowrap">{s["pos_rmse_m"]} m</td><td class="mono-inline txt-teal nowrap"><strong>{s["diff"]}</strong></td></tr>'
        for s in mp["r6_scenarios"]
    )
    beats.append(frame_shell(
        "10", "2:14.77 – 2:29.16 (14.39 s) | Src 02:24.77–02:40.30 (-1.14 s Flub #3) | Full-Screen (hides 02:30 hand)",
        '<span class="badge badge-cyan">Layer 1 Math (M4)</span><span class="badge badge-teal">Layer 4 Parity (R6)</span>',
        'SciPy Reference Check &amp; <span class="txt-teal">8-Decimal QNX Parity</span>',
        f"""
        <div class="split-2">
          <div class="hero-proof-card card-cyan">
            <div class="card-kicker txt-cyan">M4 • ALLOCATOR VS SCIPY BVLS (10,000 CASES)</div>
            <div class="giant-num txt-cyan">5.588 × 10<sup>-9</sup></div>
            <div class="hero-sub">Max objective gap vs <span class="mono-inline">scipy.optimize.lsq_linear</span> (threshold &lt; 1e-6 • PASS)</div>
            <div class="sub-metrics">
              <div><span>R1b Adversarial (100k cases)</span><strong class="nowrap">max 13 iters • 0 non-conv.</strong></div>
              <div class="tiny-note">Empirical maximum only — not a formal WCET bound.</div>
            </div>
          </div>
          <div class="hero-proof-card card-teal">
            <div class="card-kicker txt-teal">R6 • SINGLE-PROCESS HOST VS 4-PROCESS QNX</div>
            <div class="giant-num txt-teal">Δ = 0.00000000</div>
            <table class="parity-tbl">
              <thead><tr><th>Case</th><th>Scenario (200 Hz)</th><th>Pos RMSE</th><th>Delta</th></tr></thead>
              <tbody>{parity_rows}</tbody>
            </table>
          </div>
        </div>""",
        caption_bar("Objective gap is 5.6 × 10⁻⁹ vs SciPy BVLS,", "matching host to 8 decimal places on QNX.")
    ))

    # BEAT 11 — Open-Source Verification, Colab & Codelab + Presenter PiP Returns
    beats.append(frame_shell(
        "11", "2:29.16 – 2:38.04 (8.88 s) | Src 02:40.92–02:49.80 | Presenter PiP RETURNS (exits before 02:51 flub)",
        '<span class="badge badge-teal">100% Open-Source</span><span class="badge badge-cyan">Reproducible</span>',
        'Auditable Suite, <span class="txt-cyan">Colab</span> &amp; Step-by-Step <span class="txt-teal">QNX Codelab</span>',
        """
        <div class="grid-pip-left">
          <div class="pillar-stack">
            <div class="pillar-card">
              <div class="pillar-tag txt-cyan">docs/VERIFICATION.md</div>
              <div class="pillar-title">4-Layer V&amp;V40-Adapted Verification Matrix</div>
              <div class="pillar-copy">Frozen thresholds across Math (M1–M6), Plant (P1–P3), Monte Carlo (S1–S5) &amp; QNX Layer 4 (R1a–R7)</div>
            </div>
            <div class="pillar-card">
              <div class="pillar-tag txt-amber">tools/montecarlo_s1_s5_colab.ipynb</div>
              <div class="pillar-title">1-Click Google Colab Reproducibility Notebook</div>
              <div class="pillar-copy">Compiles src/core/*.c directly, runs all 100 paired seeds &amp; plots distributions</div>
            </div>
            <div class="pillar-card">
              <div class="pillar-tag txt-teal">docs/CODELAB.md</div>
              <div class="pillar-title">7-Step QNX 8.0 Developer Codelab</div>
              <div class="pillar-copy">From zero-heap C11 &amp; qcc cross-compile to SCHED_FIFO stress &amp; live SIGKILL recovery</div>
            </div>
          </div>
        </div>""",
        caption_bar("Our V&V40 suite, Google Colab notebook,", "and step-by-step QNX 8.0 Codelab—"),
        pip_card("PRESENTER")
    ))

    # BEAT 12 — Open-Source Quickstart & Closing (Full-Screen, PiP OFF before Flub #4)
    beats.append(frame_shell(
        "12", "2:38.04 – 2:41.84 (3.80 s) | Src 02:49.80–02:54.00 (-0.40 s Flub #4, incl. 0.40 s tail hold) | PiP OFF",
        '<span class="badge badge-teal">Zero External Deps</span><span class="badge badge-cyan">C11 + QNX SDP 8.0</span>',
        'Open-Source &amp; <span class="txt-teal">Reproducible</span> End-to-End',
        """
        <div class="closing-wrap">
          <div class="terminal-card closing-term">
            <div class="term-bar">
              <span class="t-dot r"></span><span class="t-dot y"></span><span class="t-dot g"></span>
              <span class="term-title">Quickstart Reproduction</span>
            </div>
            <pre class="term-pre"><span class="t-prompt">$</span> git clone https://github.com/Teaquilla/qnx-rov-6dof-control.git
<span class="t-prompt">$</span> make all &amp;&amp; make test &amp;&amp; make mc          <span class="t-dim"># Layers 1–3 on Host</span>
<span class="t-prompt">$</span> make -f Makefile.qnx all                  <span class="t-dim"># 5 QNX 8.0 ELF binaries</span>
<span class="t-prompt">$</span> bash tools/run_qnx_bench.sh               <span class="t-dim"># Layer 4 QEMU benchmarks</span></pre>
          </div>
          <div class="check-pills">
            <div class="c-pill">✓ 0 Compiler Warnings</div>
            <div class="c-pill">✓ 900 MC Episodes Verified</div>
            <div class="c-pill">✓ 0 Bound Violations / NaNs</div>
          </div>
        </div>""",
        caption_bar("—is open-source and reproducible.", "Thank you for watching!")
    ))

    # BEAT 13 — Branded End Card (3.50 s)
    beats.append(frame_shell(
        "13", "2:41.84 – 2:45.34 (3.50 s) | Generated Branded End Card (Voice Finished 0.40 s Prior)",
        '<span class="badge badge-cyan">QNX 8.0 • OPEN SOURCE</span>',
        '',
        """
        <div class="endcard">
          <div class="end-track">QNX GLOBAL HACKATHON 2026 &nbsp;•&nbsp; ROBOTICS &amp; MEDICAL TRACK</div>
          <div class="end-title">Deterministic 6-DoF ROV Control<br/><span class="txt-cyan">on QNX 8.0</span></div>
          <div class="end-tagline">Zero-heap C11 6-DoF ROV controller split into 5 QNX 8.0 microkernel processes with live fault recovery.</div>
          <div class="end-repo">github.com/Teaquilla/qnx-rov-6dof-control</div>
          <div class="end-disc">Simulated 6-DoF ROV plant (not validated against real hardware) &nbsp;•&nbsp; QNX 8.0 QEMU timing metrics are emulated, not bare-metal.</div>
        </div>""",
        "",
        "",
        "stage-endcard"
    ))

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Phase 1 Still-Frame Storyboard — QNX 8.0 6-DoF ROV Demo (13 Beats)</title>
<style>
  /* Local Open-Licensed Fonts (SIL OFL 1.1) — Zero Runtime Network Calls */
  @font-face {{ font-family: 'Space Grotesk'; src: url('./assets/fonts/SpaceGrotesk-SemiBold.woff2') format('woff2'); font-weight: 600; font-display: swap; }}
  @font-face {{ font-family: 'Space Grotesk'; src: url('./assets/fonts/SpaceGrotesk-Bold.woff2') format('woff2'); font-weight: 700; font-display: swap; }}
  @font-face {{ font-family: 'Inter'; src: url('./assets/fonts/Inter-Regular.woff2') format('woff2'); font-weight: 400; font-display: swap; }}
  @font-face {{ font-family: 'Inter'; src: url('./assets/fonts/Inter-Medium.woff2') format('woff2'); font-weight: 500; font-display: swap; }}
  @font-face {{ font-family: 'Inter'; src: url('./assets/fonts/Inter-SemiBold.woff2') format('woff2'); font-weight: 600; font-display: swap; }}
  @font-face {{ font-family: 'Inter'; src: url('./assets/fonts/Inter-Bold.woff2') format('woff2'); font-weight: 700; font-display: swap; }}
  @font-face {{ font-family: 'JetBrains Mono'; src: url('./assets/fonts/JetBrainsMono-Regular.woff2') format('woff2'); font-weight: 400; font-display: swap; }}
  @font-face {{ font-family: 'JetBrains Mono'; src: url('./assets/fonts/JetBrainsMono-Medium.woff2') format('woff2'); font-weight: 500; font-display: swap; }}
  @font-face {{ font-family: 'JetBrains Mono'; src: url('./assets/fonts/JetBrainsMono-Bold.woff2') format('woff2'); font-weight: 700; font-display: swap; }}

  :root {{
    --bg-abyss: #050B14;
    --bg-surface: #0B1525;
    --bg-elevated: #112036;
    --border-subtle: rgba(125, 211, 252, 0.18);
    --accent-cyan: #22D3EE;
    --accent-teal: #10B981;
    --accent-amber: #F59E0B;
    --accent-crimson: #F43F5E;
    --text-primary: #F1F5F9;
    --text-secondary: #94A3B8;
    --scale: 0.62;
  }}

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: #02050A;
    color: var(--text-primary);
    font-family: 'Inter', system-ui, sans-serif;
    padding: 36px 24px 80px;
  }}

  .deck-header {{
    max-width: 1220px;
    margin: 0 auto 36px;
    padding: 24px 28px;
    background: #0A1322;
    border: 1px solid var(--border-subtle);
    border-radius: 18px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 16px;
  }}
  .deck-header h2 {{ font-family: 'Space Grotesk', sans-serif; font-size: 26px; letter-spacing: -0.02em; }}
  .deck-header p {{ color: var(--text-secondary); font-size: 14px; margin-top: 4px; }}
  .deck-controls {{ display: flex; gap: 10px; align-items: center; }}
  .deck-btn {{
    background: #112036; color: #E2E8F0; border: 1px solid var(--border-subtle);
    padding: 8px 14px; border-radius: 10px; cursor: pointer; font-family: 'JetBrains Mono', monospace; font-size: 13px;
  }}
  .deck-btn:hover {{ border-color: var(--accent-cyan); color: var(--accent-cyan); }}

  .beat-block {{
    max-width: calc(1920px * var(--scale));
    margin: 0 auto 44px;
  }}
  .beat-meta {{
    display: flex; align-items: center; gap: 14px; margin-bottom: 10px;
    font-family: 'JetBrains Mono', monospace; font-size: 14px;
  }}
  .beat-id {{
    background: rgba(34,211,238,0.16); color: var(--accent-cyan); border: 1px solid rgba(34,211,238,0.4);
    padding: 4px 10px; border-radius: 8px; font-weight: 700;
  }}
  .beat-desc {{ color: #CBD5E1; }}

  .stage-scaler {{
    width: calc(1920px * var(--scale));
    height: calc(1080px * var(--scale));
    overflow: hidden;
    border-radius: 14px;
    border: 1px solid rgba(148,163,184,0.28);
    box-shadow: 0 24px 60px rgba(0,0,0,0.65);
  }}

  /* 1920x1080 Native 1080p Broadcast Stage */
  .stage {{
    width: 1920px;
    height: 1080px;
    transform: scale(var(--scale));
    transform-origin: top left;
    position: relative;
    padding: 56px 98px 220px 98px;
    display: flex;
    flex-direction: column;
    background:
      radial-gradient(1200px 680px at 82% 8%, rgba(34, 211, 238, 0.11), transparent 65%),
      radial-gradient(900px 600px at 14% 92%, rgba(16, 185, 129, 0.08), transparent 62%),
      linear-gradient(rgba(125, 211, 252, 0.032) 1px, transparent 1px),
      linear-gradient(90deg, rgba(125, 211, 252, 0.032) 1px, transparent 1px),
      var(--bg-abyss);
    background-size: 100% 100%, 100% 100%, 64px 64px, 64px 64px, 100% 100%;
    overflow: hidden;
  }}

  /* Optional 5% Safe Margin Guide Overlay (toggleable) */
  .safe-guides {{
    display: none;
    position: absolute;
    inset: 54px 96px;
    border: 2px dashed rgba(245, 158, 11, 0.55);
    pointer-events: none;
    z-index: 50;
  }}
  body.show-safe .safe-guides {{ display: block; }}

  /* Capture mode: 1:1 full 1920x1080 single-beat view for headless verification */
  body.capture-mode {{ padding: 0; background: #000; }}
  body.capture-mode .deck-header, body.capture-mode .beat-meta {{ display: none; }}
  body.capture-mode .beat-block {{ max-width: 1920px; margin: 0; display: none; }}
  body.capture-mode .beat-block.active-capture {{ display: block; }}
  body.capture-mode .stage-scaler {{ width: 1920px; height: 1080px; border: none; border-radius: 0; box-shadow: none; }}
  body.capture-mode .stage {{ transform: none; }}

  .stage-top {{
    display: flex; justify-content: space-between; align-items: center; margin-bottom: 22px;
  }}
  .brand-kicker {{
    font-family: 'JetBrains Mono', monospace; font-size: 24px; font-weight: 600;
    letter-spacing: 0.08em; color: #94A3B8; display: flex; align-items: center; gap: 12px;
  }}
  .brand-kicker .dot {{ width: 12px; height: 12px; border-radius: 50%; background: var(--accent-cyan); box-shadow: 0 0 12px var(--accent-cyan); }}
  .top-right {{ display: flex; gap: 12px; align-items: center; }}
  .badge {{
    font-family: 'JetBrains Mono', monospace; font-size: 22px; font-weight: 600;
    padding: 8px 18px; border-radius: 999px; border: 1px solid transparent;
  }}
  .badge-cyan {{ background: rgba(34,211,238,0.12); color: #67E8F9; border-color: rgba(34,211,238,0.38); }}
  .badge-teal {{ background: rgba(16,185,129,0.14); color: #6EE7B7; border-color: rgba(16,185,129,0.40); }}
  .badge-amber {{ background: rgba(245,158,11,0.14); color: #FCD34D; border-color: rgba(245,158,11,0.42); }}

  .stage-h1 {{
    font-family: 'Space Grotesk', sans-serif; font-size: 62px; font-weight: 700;
    line-height: 1.08; letter-spacing: -0.025em; margin-bottom: 28px; color: var(--text-primary);
  }}
  .txt-cyan {{ color: var(--accent-cyan); }}
  .txt-teal {{ color: var(--accent-teal); }}
  .txt-amber {{ color: var(--accent-amber); }}
  .txt-crimson {{ color: var(--accent-crimson); }}
  .mono-inline {{ font-family: 'JetBrains Mono', monospace; }}

  .stage-body {{ flex: 1; display: flex; flex-direction: column; justify-content: center; gap: 22px; min-height: 0; }}

  /* Layouts */
  .grid-pip-left {{ width: 1330px; display: flex; flex-direction: column; gap: 24px; }}
  .split-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 30px; height: 100%; align-items: stretch; }}
  .split-60-40 {{ display: grid; grid-template-columns: 1.48fr 1fr; gap: 30px; height: 100%; align-items: stretch; }}
  .stack-col {{ display: flex; flex-direction: column; gap: 20px; justify-content: space-between; }}

  /* Cards */
  .card {{
    background: var(--bg-surface); border: 1px solid var(--border-subtle); border-radius: 24px;
    padding: 26px 28px; box-shadow: 0 12px 32px rgba(0,0,0,0.35);
  }}
  .card-cyan {{ border-left: 5px solid var(--accent-cyan); }}
  .card-teal {{ border-left: 5px solid var(--accent-teal); }}
  .card-amber {{ border-top: 4px solid var(--accent-amber); }}
  .card-crimson {{ border-top: 4px solid var(--accent-crimson); }}
  .card-kicker {{ font-family: 'JetBrains Mono', monospace; font-size: 21px; font-weight: 700; letter-spacing: 0.05em; margin-bottom: 10px; }}
  .card-title {{ font-family: 'Space Grotesk', sans-serif; font-size: 36px; font-weight: 700; margin-bottom: 8px; line-height: 1.15; }}
  .card-copy {{ font-size: 25px; color: #CBD5E1; line-height: 1.35; }}

  /* Beat 01 */
  .hazard-row {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 22px; }}
  .mono-crash-banner {{
    background: rgba(244,63,94,0.09); border: 2px solid rgba(244,63,94,0.45);
    border-radius: 24px; padding: 26px 32px; display: flex; align-items: center; justify-content: space-between; gap: 24px;
  }}
  .mono-label {{ font-family: 'JetBrains Mono', monospace; font-size: 22px; color: #FDA4AF; font-weight: 700; margin-bottom: 14px; }}
  .mono-pills {{ display: flex; gap: 12px; flex-wrap: wrap; }}
  .mono-pills span {{
    background: #112036; border: 1px solid rgba(148,163,184,0.28); padding: 10px 18px;
    border-radius: 12px; font-family: 'JetBrains Mono', monospace; font-size: 22px; color: #E2E8F0;
  }}
  .mono-pills span:first-child {{ background: rgba(244,63,94,0.24); border-color: #F43F5E; color: #FECDD3; font-weight: 700; }}
  .mono-arrow {{ font-size: 52px; color: #F43F5E; font-weight: 700; }}
  .mono-fail {{ font-family: 'Space Grotesk', sans-serif; font-size: 36px; font-weight: 700; color: #FDA4AF; line-height: 1.2; text-align: right; }}
  .mono-fail small {{ display: block; font-family: 'Inter', sans-serif; font-size: 23px; font-weight: 500; color: #E2E8F0; margin-top: 6px; }}

  /* Beat 02 */
  .arch-card {{
    background: var(--bg-surface); border: 1px solid var(--border-subtle); border-radius: 24px;
    padding: 18px 22px; height: 540px;
  }}

  /* Terminal Cards */
  .terminal-card {{
    background: #070E1A; border: 1px solid rgba(125,211,252,0.24); border-radius: 24px;
    overflow: hidden; display: flex; flex-direction: column; box-shadow: 0 18px 44px rgba(0,0,0,0.48);
  }}
  .term-bar {{
    background: #0F1D32; padding: 16px 24px; display: flex; align-items: center; gap: 10px;
    border-bottom: 1px solid rgba(125,211,252,0.16);
  }}
  .t-dot {{ width: 14px; height: 14px; border-radius: 50%; display: inline-block; }}
  .t-dot.r {{ background: #F43F5E; }} .t-dot.y {{ background: #F59E0B; }} .t-dot.g {{ background: #10B981; }}
  .term-title {{ margin-left: 10px; font-family: 'JetBrains Mono', monospace; font-size: 22px; color: #94A3B8; }}
  .term-pre {{
    padding: 26px 28px; font-family: 'JetBrains Mono', monospace; font-size: 24px; line-height: 1.56;
    color: #E2E8F0; white-space: pre-wrap; flex: 1;
  }}
  .code-pre {{ font-size: 23px; line-height: 1.52; }}
  .code-hl {{
    display: block; margin: 6px -14px; padding: 8px 14px;
    background: rgba(34,211,238,0.10); border-left: 4px solid #22D3EE; border-radius: 8px;
  }}
  .t-prompt {{ color: #22D3EE; font-weight: 700; }}
  .t-dim {{ color: #64748B; }}
  .t-ok {{ color: #10B981; font-weight: 700; }}
  .t-hi {{ color: #67E8F9; font-weight: 700; }}
  .t-warn {{ color: #FCD34D; font-weight: 700; }}
  .t-err {{ color: #FB7185; font-weight: 700; }}
  .t-kw {{ color: #38BDF8; font-weight: 600; }}

  /* Beat 04 Cadence */
  .cadence-card {{
    background: var(--bg-surface); border: 1px solid var(--border-subtle); border-radius: 24px;
    padding: 28px 30px; height: 100%; display: flex; flex-direction: column; justify-content: space-between;
  }}
  .cadence-step {{ display: flex; gap: 22px; align-items: flex-start; font-size: 27px; line-height: 1.35; }}
  .cadence-step strong {{ font-family: 'JetBrains Mono', monospace; color: #F1F5F9; font-size: 27px; }}
  .cadence-step .muted {{ color: #94A3B8; font-size: 23px; }}
  .step-num {{
    min-width: 58px; height: 58px; border-radius: 16px; background: rgba(34,211,238,0.14);
    border: 1px solid rgba(34,211,238,0.42); color: #22D3EE; font-family: 'Space Grotesk', sans-serif;
    font-size: 28px; font-weight: 700; display: grid; place-items: center;
  }}

  /* Beat 05 KPIs */
  .kpi-card {{
    background: var(--bg-surface); border-radius: 24px; padding: 34px 34px; flex: 1;
    display: flex; flex-direction: column; justify-content: center;
  }}
  .kpi-crimson {{ border: 2px solid rgba(244,63,94,0.45); background: rgba(244,63,94,0.08); }}
  .kpi-label {{ font-family: 'JetBrains Mono', monospace; font-size: 23px; color: #FDA4AF; font-weight: 700; letter-spacing: 0.06em; }}
  .kpi-big {{ font-family: 'Space Grotesk', sans-serif; font-size: 86px; font-weight: 700; line-height: 1.05; margin: 10px 0; font-variant-numeric: tabular-nums; }}
  .kpi-sub {{ font-size: 25px; color: #E2E8F0; }}

  /* Beat 06 R4 */
  .r4-layout {{ display: flex; flex-direction: column; gap: 18px; height: 100%; }}
  .ab-strip {{ display: grid; grid-template-columns: 1fr auto 1.2fr; gap: 20px; align-items: center; }}
  .ab-pill {{
    border-radius: 20px; padding: 18px 26px; display: flex; align-items: baseline; justify-content: space-between; gap: 16px;
  }}
  .ab-bad {{ background: rgba(244,63,94,0.12); border: 1.5px solid rgba(244,63,94,0.45); }}
  .ab-bad strong {{ font-family: 'Space Grotesk', sans-serif; font-size: 38px; color: #FDA4AF; }}
  .ab-good {{ background: rgba(16,185,129,0.14); border: 2px solid rgba(16,185,129,0.55); }}
  .ab-good strong {{ font-family: 'Space Grotesk', sans-serif; font-size: 38px; color: #6EE7B7; }}
  .ab-k {{ font-family: 'JetBrains Mono', monospace; font-size: 23px; color: #CBD5E1; }}
  .ab-pill span:last-child {{ font-family: 'JetBrains Mono', monospace; font-size: 23px; color: #E2E8F0; }}
  .ab-arrow {{ font-size: 46px; color: #22D3EE; font-weight: 700; }}
  .chart-card {{
    background: var(--bg-surface); border: 1px solid var(--border-subtle); border-radius: 24px;
    padding: 16px 24px; flex: 1; min-height: 0;
  }}
  .disclaimer-bar {{
    background: rgba(245,158,11,0.11); border: 1.5px solid rgba(245,158,11,0.45); border-radius: 16px;
    padding: 16px 24px; display: flex; align-items: center; gap: 16px; font-size: 24px; color: #FEF3C7;
  }}
  .disc-icon {{
    min-width: 36px; height: 36px; border-radius: 50%; background: #F59E0B; color: #050B14;
    font-weight: 800; display: grid; place-items: center; font-size: 22px;
  }}

  /* Beat 07 Isolation */
  .iso-grid {{ display: flex; flex-direction: column; gap: 22px; justify-content: center; }}
  .iso-node {{ border-radius: 22px; padding: 24px 26px; background: var(--bg-surface); }}
  .iso-dead {{ border: 2.5px solid #F43F5E; background: rgba(244,63,94,0.11); }}
  .iso-ok {{ border: 2px solid rgba(16,185,129,0.5); background: rgba(16,185,129,0.08); }}
  .iso-head {{ display: flex; justify-content: space-between; align-items: center; font-family: 'JetBrains Mono', monospace; font-size: 32px; font-weight: 700; margin-bottom: 10px; }}
  .iso-pill {{ font-size: 20px; padding: 6px 14px; border-radius: 999px; font-weight: 700; }}
  .iso-pill.err {{ background: #F43F5E; color: #FFF; }}
  .iso-pill.ok {{ background: rgba(16,185,129,0.22); color: #6EE7B7; border: 1px solid #10B981; }}
  .iso-sub {{ font-size: 24px; color: #E2E8F0; }}
  .iso-foot {{ font-size: 22px; color: #FDA4AF; margin-top: 10px; }}
  .iso-row-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; }}
  .iso-row-3 .iso-head {{ font-size: 26px; flex-direction: column; align-items: flex-start; gap: 8px; }}
  .iso-row-3 .iso-sub {{ font-size: 21px; color: #CBD5E1; }}

  /* Beat 08 Demo C */
  .democ-layout {{ display: flex; flex-direction: column; gap: 16px; height: 100%; }}
  .kpi-row-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; }}
  .mini-kpi {{
    background: var(--bg-surface); border: 1.5px solid var(--border-subtle); border-radius: 20px;
    padding: 18px 24px; display: flex; flex-direction: column; gap: 6px;
  }}
  .mini-kpi span {{ font-family: 'JetBrains Mono', monospace; font-size: 20px; color: #94A3B8; font-weight: 600; }}
  .mini-kpi strong {{ font-family: 'Space Grotesk', sans-serif; font-size: 46px; font-weight: 700; font-variant-numeric: tabular-nums; }}
  .kpi-teal {{ border-color: rgba(16,185,129,0.45); }} .kpi-amber {{ border-color: rgba(245,158,11,0.45); }} .kpi-cyan {{ border-color: rgba(34,211,238,0.45); }}
  .watchdog-strip {{
    background: #0B1525; border: 1px solid var(--border-subtle); border-radius: 16px;
    padding: 14px 22px; display: flex; align-items: center; justify-content: space-between; gap: 14px; font-size: 22px; color: #CBD5E1;
  }}
  .w-pill {{ background: #112036; padding: 6px 14px; border-radius: 10px; font-family: 'JetBrains Mono', monospace; font-size: 20px; color: #E2E8F0; }}
  .w-pill strong {{ color: #67E8F9; }}

  /* Beat 09 Closed Loop */
  .proof-card {{
    background: var(--bg-surface); border: 1px solid var(--border-subtle); border-radius: 24px;
    padding: 24px 26px; display: flex; flex-direction: column; gap: 14px;
  }}
  .proof-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; }}
  .proof-title {{ font-family: 'Space Grotesk', sans-serif; font-size: 36px; font-weight: 700; }}
  .proof-stat {{ font-family: 'Space Grotesk', sans-serif; font-size: 56px; font-weight: 700; line-height: 0.95; text-align: right; font-variant-numeric: tabular-nums; }}
  .proof-stat small {{ display: block; font-family: 'JetBrains Mono', monospace; font-size: 21px; color: #CBD5E1; margin-top: 6px; }}
  .proof-svg {{ flex: 1; min-height: 0; }}
  .footnote-line {{ font-size: 22px; color: #94A3B8; text-align: center; font-family: 'Inter', sans-serif; }}

  /* Beat 10 M4 & R6 */
  .hero-proof-card {{
    background: var(--bg-surface); border: 1.5px solid var(--border-subtle); border-radius: 26px;
    padding: 36px 38px; display: flex; flex-direction: column; justify-content: space-between;
  }}
  .giant-num {{ font-family: 'Space Grotesk', sans-serif; font-size: 86px; font-weight: 700; letter-spacing: -0.03em; font-variant-numeric: tabular-nums; margin: 10px 0; }}
  .giant-num sup {{ font-size: 52px; }}
  .hero-sub {{ font-size: 26px; color: #E2E8F0; line-height: 1.4; }}
  .sub-metrics {{
    background: #112036; border-radius: 18px; padding: 20px 24px; margin-top: 20px;
    display: flex; flex-direction: column; gap: 8px; font-size: 24px;
  }}
  .sub-metrics div {{ display: flex; justify-content: space-between; align-items: center; }}
  .sub-metrics span {{ color: #94A3B8; }} .sub-metrics strong {{ font-family: 'JetBrains Mono', monospace; color: #67E8F9; }}
  .tiny-note {{ font-size: 20px; color: #FCD34D !important; }}
  .parity-tbl {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 21px; }}
  .parity-tbl th {{ text-align: left; color: #94A3B8; padding: 10px 8px; border-bottom: 1px solid rgba(148,163,184,0.28); font-family: 'JetBrains Mono', monospace; font-size: 19px; }}
  .parity-tbl td {{ padding: 14px 8px; border-bottom: 1px solid rgba(148,163,184,0.14); color: #E2E8F0; }}
  .nowrap {{ white-space: nowrap; }}

  /* Beat 11 Pillars */
  .pillar-stack {{ display: flex; flex-direction: column; gap: 22px; }}
  .pillar-card {{
    background: var(--bg-surface); border: 1px solid var(--border-subtle); border-radius: 22px;
    padding: 26px 30px;
  }}
  .pillar-tag {{ font-family: 'JetBrains Mono', monospace; font-size: 22px; font-weight: 700; margin-bottom: 8px; }}
  .pillar-title {{ font-family: 'Space Grotesk', sans-serif; font-size: 36px; font-weight: 700; margin-bottom: 6px; }}
  .pillar-copy {{ font-size: 24px; color: #CBD5E1; }}

  /* Beat 12 Closing */
  .closing-wrap {{ display: flex; flex-direction: column; gap: 28px; justify-content: center; height: 100%; }}
  .closing-term .term-pre {{ font-size: 28px; line-height: 1.75; }}
  .check-pills {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px; }}
  .c-pill {{
    background: rgba(16,185,129,0.12); border: 1.5px solid rgba(16,185,129,0.45); border-radius: 18px;
    padding: 22px 26px; text-align: center; font-family: 'Space Grotesk', sans-serif; font-size: 32px; font-weight: 700; color: #6EE7B7;
  }}

  /* Beat 13 End Card */
  .stage-endcard {{ padding-bottom: 90px; }}
  .endcard {{
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; gap: 28px; height: 100%;
  }}
  .end-track {{
    font-family: 'JetBrains Mono', monospace; font-size: 26px; font-weight: 700; letter-spacing: 0.12em;
    color: #67E8F9; background: rgba(34,211,238,0.10); border: 1px solid rgba(34,211,238,0.36);
    padding: 12px 28px; border-radius: 999px;
  }}
  .end-title {{ font-family: 'Space Grotesk', sans-serif; font-size: 84px; font-weight: 700; line-height: 1.06; letter-spacing: -0.03em; }}
  .end-tagline {{ font-size: 36px; color: #CBD5E1; max-width: 1240px; line-height: 1.38; }}
  .end-repo {{
    font-family: 'JetBrains Mono', monospace; font-size: 38px; font-weight: 700; color: #F1F5F9;
    background: #0B1525; border: 2px solid var(--accent-cyan); padding: 20px 44px; border-radius: 20px;
    box-shadow: 0 0 40px rgba(34,211,238,0.18);
  }}
  .end-disc {{ font-size: 23px; color: #94A3B8; margin-top: 10px; }}

  /* Presenter PiP Card (Beats 01, 02, 11 ONLY — cropped 1:1 from 1440x1080 active webcam) */
  .pip-card {{
    position: absolute;
    right: 98px;
    bottom: 222px;
    width: 344px;
    height: 344px;
    border-radius: 32px;
    overflow: hidden;
    border: 3px solid rgba(34,211,238,0.55);
    box-shadow: 0 24px 60px rgba(0,0,0,0.65), 0 0 0 1px rgba(255,255,255,0.08);
    background: #0B1525;
  }}
  .pip-card img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  .pip-tag {{
    position: absolute; left: 16px; bottom: 16px;
    background: rgba(5,11,20,0.82); border: 1px solid rgba(34,211,238,0.45);
    color: #67E8F9; font-family: 'JetBrains Mono', monospace; font-size: 18px; font-weight: 700;
    padding: 6px 14px; border-radius: 999px;
  }}

  /* Burned-in Caption Safe Bar (42px Inter, max 2 lines, inside 5% safe zone) */
  .caption-wrap {{
    position: absolute; left: 98px; right: 98px; bottom: 54px;
    display: flex; justify-content: center; pointer-events: none;
  }}
  .caption-box {{
    background: rgba(5, 11, 20, 0.90);
    border: 1px solid rgba(148, 163, 184, 0.28);
    padding: 10px 26px;
    border-radius: 16px;
    font-family: 'Inter', sans-serif;
    font-size: 40px;
    font-weight: 600;
    line-height: 1.22;
    color: #F8FAFC;
    text-align: center;
    box-shadow: 0 10px 28px rgba(0,0,0,0.55);
  }}
</style>
</head>
<body>
  <div class="deck-header">
    <div>
      <h2>Phase 1 Still-Frame Storyboard — QNX 8.0 6-DoF ROV Demo (13 Beats)</h2>
      <p>Target Runtime: <strong>02:45.34</strong> (&lt; 3:00 cap) &nbsp;•&nbsp; Deep-Sea Telemetry Dark &nbsp;•&nbsp; Local OFL Fonts &nbsp;•&nbsp; Verbatim CSV SVG Charts &nbsp;•&nbsp; PiP in Beats 01, 02, 11 only</p>
    </div>
    <div class="deck-controls">
      <button class="deck-btn" onclick="document.body.classList.toggle('show-safe')">Toggle 5% Safe Margins</button>
      <button class="deck-btn" onclick="document.documentElement.style.setProperty('--scale','0.5')">50%</button>
      <button class="deck-btn" onclick="document.documentElement.style.setProperty('--scale','0.62')">62%</button>
      <button class="deck-btn" onclick="document.documentElement.style.setProperty('--scale','0.85')">85%</button>
    </div>
  </div>

  {''.join(beats)}

  <script>
    const params = new URLSearchParams(window.location.search);
    const beat = params.get('beat');
    if (beat) {{
      document.body.classList.add('capture-mode');
      const el = document.getElementById('beat-' + beat);
      if (el) el.classList.add('active-capture');
    }}
    if (params.get('safe') === '1') {{
      document.body.classList.add('show-safe');
    }}
  </script>
</body>
</html>
"""
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Wrote 13-beat storyboard -> {OUT_HTML} ({len(page)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
