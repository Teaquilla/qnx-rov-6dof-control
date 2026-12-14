#!/usr/bin/env python3
"""
Phase 5 — Branded 1280x720 Thumbnail Generator (QNX 8.0 6-DoF ROV Hackathon Demo).

Generates video/thumbnail.html using verified numbers from video/data/verified_telemetry.json
and local OFL fonts under video/assets/fonts/, then renders video/qnx-rov-thumbnail.png
at exact 1280x720 via headless Chrome (100% offline, Zero-Leak compliant).
"""

import json
import os
from pathlib import Path
import subprocess
import sys

VIDEO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH = os.path.join(VIDEO_DIR, "data", "verified_telemetry.json")
HTML_PATH = os.path.join(VIDEO_DIR, "thumbnail.html")
OUT_PNG = os.path.join(VIDEO_DIR, "qnx-rov-thumbnail.png")


def build_html(data: dict) -> str:
    r4 = data["r4"]
    bins = r4["hist_fifo_stress_0_200us"][:22]
    max_c = max(b["count"] for b in bins) or 1.0
    bw = 376.0 / len(bins)
    bars = []
    for i, b in enumerate(bins):
        bh = max(3.0, (b["count"] / max_c) * 116.0)
        x = 24.0 + i * bw
        y = 148.0 - bh
        fill = "#10B981" if i <= 4 else "rgba(34,211,238,0.68)"
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(4.0, bw - 3.5):.1f}" '
            f'height="{bh:.1f}" rx="3" fill="{fill}"/>'
        )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1280, height=720" />
  <title>QNX 8.0 6-DoF ROV — Thumbnail</title>
  <style>
    @font-face {{
      font-family: "Space Grotesk";
      src: url("assets/fonts/SpaceGrotesk-SemiBold.woff2") format("woff2");
      font-weight: 600;
    }}
    @font-face {{
      font-family: "Space Grotesk";
      src: url("assets/fonts/SpaceGrotesk-Bold.woff2") format("woff2");
      font-weight: 700;
    }}
    @font-face {{
      font-family: "Inter";
      src: url("assets/fonts/Inter-Medium.woff2") format("woff2");
      font-weight: 500;
    }}
    @font-face {{
      font-family: "Inter";
      src: url("assets/fonts/Inter-SemiBold.woff2") format("woff2");
      font-weight: 600;
    }}
    @font-face {{
      font-family: "JetBrains Mono";
      src: url("assets/fonts/JetBrainsMono-Medium.woff2") format("woff2");
      font-weight: 500;
    }}
    @font-face {{
      font-family: "JetBrains Mono";
      src: url("assets/fonts/JetBrainsMono-Bold.woff2") format("woff2");
      font-weight: 700;
    }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    html, body {{
      width: 1280px;
      height: 720px;
      overflow: hidden;
      background: #050B14;
      color: #F1F5F9;
      font-family: "Inter", sans-serif;
    }}
    .stage {{
      position: relative;
      width: 1280px;
      height: 720px;
      padding: 46px 64px 44px 64px;
      background:
        radial-gradient(ellipse 72% 68% at 14% 12%, rgba(34, 211, 238, 0.14), transparent 62%),
        radial-gradient(ellipse 68% 64% at 88% 85%, rgba(16, 185, 129, 0.13), transparent 62%),
        linear-gradient(155deg, #050B14 0%, #071222 55%, #050D19 100%);
      display: grid;
      grid-template-columns: 636px 1fr;
      gap: 38px;
      align-items: center;
    }}
    .grid-bg {{
      position: absolute;
      inset: 0;
      opacity: 0.045;
      background-image:
        linear-gradient(rgba(125, 211, 252, 1) 1px, transparent 1px),
        linear-gradient(90deg, rgba(125, 211, 252, 1) 1px, transparent 1px);
      background-size: 48px 48px;
      pointer-events: none;
    }}
    .top-rail {{
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      height: 5px;
      background: linear-gradient(90deg, #22D3EE 0%, #10B981 60%, rgba(16, 185, 129, 0.15) 100%);
    }}
    .left {{
      position: relative;
      z-index: 2;
      display: flex;
      flex-direction: column;
      gap: 24px;
    }}
    .eyebrow {{
      display: inline-flex;
      align-items: center;
      gap: 10px;
      width: fit-content;
      padding: 8px 18px;
      border-radius: 999px;
      background: rgba(34, 211, 238, 0.12);
      border: 1.5px solid rgba(34, 211, 238, 0.45);
      font-family: "JetBrains Mono", monospace;
      font-size: 18px;
      font-weight: 700;
      letter-spacing: 0.10em;
      color: #67E8F9;
    }}
    .dot {{
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: #22D3EE;
      box-shadow: 0 0 12px #22D3EE;
    }}
    .title {{
      font-family: "Space Grotesk", sans-serif;
      font-size: 68px;
      font-weight: 700;
      line-height: 1.05;
      letter-spacing: -0.03em;
      color: #F8FAFC;
    }}
    .cyan {{ color: #22D3EE; }}
    .teal {{ color: #10B981; }}
    .sub {{
      font-size: 24px;
      font-weight: 500;
      line-height: 1.4;
      color: #CBD5E1;
    }}
    .kpis {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 16px;
      margin-top: 6px;
    }}
    .kpi {{
      background: rgba(11, 21, 37, 0.92);
      border: 1.5px solid rgba(125, 211, 252, 0.22);
      border-radius: 16px;
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
      gap: 4px;
      box-shadow: 0 12px 28px rgba(0, 0, 0, 0.42);
    }}
    .kpi-t {{ border-color: rgba(16, 185, 129, 0.55); }}
    .kpi-c {{ border-color: rgba(34, 211, 238, 0.55); }}
    .kpi-v {{
      font-family: "Space Grotesk", sans-serif;
      font-size: 36px;
      font-weight: 700;
      line-height: 1.08;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }}
    .kpi-l {{
      font-family: "JetBrains Mono", monospace;
      font-size: 14px;
      font-weight: 700;
      letter-spacing: 0.06em;
      color: #94A3B8;
      text-transform: uppercase;
    }}
    .foot {{
      display: flex;
      align-items: center;
      gap: 14px;
      margin-top: 4px;
      font-family: "JetBrains Mono", monospace;
      font-size: 16px;
      color: #94A3B8;
    }}
    .foot-tag {{
      padding: 4px 12px;
      border-radius: 8px;
      background: rgba(245, 158, 11, 0.14);
      border: 1px solid rgba(245, 158, 11, 0.48);
      color: #FCD34D;
      font-weight: 700;
    }}
    .right {{
      position: relative;
      z-index: 2;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }}
    .card {{
      background: rgba(11, 21, 37, 0.94);
      border: 1.5px solid rgba(125, 211, 252, 0.24);
      border-radius: 20px;
      padding: 20px 22px;
      box-shadow: 0 20px 48px rgba(0, 0, 0, 0.52);
    }}
    .card-hd {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 12px;
      font-family: "JetBrains Mono", monospace;
      font-size: 14.5px;
      font-weight: 700;
      letter-spacing: 0.07em;
      color: #94A3B8;
      white-space: nowrap;
    }}
    .pill-ok {{
      padding: 4px 12px;
      border-radius: 999px;
      background: rgba(16, 185, 129, 0.18);
      border: 1px solid #10B981;
      color: #6EE7B7;
      font-size: 13.5px;
      white-space: nowrap;
      flex-shrink: 0;
    }}
    .pill-err {{
      padding: 4px 12px;
      border-radius: 999px;
      background: rgba(244, 63, 94, 0.22);
      border: 1px solid #F43F5E;
      color: #FDA4AF;
      font-size: 13.5px;
      white-space: nowrap;
      flex-shrink: 0;
    }}
  </style>
</head>
<body>
  <div class="stage">
    <div class="top-rail"></div>
    <div class="grid-bg"></div>

    <div class="left">
      <div class="eyebrow"><span class="dot"></span>QNX GLOBAL HACKATHON 2026 • QNX 8.0</div>
      <div class="title">
        Deterministic<br/>
        <span class="cyan">6-DoF ROV</span> Control
      </div>
      <div class="sub">
        Zero-heap C11 • 5 isolated microkernel processes<br/>
        Active-Set QP allocator • live SIGKILL recovery
      </div>
      <div class="kpis">
        <div class="kpi kpi-t">
          <div class="kpi-v teal">0/3,000</div>
          <div class="kpi-l">FIFO Misses</div>
        </div>
        <div class="kpi kpi-c">
          <div class="kpi-v cyan">7.0 ms</div>
          <div class="kpi-l">SIGKILL Respawn</div>
        </div>
        <div class="kpi kpi-c">
          <div class="kpi-v cyan">99 / 100</div>
          <div class="kpi-l">MC Pulse Wins</div>
        </div>
      </div>
      <div class="foot">
        <span class="foot-tag">QEMU EMULATED</span>
        <span>github.com/Teaquilla/qnx-rov-6dof-control</span>
      </div>
    </div>

    <div class="right">
      <!-- Top Hero Card: 5-Process Microkernel IPC + SIGKILL Recovery -->
      <div class="card">
        <div class="card-hd">
          <span>QNX 8.0 IPC RING</span>
          <span class="pill-err">SIGKILL → 7.017 ms</span>
        </div>
        <svg viewBox="0 0 412 184" width="100%" height="184" style="display:block;">
          <defs>
            <marker id="ac" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">
              <path d="M0,0 L7.5,3 L0,6 Z" fill="#22D3EE"/>
            </marker>
            <marker id="at" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">
              <path d="M0,0 L7.5,3 L0,6 Z" fill="#10B981"/>
            </marker>
            <marker id="aa" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">
              <path d="M0,0 L7.5,3 L0,6 Z" fill="#F59E0B"/>
            </marker>
          </defs>
          <!-- plant_sim -->
          <rect x="4" y="8" width="128" height="62" rx="12" fill="#0E1D33" stroke="#22D3EE" stroke-width="2"/>
          <text x="68" y="36" fill="#22D3EE" font-size="17" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">plant_sim</text>
          <text x="68" y="57" fill="#94A3B8" font-size="13" font-family="Inter" text-anchor="middle">200 Hz RK4</text>
          <!-- dob_node -->
          <rect x="170" y="8" width="118" height="62" rx="12" fill="#0B1525" stroke="#10B981" stroke-width="2"/>
          <text x="229" y="36" fill="#6EE7B7" font-size="17" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">dob_node</text>
          <text x="229" y="57" fill="#94A3B8" font-size="13" font-family="Inter" text-anchor="middle">3D DOB</text>
          <!-- supervisor -->
          <rect x="312" y="8" width="96" height="168" rx="12" fill="rgba(245,158,11,0.11)" stroke="#F59E0B" stroke-width="1.8"/>
          <text x="360" y="76" fill="#FCD34D" font-size="14" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">supervisor</text>
          <text x="360" y="100" fill="#CBD5E1" font-size="13" font-family="JetBrains Mono" text-anchor="middle">waitpid()</text>
          <text x="360" y="122" fill="#FDA4AF" font-size="13" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">watchdog</text>
          <!-- ctrl_node -->
          <rect x="4" y="114" width="128" height="62" rx="12" fill="#0B1525" stroke="rgba(34,211,238,0.75)" stroke-width="1.8"/>
          <text x="68" y="142" fill="#67E8F9" font-size="17" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">ctrl_node</text>
          <text x="68" y="163" fill="#94A3B8" font-size="13" font-family="Inter" text-anchor="middle">6-DoF PD+FF</text>
          <!-- alloc_node -->
          <rect x="170" y="114" width="118" height="62" rx="12" fill="#0B1525" stroke="rgba(34,211,238,0.75)" stroke-width="1.8"/>
          <text x="229" y="142" fill="#67E8F9" font-size="17" font-weight="700" font-family="JetBrains Mono" text-anchor="middle">alloc_node</text>
          <text x="229" y="163" fill="#94A3B8" font-size="13" font-family="Inter" text-anchor="middle">Active-Set QP</text>
          <!-- IPC arrows -->
          <line x1="132" y1="30" x2="164" y2="30" stroke="#22D3EE" stroke-width="2.5" marker-end="url(#ac)"/>
          <line x1="170" y1="50" x2="138" y2="50" stroke="#10B981" stroke-width="2.5" marker-end="url(#at)"/>
          <line x1="50" y1="70" x2="50" y2="108" stroke="#22D3EE" stroke-width="2.5" marker-end="url(#ac)"/>
          <line x1="132" y1="145" x2="164" y2="145" stroke="#22D3EE" stroke-width="2.5" marker-end="url(#ac)"/>
          <path d="M 229 114 L 229 92 L 96 92 L 96 76" fill="none" stroke="#10B981" stroke-width="2.5" marker-end="url(#at)"/>
          <line x1="312" y1="39" x2="294" y2="39" stroke="#F59E0B" stroke-width="2.5" stroke-dasharray="5 4" marker-end="url(#aa)"/>
        </svg>
      </div>

      <!-- Bottom Hero Card: Real R4 SCHED_FIFO Histogram -->
      <div class="card">
        <div class="card-hd">
          <span>R4 • 20-CPU STRESS</span>
          <span class="pill-ok">p50 = 16.01 µs</span>
        </div>
        <svg viewBox="0 0 412 170" width="100%" height="170" style="display:block;">
          <line x1="24" y1="148" x2="400" y2="148" stroke="rgba(148,163,184,0.28)" stroke-width="1.5"/>
          <line x1="24" y1="88" x2="400" y2="88" stroke="rgba(148,163,184,0.14)" stroke-width="1"/>
          <line x1="24" y1="28" x2="400" y2="28" stroke="rgba(148,163,184,0.14)" stroke-width="1"/>
          {''.join(bars)}
          <rect x="192" y="14" width="204" height="58" rx="10" fill="rgba(244,63,94,0.14)" stroke="rgba(244,63,94,0.65)" stroke-width="1.5"/>
          <text x="206" y="38" fill="#FDA4AF" font-size="14" font-weight="700" font-family="JetBrains Mono">prio=0: 52.0 ms</text>
          <text x="206" y="60" fill="#6EE7B7" font-size="15" font-weight="700" font-family="JetBrains Mono">FIFO 20: 16.01 µs</text>
          <text x="24" y="166" fill="#94A3B8" font-size="13" font-family="JetBrains Mono">0 µs</text>
          <text x="210" y="166" fill="#94A3B8" font-size="13" font-family="JetBrains Mono" text-anchor="middle">55 µs</text>
          <text x="400" y="166" fill="#94A3B8" font-size="13" font-family="JetBrains Mono" text-anchor="end">110 µs</text>
        </svg>
      </div>
    </div>
  </div>
</body>
</html>
"""


def main() -> int:
    data = json.load(open(DATA_PATH, "r", encoding="utf-8"))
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
        f"--screenshot={OUT_PNG}",
        file_url,
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0 or not os.path.isfile(OUT_PNG):
        print("Chrome screenshot failed:\n", res.stderr, file=sys.stderr)
        return res.returncode or 1
    print(f"Rendered 1280x720 thumbnail -> {os.path.relpath(OUT_PNG, VIDEO_DIR)} ({os.path.getsize(OUT_PNG)} B)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
