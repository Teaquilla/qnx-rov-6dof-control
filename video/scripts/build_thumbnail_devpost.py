#!/usr/bin/env python3
"""
Hallmark Midnight v2 — 1200x800 (3:2) Devpost Thumbnail Generator.

Generates video/thumbnail_devpost_3x2.html using verified telemetry from
video/data/verified_telemetry.json and bundled MonaSans-Variable.woff2, then
renders video/qnx-rov-thumbnail-devpost-3x2.png at exact 1200x800 via headless
Chrome (100% offline, Zero-Leak compliant, preserves 16:9 v2 thumbnail intact).
"""

import json
import os
from pathlib import Path
import subprocess
import sys

VIDEO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH = os.path.join(VIDEO_DIR, "data", "verified_telemetry.json")
HTML_PATH = os.path.join(VIDEO_DIR, "thumbnail_devpost_3x2.html")
OUT_PNG = os.path.join(VIDEO_DIR, "qnx-rov-thumbnail-devpost-3x2.png")
CACHE_DIR = os.path.join(VIDEO_DIR, ".cache")


def build_html(data: dict) -> str:
    r4 = data["r4"]
    bins = r4["hist_fifo_stress_0_200us"][:22]
    max_c = max(b["count"] for b in bins) or 1.0
    bw = 416.0 / len(bins)
    bars = []
    for i, b in enumerate(bins):
        bh = max(2.0, (b["count"] / max_c) * 96.0)
        x = 12.0 + i * bw + 1.5
        y = 114.0 - bh
        cls = "svg-bar-main" if i <= 5 else "svg-bar-ref"
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(4.0, bw - 3.0):.1f}" '
            f'height="{bh:.1f}" class="{cls}"/>'
        )
    p50_us = float(r4["sched_fifo_20"]["ipc_rtt_p50_us"])
    p50_x = 12.0 + (p50_us / 110.0) * 416.0
    miss_fifo = int(r4["sched_fifo_20"]["deadline_misses"])
    steps_r4 = int(r4["n_cycles"])
    stressors_r4 = int(r4["stressors"])
    respawn_ms = float(data["demo_c"]["workers"]["dob_node"]["kill_to_ready_ms"])
    s2_wins = int(data["closed_loop"]["s2_wins"])
    s2_n = int(data["closed_loop"]["mc_seeds"])

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1200, height=800" />
  <meta name="description" content="Deterministic 6-DoF ROV control on QNX 8.0 microkernel with zero-heap C11, active-set QP allocation, and live SIGKILL recovery." />
  <title>QNX 8.0 6-DoF ROV Control, Devpost 3:2 Thumbnail</title>
  <style>
    /* Hallmark · shape: Stat-Led · genre: atmospheric · theme: Midnight (by request) · job: try · draw: fixed-thumb-1200x800
     * hero: Settled · nav: none · footer: disclosure · imagery: R4 latency histogram · signature: stacked 3:2 monumental 0 / 3,000 proof plate
     * axes: dark/grotesk-sans/cool · posture: committed · contrast: pass · fold: pass · v2.0.0 */
    /* Hallmark · pre-emit critique: P5 H5 E5 S5 R5 V5 · weakest: none, stacked vertical 3:2 grid with generous 80px/64px margins prevents Devpost gallery cropping while keeping one instrument well and zero nested cards */

    @font-face {{
      font-family: "Mona Sans";
      src: url("assets/fonts/MonaSans-Variable.woff2") format("woff2");
      font-weight: 200 900;
      font-stretch: 75% 125%;
      font-style: normal;
      font-display: swap;
    }}

    :root {{
      color-scheme: dark;
      --space-3xs: 2px;
      --space-2xs: 4px;
      --space-xs: 8px;
      --space-sm: 12px;
      --space-md: 16px;
      --space-20: 20px;
      --space-lg: 24px;
      --space-28: 28px;
      --space-32: 32px;
      --space-xl: 36px;
      --space-2xl: 44px;
      --safe-x: 80px;
      --safe-y: 64px;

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
      --color-bar-ref: oklch(58% 0.1 236 / 0.45);

      --font-display: "Mona Sans", ui-sans-serif, system-ui, sans-serif;
      --font-body: var(--font-display);
      --font-outlier: var(--font-display);
      --radius-card: 0;
      --radius-pill: 0;
      --rule-hair: 1px;
      --meter-h: 2px;
      --tracking-display: -0.018em;
      --tracking-fig: -0.03em;
      --display-weight: 300;
      --display-stretch: 125%;
    }}

    *, *::before, *::after {{ margin: 0; padding: 0; box-sizing: border-box; }}

    html {{
      scrollbar-color: var(--color-muted) var(--color-paper);
    }}

    html, body {{
      width: 1200px;
      height: 800px;
      overflow-x: clip;
      background: var(--color-paper);
      color: var(--color-ink);
      font-family: var(--font-body);
      -webkit-font-smoothing: antialiased;
      caret-color: var(--color-accent);
    }}

    ::selection {{
      background: var(--color-accent-2);
      color: var(--color-ink);
    }}

    :focus-visible {{
      outline: var(--space-3xs) solid var(--color-focus);
      outline-offset: var(--space-3xs);
    }}

    .stage {{
      width: 1200px;
      height: 800px;
      overflow: hidden;
      padding: var(--safe-y) var(--safe-x);
      background: var(--color-paper);
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: var(--space-xl);
    }}

    .hero {{
      display: flex;
      flex-direction: column;
      gap: var(--space-20);
      min-width: 0;
    }}

    h1 {{
      margin: 0;
      font-family: var(--font-display);
      font-size: 66px;
      font-weight: var(--display-weight);
      font-stretch: var(--display-stretch);
      font-synthesis: none;
      letter-spacing: var(--tracking-display);
      line-height: 1.03;
      color: var(--color-ink);
      overflow-wrap: break-word;
      min-width: 0;
      text-wrap: balance;
    }}

    .meter {{
      width: 112px;
      height: var(--meter-h);
      background: var(--color-accent);
    }}

    .lede {{
      font-size: 24px;
      font-weight: 400;
      line-height: 1.38;
      color: var(--color-ink-2);
      max-width: 60ch;
    }}

    /* Single stepped-lightness instrument well (zero nested cards) */
    .plate {{
      background: var(--color-paper-2);
      border-radius: var(--radius-card);
      padding: var(--space-xl);
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: var(--space-28);
      flex: 1 1 auto;
      min-height: 0;
      min-width: 0;
    }}

    .plate-top {{
      display: grid;
      grid-template-columns: minmax(0, 1.04fr) minmax(0, 1fr);
      gap: var(--space-2xl);
      align-items: center;
      min-width: 0;
    }}

    .fig-block {{
      display: flex;
      flex-direction: column;
      gap: var(--space-sm);
      min-width: 0;
    }}

    .fig-line {{
      display: flex;
      align-items: baseline;
      gap: var(--space-sm);
      white-space: nowrap;
    }}

    .fig-xl {{
      font-family: var(--font-display);
      font-size: 118px;
      font-weight: var(--display-weight);
      font-stretch: var(--display-stretch);
      font-synthesis: none;
      letter-spacing: var(--tracking-fig);
      line-height: 0.86;
      color: var(--color-ink);
      font-variant-numeric: tabular-nums;
    }}

    .fig-denom {{
      font-family: var(--font-display);
      font-size: 40px;
      font-weight: var(--display-weight);
      font-stretch: var(--display-stretch);
      font-synthesis: none;
      letter-spacing: var(--tracking-fig);
      color: var(--color-muted);
      font-variant-numeric: tabular-nums;
    }}

    .fig-cap {{
      font-size: 22px;
      font-weight: 400;
      line-height: 1.32;
      color: var(--color-ink-2);
    }}

    .chart-block {{
      display: flex;
      flex-direction: column;
      gap: var(--space-sm);
      min-width: 0;
      padding-left: var(--space-xl);
      border-left: var(--rule-hair) solid var(--color-rule);
    }}

    .chart-hd {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      font-size: 18px;
      color: var(--color-muted);
      font-variant-numeric: tabular-nums;
    }}

    .chart-hd-val {{
      font-weight: 500;
      color: var(--color-accent);
    }}

    .plate-foot {{
      padding-top: var(--space-28);
      border-top: var(--rule-hair) solid var(--color-rule);
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) minmax(0, 0.94fr);
      gap: 0;
      align-items: stretch;
    }}

    .s-item {{
      display: flex;
      flex-direction: column;
      justify-content: flex-end;
      gap: var(--space-xs);
      min-width: 0;
    }}

    .s-item + .s-item {{
      padding-left: var(--space-32);
      border-left: var(--rule-hair) solid var(--color-rule);
    }}

    .s-val {{
      font-family: var(--font-display);
      font-size: 46px;
      font-weight: var(--display-weight);
      font-stretch: var(--display-stretch);
      font-synthesis: none;
      letter-spacing: var(--tracking-fig);
      line-height: 1.0;
      color: var(--color-ink);
      font-variant-numeric: tabular-nums;
    }}

    .s-key {{
      font-size: 18px;
      font-weight: 400;
      color: var(--color-muted);
    }}

    .prov-val {{
      font-size: 22px;
      font-weight: 500;
      line-height: 1.25;
      color: var(--color-ink-2);
    }}

    .prov-key {{
      font-size: 17px;
      font-weight: 400;
      color: var(--color-muted);
    }}

    svg {{ display: block; }}
    .svg-grid {{ stroke: var(--color-rule); stroke-width: 1; }}
    .svg-pin {{ stroke: var(--color-rule-2); stroke-width: 1.5; }}
    .svg-bar-main {{ fill: var(--color-accent); }}
    .svg-bar-ref {{ fill: var(--color-bar-ref); }}
    .svg-axis {{ font-family: var(--font-body); font-size: 14px; font-weight: 400; fill: var(--color-muted); font-variant-numeric: tabular-nums; }}
    .svg-ann {{ font-family: var(--font-body); font-size: 15px; font-weight: 500; fill: var(--color-ink); font-variant-numeric: tabular-nums; }}

    @media (prefers-reduced-motion: reduce) {{
      *, *::before, *::after {{ animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }}
    }}
  </style>
