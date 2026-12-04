# Verification & Acceptance Criteria (Calibrated & Frozen)

Scope: simulated 8-thruster ROV controller (bounded QP allocator + disturbance observer) on QNX 8.0.

> **Calibration status:** Baseline runs completed on Host (WSL2 GCC 13.3), Google Colab (Layers 1–3), and QNX 8.0 on QEMU (Layer 4). All thresholds below are now **calibrated and frozen** for the final report.

## V1. Credibility statement (V&V40-style, adapted)
The ASME V&V40 framework comes from the medical-device field. Applying it to a robot simulator is our adaptation, not an established robotics standard.

- **Context of use:** Hackathon demonstration of a simulated 8-thruster ROV controller on QNX 8.0.
- **Model risk:** Low. No real vehicle is controlled and no safety decision depends on the results.
- **Known limitations:**
  - The plant model is self-made and **not validated against a real ROV**.
  - No real hardware is available, so timing runs use emulation and are **not representative** of real-time behavior.
  - Conclusions are limited to: "method A beats method B in this simulation".

## Where each layer is valid
| Layer | Host | Colab | QEMU (QNX) |
| :--- | :--- | :--- | :--- |
| 1 Math | Yes | Yes | Yes (parity only) |
| 2 Plant | Yes | Yes | n/a |
| 3 Closed loop | Yes | Yes | n/a |
| 4 Real-time timing | No | No | Reported, labeled "emulated, not representative" |
| 4 Functional (R1b, R5, R6) | Yes (R1b, R6) | Yes (R1b) | Yes |

## Layer 1 - Math correctness (Host & Colab)
| ID | Test | Frozen Threshold | Measured Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| M1 | Quaternion rotate then inverse (10,000 random) | Error `< 1e-9`; norm `1 ± 1e-9` | `max_rot_err = 2.378e-13`, `max_norm_err = 2.220e-16` | **PASS** |
| M2 | Allocator, feasible demand (5,000 random) | `‖B·u − w‖ < 1e-6` | `max_residual = 4.587e-08`, `max_iter = 3` | **PASS** |
| M3 | Allocator, infeasible & adversarial (100,000 cases) | All `u_i` in `[u_min, u_max]`; no NaN/Inf | `0` bound violations, `0` non-converged, `0` NaN/Inf | **PASS** |
| M4 | Allocator vs reference solver (SciPy `lsq_linear`, `method="bvls"`, 10,000 cases) | Objective gap `< 1e-6` | `max_obj_gap_reg = 5.588e-09`, `max_obj_gap_unreg = 5.588e-09`, `max_u_diff = 7.007e-05` | **PASS** |
| M5 | Thruster fault mask (all 8 single-thruster failures) | Failed thruster output `= 0`; `‖B·u − w‖ < 1e-6` | `u_fault = 0`, `max_residual = 3.171e-08` | **PASS** |
| M6 | DOB with known constant force `(12, -7.5, 4)` N | Converges within `5%` at 3.0 s | Converges to `(12.001, -7.500, 4.000)` N (`rel_err = 0.005%`) | **PASS** |

## Layer 2 - Plant checks (Host & Colab)
| ID | Test | Frozen Threshold | Measured Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| P1 | No force, no drag (10 s) | Momentum drift `< 1e-9` relative | `rel_p_drift = 0.000e+00`, `rel_L_drift = 3.733e-12` | **PASS** |
| P2 | Constant thrust with quadratic drag (20 s) | Terminal velocity within `1%` of analytic value | `1.428164 m/s` vs `1.428164 m/s` (`rel_err = 3.731e-15`) | **PASS** |
| P3 | Time-step convergence (`dt=0.01` vs `0.005`, 5 s) | Differ `< 1%` | `rel_pos_diff = 2.149e-08`, `rel_vel_diff = 6.279e-09` | **PASS** |

