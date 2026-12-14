#!/usr/bin/env python3
"""
Hallmark Midnight v2 — 1280x720 Thumbnail Generator (QNX 8.0 6-DoF ROV Demo).

Generates video/thumbnail_v2.html using verified telemetry from
video/data/verified_telemetry.json and bundled MonaSans-Variable.woff2, then
renders video/qnx-rov-thumbnail-v2.png at exact 1280x720 via headless Chrome
(100% offline, Zero-Leak compliant, preserves v1 thumbnail intact).
"""

import json
import os
from pathlib import Path
import subprocess
import sys

VIDEO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH = os.path.join(VIDEO_DIR, "data", "verified_telemetry.json")
HTML_PATH = os.path.join(VIDEO_DIR, "thumbnail_v2.html")
OUT_PNG = os.path.join(VIDEO_DIR, "qnx-rov-thumbnail-v2.png")


def build_html(data: dict) -> str:
    r4 = data["r4"]
    bins = r4["hist_fifo_stress_0_200us"][:22]
    max_c = max(b["count"] for b in bins) or 1.0
    bw = 416.0 / len(bins)
    bars = []
    for i, b in enumerate(bins):
        bh = max(2.0, (b["count"] / max_c) * 124.0)
        x = 12.0 + i * bw + 1.5
        y = 148.0 - bh
        cls = "svg-bar-main" if i <= 5 else "svg-bar-ref"
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(4.0, bw - 3.0):.1f}" '
            f'height="{bh:.1f}" class="{cls}"/>'
        )
    p50_x = 12.0 + (16.01 / 110.0) * 416.0

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1280, height=720" />
  <meta name="description" content="Deterministic 6-DoF ROV flight control on QNX 8.0 with zero SCHED_FIFO deadline misses under 20 CPU stressors." />
  <title>QNX 8.0 6-DoF ROV Control, Midnight Thumbnail</title>
  <style>
    /* Hallmark · shape: Stat-Led · genre: atmospheric · theme: Midnight (by request) · job: try · draw: fixed-thumb-1280
     * hero: Settled · nav: folio · footer: disclosure · imagery: R4 latency histogram · signature: monumental 0 / 3,000 FIFO proof figure
     * axes: dark/grotesk-sans/cool · posture: committed · contrast: pass · fold: pass · v2.0.0 */
    /* Hallmark · pre-emit critique: P5 H5 E5 S5 R5 V5 · weakest: none, cut stacked cards, neon grid, warm pills, and eyebrow chrome to keep one figure and one chart */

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
      --space-lg: 24px;
      --space-xl: 40px;
      --space-2xl: 64px;
      --thumb-pad-x: 64px;
      --thumb-pad-y: 52px;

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
      width: 1280px;
      height: 720px;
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
      width: 1280px;
      height: 720px;
      overflow: hidden;
      padding: var(--thumb-pad-y) var(--thumb-pad-x);
      background: var(--color-paper);
      display: grid;
      grid-template-columns: minmax(0, 620px) minmax(0, 1fr);
      gap: var(--space-2xl);
      align-items: stretch;
    }}

    .left {{
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      min-width: 0;
    }}

    .folio {{
      padding-bottom: var(--space-sm);
      border-bottom: var(--rule-hair) solid var(--color-rule);
      display: flex;
      justify-content: space-between;
      font-size: 18px;
      font-weight: 500;
      color: var(--color-ink-2);
    }}

    .folio-sub {{
      font-weight: 400;
      color: var(--color-muted);
    }}

    .hero-copy {{
      display: flex;
      flex-direction: column;
      gap: var(--space-lg);
    }}

    h1 {{
      margin: 0;
      font-family: var(--font-display);
      font-size: 68px;
      font-weight: var(--display-weight);
      font-stretch: var(--display-stretch);
      font-synthesis: none;
      letter-spacing: var(--tracking-display);
      line-height: 1.02;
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
      line-height: 1.42;
      color: var(--color-ink-2);
      max-width: 34ch;
    }}

    .foot {{
      padding-top: var(--space-sm);
      border-top: var(--rule-hair) solid var(--color-rule);
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      font-size: 16px;
      font-weight: 400;
      color: var(--color-muted);
      font-variant-numeric: tabular-nums;
    }}

    .foot-repo {{
      font-weight: 500;
      color: var(--color-ink-2);
    }}

    /* Right single stepped-lightness instrument plate (zero nested cards) */
    .plate {{
      background: var(--color-paper-2);
      border-radius: var(--radius-card);
      padding: var(--space-xl);
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: var(--space-lg);
      min-width: 0;
    }}

    .fig-block {{
      display: flex;
      flex-direction: column;
      gap: var(--space-xs);
    }}

    .fig-line {{
      display: flex;
      align-items: baseline;
      gap: var(--space-sm);
    }}

    .fig-xl {{
      font-family: var(--font-display);
      font-size: 112px;
      font-weight: var(--display-weight);
      font-stretch: var(--display-stretch);
      font-synthesis: none;
      letter-spacing: var(--tracking-fig);
      line-height: 0.88;
      color: var(--color-ink);
      font-variant-numeric: tabular-nums;
    }}

    .fig-denom {{
      font-size: 34px;
      font-weight: 400;
      color: var(--color-muted);
      font-variant-numeric: tabular-nums;
    }}

    .fig-cap {{
      font-size: 20px;
      font-weight: 400;
      color: var(--color-ink-2);
    }}

    .chart-section {{
      padding-top: var(--space-md);
      border-top: var(--rule-hair) solid var(--color-rule);
      display: flex;
      flex-direction: column;
      gap: var(--space-xs);
    }}

    .chart-hd {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      font-size: 17px;
      color: var(--color-muted);
      font-variant-numeric: tabular-nums;
    }}

    .chart-hd-val {{
      font-weight: 500;
      color: var(--color-accent);
    }}

    .stats-foot {{
      padding-top: var(--space-md);
      border-top: var(--rule-hair) solid var(--color-rule);
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: var(--space-lg);
    }}

    .s-item {{
      display: flex;
      flex-direction: column;
      gap: var(--space-3xs);
    }}

    .s-item + .s-item {{
      padding-left: var(--space-lg);
      border-left: var(--rule-hair) solid var(--color-rule);
    }}

    .s-val {{
      font-family: var(--font-display);
      font-size: 36px;
      font-weight: var(--display-weight);
      font-stretch: var(--display-stretch);
      letter-spacing: var(--tracking-fig);
      line-height: 1.05;
      color: var(--color-ink);
      font-variant-numeric: tabular-nums;
    }}

    .s-key {{
      font-size: 16px;
      font-weight: 500;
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
    <section class="left">
      <div class="folio">
        <span>QNX 8.0 microkernel</span>
        <span class="folio-sub">2026 Robotics track</span>
      </div>
      <div class="hero-copy">
        <h1>Deterministic<br/>6-DoF ROV<br/>control.</h1>
        <div class="meter" aria-hidden="true"></div>
        <p class="lede">Five isolated C11 processes with active-set QP allocation and live SIGKILL recovery.</p>
      </div>
      <div class="foot">
        <span>QEMU emulated timing</span>
        <span class="foot-repo">Teaquilla/qnx-rov-6dof-control</span>
      </div>
    </section>

    <section class="plate" aria-label="Verified QNX 8.0 benchmark highlights">
      <div class="fig-block">
        <div class="fig-line">
          <span class="fig-xl">0</span>
          <span class="fig-denom">/ 3,000</span>
        </div>
        <p class="fig-cap">SCHED_FIFO deadline misses under 20 CPU stressors.</p>
      </div>

      <div class="chart-section">
        <div class="chart-hd">
          <span>R4 3-hop IPC round-trip (200 Hz)</span>
          <span class="chart-hd-val">p50 16.01 μs</span>
        </div>
        <svg viewBox="0 0 440 176" width="100%" height="176" role="img" aria-label="R4 SCHED_FIFO latency histogram">
          <line x1="12" y1="148" x2="428" y2="148" class="svg-grid"/>
          <line x1="12" y1="86" x2="428" y2="86" class="svg-grid"/>
          <line x1="12" y1="24" x2="428" y2="24" class="svg-grid"/>
          {''.join(bars)}
          <line x1="{p50_x:.1f}" y1="16" x2="{p50_x:.1f}" y2="148" class="svg-pin"/>
          <line x1="{p50_x:.1f}" y1="24" x2="{p50_x + 48:.1f}" y2="24" class="svg-pin"/>
          <text x="{p50_x + 56:.1f}" y="29" class="svg-ann">16.01 μs median</text>
          <text x="12" y="168" class="svg-axis">0 μs</text>
          <text x="220" y="168" class="svg-axis" text-anchor="middle">55 μs</text>
          <text x="428" y="168" class="svg-axis" text-anchor="end">110 μs</text>
        </svg>
      </div>

      <div class="stats-foot">
        <div class="s-item">
          <span class="s-val">7.0 ms</span>
          <span class="s-key">SIGKILL respawn</span>
        </div>
        <div class="s-item">
          <span class="s-val">99 / 100</span>
          <span class="s-key">Monte Carlo wins</span>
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
        "--window-size=1280,720",
        "--force-device-scale-factor=1",
        "--virtual-time-budget=2000",
        f"--screenshot={OUT_PNG}",
        file_url,
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0 or not os.path.isfile(OUT_PNG):
        print("Chrome screenshot failed:\n", res.stderr, file=sys.stderr)
        return res.returncode or 1
    print(f"Rendered 1280x720 Midnight thumbnail -> {os.path.relpath(OUT_PNG, VIDEO_DIR)} ({os.path.getsize(OUT_PNG)} B)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