</head>
<body>
  <main class="stage">
    <header class="hero">
      <h1>Deterministic 6-DoF<br/>ROV Control</h1>
      <div class="meter" aria-hidden="true"></div>
      <p class="lede">QNX 8.0 microkernel, zero-heap C11, live SIGKILL recovery</p>
    </header>

    <section class="plate" aria-label="Verified QNX 8.0 benchmark highlights">
      <div class="plate-top">
        <div class="fig-block">
          <div class="fig-line">
            <span class="fig-xl">{miss_fifo}</span>
            <span class="fig-denom">/ {steps_r4:,}</span>
          </div>
          <p class="fig-cap">SCHED_FIFO misses, {stressors_r4} CPU stressors</p>
        </div>

        <div class="chart-block">
          <div class="chart-hd">
            <span>R4 3-hop IPC (200 Hz)</span>
            <span class="chart-hd-val">{p50_us:.2f} μs p50</span>
          </div>
          <svg viewBox="0 0 440 138" width="100%" height="138" role="img" aria-label="R4 SCHED_FIFO latency histogram">
            <line x1="12" y1="114" x2="428" y2="114" class="svg-grid"/>
            <line x1="12" y1="66" x2="428" y2="66" class="svg-grid"/>
            <line x1="12" y1="18" x2="428" y2="18" class="svg-grid"/>
            {''.join(bars)}
            <line x1="{p50_x:.1f}" y1="12" x2="{p50_x:.1f}" y2="114" class="svg-pin"/>
            <line x1="{p50_x:.1f}" y1="18" x2="{p50_x + 54:.1f}" y2="18" class="svg-pin"/>
            <text x="{p50_x + 62:.1f}" y="23" class="svg-ann">{p50_us:.2f} μs median</text>
            <text x="12" y="132" class="svg-axis">0 μs</text>
            <text x="220" y="132" class="svg-axis" text-anchor="middle">55 μs</text>
            <text x="428" y="132" class="svg-axis" text-anchor="end">110 μs</text>
          </svg>
        </div>
      </div>

      <div class="plate-foot">
        <div class="s-item">
          <span class="s-val">{respawn_ms:.1f} ms</span>
          <span class="s-key">SIGKILL respawn</span>
        </div>
        <div class="s-item">
          <span class="s-val">{s2_wins} / {s2_n}</span>
          <span class="s-key">Monte Carlo wins</span>
        </div>
        <div class="s-item">
          <span class="prov-val">QEMU emulated</span>
          <span class="prov-key">Verified x86_64 KVM output</span>
        </div>
      </div>
    </section>
  </main>