## Layer 3 - Closed loop (Monte Carlo, paired A/B, identical seeds, N = 100; verified on Host & Colab)
| ID | Scenario | Compared | Frozen Threshold | Measured Result (Colab & Host) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| S1 | Step setpoint, no disturbance | Controller + QP + DOB | Overshoot `< 5%`; 2% settling time `< 6.5 s` | `100/100` overshoot `0.000%`; settle `mean = 5.659 s`, `p5 = 5.354 s`, `p95 = 6.050 s`, `max = 6.095 s` | **PASS** |
| S2 | Current pulses | QP+DOB vs naive clipping (no DOB) | Lower `pos_rmse` in `≥ 90%` of seeds | **99.0%** wins (`99/100`); `QP+DOB` `mean = 0.7790 m` (`p5 = 0.5553`, `p95 = 1.0326`) vs `Naive` `mean = 0.8641 m` (`p5 = 0.6372`, `p95 = 1.1497`) | **PASS** |
| S3 | Heavy 3D saturation | QP vs naive clipping | `0` bound violations; lower mean & tail `att_rmse` | `0` violations; strict `<` win rate **74.0%** (76.0% `≤`); `QP` `mean = 0.1207 rad` (`p95 = 0.2233`, `max = 0.2902`) vs `Naive` `mean = 0.1322 rad` (`p95 = 0.2450`, `max = 0.5146`) | **PASS** |
| S4 | One thruster fails mid-run | QP reallocation vs unaware | `0` divergence; `post/pre pos_rmse` ratio `< 0.20`; lower `post_att_rmse` | `0` divergence; ratio `mean = 0.0559` (`p5 = 0.0343`, `p95 = 0.0837`, `max = 0.0958`); `post_att` `QP = 0.0000 rad` vs `Unaware` `mean = 0.0997 rad` (`p95 = 0.3181`, `max = 0.5564`) | **PASS** |
| S5 | Energy | QP vs baseline | `sum(‖u‖²)` ratio `≤ 1.05` | `mean_E = 538.31` vs `538.31`; ratio `mean = 1.0000` (`p5 = 1.0000`, `p95 = 1.0000`) | **PASS** |

Invariants verified across all 900 episode rows: `bound_violations = 0`, `has_nan = 0`, `diverged = 0`.

## Layer 4 - Real-time & QNX IPC on QEMU (x86_64 KVM, *emulated, not representative* for timing)
Test factors modeled on the ICCAS 2025 QNX benchmark (full text read: publish rate, intra/inter-process IPC, 20 CPU-bound background processes, default vs `SCHED_FIFO` priority).

| ID | Item | Measured Result (QNX 8.0 on QEMU) |
| :--- | :--- | :--- |
| R1a | Per-cycle compute & step time (`200 Hz`, `N=3000`, `SCHED_FIFO` prio 20, no load) | `alloc_qp_us`: `min=1.37`, `p50=2.54`, `p99=15.06`, `p99.9=41.42`, `max=141.24 µs`; `step_total_us`: `min=10.69`, `p50=47.93`, `p99=353.05`, `p99.9=611.57`, `max=935.33 µs` *(emulated, not a proven WCET bound)* |
| R1b | Empirical max allocator iteration count (`10^5` random + adversarial cases) | `max_iter = 13` (`0` non-converged). **Empirical maximum, not a proven bound** (per arXiv:2304.11576v1 / *IEEE TAC* 2024). |
| R2 | Deadline misses (`200 Hz`, `5000 µs` period, `SCHED_FIFO` prio 20) | `0 / 3000` (no load), `0 / 3000` (20-proc stress), `0 / 2400` (all 3 `SIGKILL` watchdog tests) *(emulated)* |
| R3 | Periodic timer wakeup jitter (`200 Hz`, `N=3000`, no load, `SCHED_FIFO` prio 20) | `min=0.00`, `p50=62.25`, `p99=353.41`, `p99.9=691.33`, `max=861.12 µs` *(emulated)* |
| R4 | Stress test: 20 CPU-bound background processes (`200 Hz`, `N=3000`) | **Default priority (`prio=0`):** `3000/3000` deadline misses, 3-hop `ipc_rtt p50=52,034.21 µs` (`max=87,945.12 µs`), cumulative wake drift `145.7 s`. **`SCHED_FIFO` (`prio=20`):** `0/3000` deadline misses, `ipc_rtt p50=16.01 µs` (`p99=53.64`, `p99.9=107.27`, `max=180.93 µs`), `wake_jitter p50=21.14 µs` (`p99=115.13`, `p99.9=292.81`, `max=543.18 µs`) *(emulated)* |
| R5 | Kill worker (`dob_node`, `alloc_node`, or `ctrl_node` via `SIGKILL`); general `waitpid(-1)` supervisor respawn; `plant_sim` stays alive | Functional, valid on QEMU (`0` deadline misses in all 3): `dob_node` `kill_to_ready=7.017 ms` (`5` fallback ticks, `1` reconnect); `alloc_node` `kill_to_ready=6.909 ms` (`4` fallback ticks, `1` reconnect); `ctrl_node` `kill_to_ready=7.328 ms` (`4` fallback ticks, `1` reconnect) *(timing emulated)* |
| R6 | Host vs QNX multi-process IPC output parity (`200 Hz`, `12 s`, 6-DoF non-zero orientation in Demo A/B) | Exact parity (`diff = 0.00000000 < 1e-6`) across `S1` (`pos=0.60077690 m`, `att=0.00000000 rad`), `Demo A` (`pos=0.70101173 m`, `att=0.10951072 rad`), and `Demo B` (`pos=0.69567489 m`, `att=0.10529148 rad`) |
| R7 | End-to-end 3-hop IPC RTT across rates (`10–1000 Hz`, `SCHED_FIFO` prio 20, no-load vs 20-proc stress) | `10 Hz` no-load: `p50=52.67`, `p99=155.86 µs`; `100 Hz`: `p50=48.38` vs stress `19.86 µs` (`p99=157.95` vs `69.11 µs`); `200 Hz`: `p50=45.72` vs stress `16.01 µs` (`p99=328.55` vs `53.64 µs`); `500 Hz`: `p50=16.52` vs stress `12.33 µs` (`p99=106.88` vs `37.24 µs`); `1000 Hz`: `p50=14.56` vs stress `10.67 µs` (`p99=99.88` vs `27.75 µs`; note emulated wake jitter reached `p99=1,978.87 µs` / `max=2,053.85 µs` at `1000 Hz` under stress) *(emulated)* |

