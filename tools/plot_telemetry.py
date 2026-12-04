#!/usr/bin/env python3
"""
Generate telemetry figures from QNX 8.0 (QEMU) Layer 4 CSVs and host Demo A/B trajectories.
All QEMU timing figures are explicitly labeled 'Emulated on QEMU — not representative'.
"""

import csv
import os
import re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_csv_cols(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols = {k: [] for k in (reader.fieldnames or [])}
        for row in reader:
            for k, v in row.items():
                cols[k].append(float(v))
    return {k: np.array(v, dtype=np.float64) for k, v in cols.items()}


def parse_r7_results(txt_path: str) -> list:
    text = open(txt_path, "r", encoding="utf-8").read()
    parts = re.split(r"=== (R[47]_[A-Z0-9_]+) ===", text)
    entries = []
    for i in range(1, len(parts) - 1, 2):
        tag = parts[i]
        body = parts[i + 1]
        m_hz = re.search(r"rate_hz=(\d+)", body)
        m_rtt = re.search(
            r"ipc_rtt_us\s+\(emulated\):\s+min=([\d.]+)\s+p50=([\d.]+)\s+p99=([\d.]+)\s+p99\.9=([\d.]+)\s+max=([\d.]+)",
            body,
        )
        if not (m_hz and m_rtt):
            continue
        if tag.startswith("R7_"):
            load = "STRESS20" if "STRESS20" in tag else "NOLOAD"
        elif tag == "R4_NOLOAD_FIFO":
            load = "NOLOAD"
        elif tag == "R4_STRESS20_FIFO":
            load = "STRESS20"
        else:
            continue
        entries.append({
            "hz": int(m_hz.group(1)),
            "load": load,
            "p50": float(m_rtt.group(2)),
            "p99": float(m_rtt.group(3)),
            "max": float(m_rtt.group(5)),
        })
    return entries


def plot_qnx_layer4(bench_dir: str, out_path: str) -> None:
    d_noload = read_csv_cols(os.path.join(bench_dir, "r4_noload_fifo.csv"))
    d_fifo = read_csv_cols(os.path.join(bench_dir, "r4_stress20_fifo.csv"))
    d_def = read_csv_cols(os.path.join(bench_dir, "r4_stress20_default.csv"))
    d_democ = read_csv_cols(os.path.join(bench_dir, "demo_c_fault.csv"))
    r7 = parse_r7_results(os.path.join(bench_dir, "layer4_results.txt"))

    fig, axes = plt.subplots(2, 2, figsize=(14, 9.5))

    # 1. R4 IPC RTT histogram (SCHED_FIFO vs No-Load vs Default note)
    ax = axes[0, 0]
    bins = np.linspace(0.0, 250.0, 51)
    ax.hist(np.clip(d_noload["ipc_rtt_us"], 0, 250), bins=bins, alpha=0.65,
            color="#1f77b4", label=f"No-load FIFO (p50={np.median(d_noload['ipc_rtt_us']):.1f} us)")
    ax.hist(np.clip(d_fifo["ipc_rtt_us"], 0, 250), bins=bins, alpha=0.55,
            color="#2ca02c", label=f"20-CPU Stress FIFO (p50={np.median(d_fifo['ipc_rtt_us']):.1f} us)")
    ax.set_title("R4: 3-Hop QNX IPC Round-Trip Latency @ 200 Hz\n(Emulated on QEMU — not representative)")
    ax.set_xlabel("3-Hop IPC RTT [us] (clipped at 250 us)")
    ax.set_ylabel("Cycle Count (N=3000)")
    ax.text(0.97, 0.72,
            f"Default prio + 20-CPU stress:\n"
            f"p50 = {np.median(d_def['ipc_rtt_us'])/1000:.1f} ms\n"
            f"max = {np.max(d_def['ipc_rtt_us'])/1000:.1f} ms\n"
            f"deadline misses: 3000/3000",
            transform=ax.transAxes, ha="right", va="top",
            bbox=dict(boxstyle="round", facecolor="#fde0dd", edgecolor="#d62728"),
            fontsize=8.5)
    ax.legend(loc="upper right")
    ax.grid(alpha=0.3)

    # 2. R3/R4 Wakeup jitter CDF (No-load FIFO vs Stress20 FIFO)
    ax = axes[0, 1]
    for arr, col, lbl in [
        (d_noload["wake_jitter_us"], "#1f77b4", "No-load FIFO"),
        (d_fifo["wake_jitter_us"], "#ff7f0e", "20-CPU Stress FIFO"),
    ]:
        s = np.sort(arr)
        cdf = np.linspace(0.0, 100.0, len(s))
        ax.plot(s, cdf, color=col, linewidth=1.8, label=lbl)
    ax.set_xscale("log")
    ax.set_title("R3/R4: Periodic Timer Wake Jitter CDF (200 Hz, Log Scale)\n(Emulated on QEMU — not representative)")
    ax.set_xlabel("Wakeup Jitter [us]")
    ax.set_ylabel("Percentile [%]")
    ax.legend()
    ax.grid(True, which="both", alpha=0.3)

    # 3. R7 End-to-End IPC Latency across message rates
    ax = axes[1, 0]
    for load_tag, col, marker, lbl in [
        ("NOLOAD", "#1f77b4", "o", "No-load p99"),
        ("STRESS20", "#d62728", "s", "20-CPU Stress p99"),
    ]:
        pts = sorted([e for e in r7 if e["load"] == load_tag], key=lambda x: x["hz"])
        if pts:
            ax.plot([p["hz"] for p in pts], [p["p99"] for p in pts],
                    color=col, marker=marker, linewidth=1.8, label=lbl)
    for load_tag, col, lbl in [
        ("NOLOAD", "#6baed6", "No-load p50"),
        ("STRESS20", "#fc9272", "20-CPU Stress p50"),
    ]:
        pts = sorted([e for e in r7 if e["load"] == load_tag], key=lambda x: x["hz"])
        if pts:
            ax.plot([p["hz"] for p in pts], [p["p50"] for p in pts],
                    color=col, linestyle="--", marker="^", linewidth=1.4, label=lbl)
    ax.set_xscale("log")
    ax.set_title("R7: 3-Hop IPC RTT Across Control Rates (10–1000 Hz)\n(Emulated on QEMU — not representative)")
    ax.set_xlabel("Control Loop Rate [Hz]")
    ax.set_ylabel("3-Hop IPC RTT [us]")
    ax.legend()
    ax.grid(True, which="both", alpha=0.3)

    # 4. R5 / Demo C Fault Isolation timeline
    ax = axes[1, 1]
    t_s = d_democ["step"] * 0.005
    ax.plot(t_s, d_democ["step_total_us"], color="#9467bd", linewidth=1.0, label="Step total time [us]")
    ax.axhline(5000.0, color="#d62728", linestyle="--", linewidth=1.3, label="5000 us deadline (200 Hz)")
    ax.axvline(3.0, color="#111111", linestyle=":", linewidth=1.4, label="SIGKILL dob_node @3.0s")
    ax.set_title("R5 / Demo C: Step Timing During dob_node SIGKILL & Respawn\n(Emulated on QEMU — 0 deadline misses)")
    ax.set_xlabel("Simulation Time [s]")
    ax.set_ylabel("Step Time [us]")
    ax.set_ylim(0, max(5500.0, float(np.max(d_democ["step_total_us"]) * 1.15)))
    ax.legend(loc="upper right")
    ax.grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def plot_rov_demos(build_dir: str, out_path: str) -> None:
    da_n = read_csv_cols(os.path.join(build_dir, "traj_demo_a_naive.csv"))
    da_q = read_csv_cols(os.path.join(build_dir, "traj_demo_a_qp.csv"))
    db_n = read_csv_cols(os.path.join(build_dir, "traj_demo_b_naive.csv"))
    db_q = read_csv_cols(os.path.join(build_dir, "traj_demo_b_qp.csv"))

    fig = plt.figure(figsize=(15, 9))

    # 1. Demo A 3D Trajectory
    ax1 = fig.add_subplot(2, 2, 1, projection="3d")
    ax1.plot(da_n["px"], da_n["py"], da_n["pz"], color="#ff7f0e", linestyle="--", linewidth=1.8, label="Naive + NoDOB")
    ax1.plot(da_q["px"], da_q["py"], da_q["pz"], color="#1f77b4", linewidth=2.0, label="Bounded QP + DOB")
    ax1.scatter([2.0], [1.0], [0.5], color="#2ca02c", s=60, marker="*", label="Target (2, 1, 0.5)")
    ax1.set_title("Demo A: 3D Trajectory Under Ocean Current Pulse")
    ax1.set_xlabel("X [m]")
    ax1.set_ylabel("Y [m]")
    ax1.set_zlabel("Z [m]")
    ax1.legend(loc="upper left", fontsize=8)

    # 2. Demo A Position Error & DOB Estimate
    ax2 = fig.add_subplot(2, 2, 2)
    err_n = np.sqrt((da_n["px"] - 2.0) ** 2 + (da_n["py"] - 1.0) ** 2 + (da_n["pz"] - 0.5) ** 2)
    err_q = np.sqrt((da_q["px"] - 2.0) ** 2 + (da_q["py"] - 1.0) ** 2 + (da_q["pz"] - 0.5) ** 2)
    ax2.plot(da_n["t"], err_n, color="#ff7f0e", linestyle="--", linewidth=1.8, label="Naive + NoDOB pos error")
    ax2.plot(da_q["t"], err_q, color="#1f77b4", linewidth=2.0, label="Bounded QP + DOB pos error")
    ax2.axvspan(2.0, 7.0, color="#d9d9d9", alpha=0.45, label="Current pulse active [2–7s]")
    ax2.set_title("Demo A: Position Tracking Error vs Time")
    ax2.set_xlabel("Time [s]")
    ax2.set_ylabel("Position Error Norm [m]")
    ax2.legend(fontsize=8.5)
    ax2.grid(alpha=0.3)

    # 3. Demo B Attitude Error under Thruster T0 failure @4s
    ax3 = fig.add_subplot(2, 2, 3)
    ax3.plot(db_n["t"], db_n["att_err"], color="#d62728", linestyle="--", linewidth=1.8, label="Unaware Baseline")
    ax3.plot(db_q["t"], db_q["att_err"], color="#2ca02c", linewidth=2.0, label="QP Fault Reallocation")
    ax3.axvline(4.0, color="#111111", linestyle=":", linewidth=1.5, label="T0 failure injected @4.0s")
    ax3.set_title("Demo B: Attitude Error After Single-Thruster Failure")
    ax3.set_xlabel("Time [s]")
    ax3.set_ylabel("Attitude Error [rad]")
    ax3.legend(fontsize=8.5)
    ax3.grid(alpha=0.3)

    # 4. Demo B Horizontal Thruster Commands u[0..3]
    ax4 = fig.add_subplot(2, 2, 4)
    for idx, col in [(0, "#d62728"), (1, "#1f77b4"), (2, "#2ca02c"), (3, "#9467bd")]:
        ax4.plot(db_q["t"], db_q[f"u{idx}"], color=col, linewidth=1.5, label=f"u[{idx}]")
    ax4.axvline(4.0, color="#111111", linestyle=":", linewidth=1.5, label="T0 -> 0 N @4.0s")
    ax4.set_title("Demo B: Horizontal Thruster Reallocation (QP)")
    ax4.set_xlabel("Time [s]")
    ax4.set_ylabel("Thruster Command [N]")
    ax4.legend(ncol=2, fontsize=8.5)
    ax4.grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    os.makedirs("docs/figures", exist_ok=True)
    plot_qnx_layer4("build/qnx_bench", "docs/figures/qnx_jitter_and_r4_r7.png")
    plot_rov_demos("build", "docs/figures/rov_demos_trajectory.png")
    print("Generated docs/figures/qnx_jitter_and_r4_r7.png and docs/figures/rov_demos_trajectory.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