</body>
</html>
"""


def main() -> int:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    with open(HTML_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(build_html(data))
    print(f"Wrote {os.path.relpath(HTML_PATH, VIDEO_DIR)}")

    tmp_dir = os.path.join(CACHE_DIR, "tmp")
    profile_dir = os.path.join(CACHE_DIR, "chrome_thumb_devpost")
    os.makedirs(tmp_dir, exist_ok=True)
    os.makedirs(profile_dir, exist_ok=True)

    env = os.environ.copy()
    env["TEMP"] = tmp_dir
    env["TMP"] = tmp_dir

    chrome = os.environ.get(
        "HYPERFRAMES_BROWSER_PATH",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    )
    file_url = Path(HTML_PATH).as_uri()
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        f"--user-data-dir={profile_dir}",
        "--window-size=1200,800",
        "--force-device-scale-factor=1",
        "--virtual-time-budget=2000",
        f"--screenshot={OUT_PNG}",
        file_url,
    ]
    res = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0 or not os.path.isfile(OUT_PNG):
        print("Chrome screenshot failed:\n", res.stderr, file=sys.stderr)
        return res.returncode or 1
    size_b = os.path.getsize(OUT_PNG)
    print(f"Rendered 1200x800 Midnight Devpost 3:2 thumbnail -> {os.path.relpath(OUT_PNG, VIDEO_DIR)} ({size_b} B)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