## Sources
Full text read:
- ICCAS 2025, DOI 10.23919/ICCAS66577.2025.11301358 (PDF obtained by the user through a legitimate download). Method: one-way latency from send/receive timestamps; ROS 2 Humble with Fast DDS; QNX 8.0 (non-commercial license) vs Ubuntu 22.04 with and without PREEMPT_RT, on a Raspberry Pi 4 Model B (4 GB); publish rate 10 Hz to 1000 Hz, payload 64 B to 16 MB, intra- vs inter-process, a stress test with 20 CPU-bound processes for 60 s at 1 KB and 100 Hz, priorities via `SCHED_FIFO` (90 on Ubuntu-RT, 250 on QNX). Reported: mean, maximum, and standard deviation. Findings: QNX had the lowest and most stable latency for small, high-rate messages; it degraded for payloads above 64 KB; under the multi-process stress test its maximum latency and standard deviation were higher than Ubuntu-RT. Limits that matter here: it measures **ROS 2 communication latency, not native QNX IPC or a control loop**, so its numbers do not transfer to our system; it reports no percentiles; and the units shown in its stress table look inconsistent (labeled ms with very large values), so no numbers from it are used.
- WCET paper (open-access preprint, not the final published version):
- *IEEE TAC* 2024, DOI 10.1109/TAC.2024.3395521, read via arXiv:2304.11576v1 (exact WCET for active-set QP in MPC). Findings that shape this document: the method needs a deterministic start state (cache flushed), a non-preemptive task, and archetypal problems from a parametric QP certification; it was demonstrated on a small MPC problem (10-step horizon) on an ARM Cortex-M4 microcontroller with no caches, where it gave the exact WCET, while a static analyzer gave a bound 40 times too high and naive random sampling missed the worst case. Preprint text may differ from the published version.

Abstracts read:
- Zhang et al., *Sensors* 2024, DOI 10.3390/s24103029 (AUV fault tolerance, pseudo-inverse + QP).
- *IEEE TAC* 2024, DOI 10.1109/TAC.2024.3395521 (exact WCET for active-set QP in MPC).
- SBESC 2022, DOI 10.1109/SBESC56799.2022.9964853 (risks of EVT-based timing on a real platform).
- RTSS 2025, DOI 10.1109/RTSS66672.2025.00041 (whole-system timing, Fret).
- *IEEE Trans. Computers* 2023, DOI 10.1109/TC.2022.3187351 (OS noise in the Linux kernel).
- *Electronics* 2024, DOI 10.3390/electronics13040733 (real-time benchmarking of RISC-V: FreeRTOS and PREEMPT_RT Linux on real boards, cyclictest scheduling latency, six-axis robot motion control). It measures on physical boards, which we cannot do; we borrow only the idea of reporting scheduling latency percentiles alongside a robot-control workload.
- *J. Field Robotics* 2026, DOI 10.1002/rob.70220 (six-dimensional AUV digital twin with offline-simulation and online modes; credibility of algorithm validation improves by moving from pure simulation toward virtual-physical interaction). Our work is the pure-simulation end of that range, which supports stating the limits in V1.
- ROV thrust reallocation (abstract read): *J. Mar. Sci. Eng.* 2025, DOI 10.3390/jmse13122266 (fault diagnosis plus fault-tolerant control; "exclusion and reallocation" for an entangled thruster; validated in a water tank).
- ASME V&V40 applications (abstracts read): DOI 10.1016/j.cmpb.2023.107727 (risk-based credibility framework from ASME V&V40-2018, applied to a fracture-risk model for a regulatory submission); 10.1371/journal.pcbi.1010141 (a verification, validation, and uncertainty quantification plan based on V&V40 and V&V20, validated against a physical bench experiment); 10.1371/journal.pcbi.1012289 (credibility workflow for in silico clinical trials). All three are medical. They validate against physical experiments, which we cannot do, so only the structure (context of use, risk, VVUQ plan) is borrowed. This is an adaptation.

Not read: none. Full text was read for two papers (ICCAS 2025 and the WCET preprint); abstracts only for the others.

Guidance only (web summaries, primary pages not opened): cyclictest-style practice of percentiles, load, and long runs.

QNX API reference: `ClockCycles()` in the QNX 8.0 C Library Reference.
