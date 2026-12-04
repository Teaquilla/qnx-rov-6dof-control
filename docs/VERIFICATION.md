# Verification & Acceptance Criteria

Scope: simulated 8-thruster ROV controller (bounded QP allocator + disturbance observer) on QNX 8.0.

> All thresholds below are **proposals**. Calibrate them after the first baseline runs, then freeze them before the final report.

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

## Layer 1 - Math correctness (host)
| ID | Test | Pass condition (proposal) |
| :--- | :--- | :--- |
| M1 | Quaternion rotate then inverse | Error `< 1e-9`; norm `1 ± 1e-9` |
| M2 | Allocator, feasible demand | `‖B·u − w‖ < 1e-6` |
| M3 | Allocator, infeasible demand | All `u_i` in `[u_min, u_max]`; no NaN/Inf over 10^5 random inputs |
| M4 | Allocator vs reference solver (SciPy `lsq_linear`) | Objective gap `< 1e-6` over 10^4 random cases |
| M5 | Thruster fault mask | Failed thruster output `= 0`; remaining outputs valid |
| M6 | DOB with known constant force | Converges to within 5% of true value |

SciPy setup: install in a Python virtual environment (not global pip), or run M4 on Google Colab, where SciPy is preinstalled.

## Layer 2 - Plant checks
| ID | Test | Pass condition (proposal) |
| :--- | :--- | :--- |
| P1 | No force, no drag | Linear and angular momentum drift `< 1e-9` relative |
| P2 | Constant thrust with quadratic drag | Terminal velocity within 1% of analytic value |
| P3 | Time-step convergence | Results at `dt` and `dt/2` differ `< 1%` |

## Layer 3 - Closed loop (Monte Carlo, paired A/B, identical seeds, N = 100)
| ID | Scenario | Compared | Pass condition (proposal) |
| :--- | :--- | :--- | :--- |
| S1 | Step setpoint, no disturbance | Controller only | Overshoot `< 5%`; settling time (2% band) limit set from baseline |
| S2 | Current pulses | QP+DOB vs naive clipping | Lower position RMSE in at least 90% of seeds; report mean and p5/p95 |
| S3 | Heavy saturation | QP vs naive clipping | Zero constraint violations; lower attitude error |
| S4 | One thruster fails mid-run | Reallocation vs none | No divergence; post-fault RMSE within a stated multiple of pre-fault |
| S5 | Energy | QP vs baseline | `sum(‖u‖^2)` not worse than baseline beyond a stated margin |

Invariants in every run: no NaN, no thrust outside limits, no divergence.

## Layer 4 - Real-time (test factors modeled on the ICCAS 2025 QNX benchmark, full text read: publish rate, payload size, intra/inter-process, CPU-bound background load, default vs SCHED_FIFO priority)
| ID | Item | Notes |
| :--- | :--- | :--- |
| R1a | Per-cycle compute time: min, p50, p99, p99.9, max | Report measured values and sample count. Do not claim a proven worst-case bound. Labeled emulated. |
| R1b | Observed maximum allocator iteration count over a large random set (including adversarial cases such as near-parallel demands and many active limits) | Valid without hardware. This is an **empirical maximum, not a proven bound**: the WCET paper (arXiv preprint of IEEE TAC 2024) shows naive random sampling can miss the true worst case, and its exact method assumes a non-preemptive task, a deterministic start state, and a certified parametric QP, none of which we have on a preemptive QNX target. |
| R2 | Deadline misses | Labeled emulated |
| R3 | Scheduling jitter (percentiles, histogram) | Labeled emulated |
| R4 | Jitter under background load: run about 20 CPU-bound background processes (as in the ICCAS stress test) and compare default priority vs `SCHED_FIFO` for the control processes | Labeled emulated. Do not assume QNX wins: in that paper QNX showed higher maximum latency and spread than PREEMPT_RT Linux under multi-process stress, so the result must be measured, not presumed. |
| R5 | Kill `dob_node`; measure supervisor restart time; other processes stay alive | Functional; valid on QEMU. No literature backing found. |
| R6 | Host vs QNX output parity | Pure-math paths within `1e-6` |
| R7 | End-to-end IPC loop latency across message rates, with and without load | End-to-end, not only the compute step (Fret, RTSS 2025). Labeled emulated. |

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
