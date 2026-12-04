# Deterministic 6-DoF ROV Control & Fault-Tolerant QP Allocator on QNX 8.0

**QNX Global Hackathon 2026** — *Robotics and Medical Track*

A zero-heap-allocation **C11** 6-DoF underwater ROV flight-control stack (8-thruster vectored frame) decomposed into isolated **QNX 8.0** microkernel processes communicating over native `MsgSend` / `MsgReceive` / `MsgReply` IPC, validated on **QNX 8.0 Quick Start (QEMU x86_64)**, Host, and Google Colab.

> **Credibility & Hardware Disclaimer ([docs/VERIFICATION.md](docs/VERIFICATION.md)):** No physical ROV or QNX hardware is used. The 6-DoF plant is self-made and not validated against a real vehicle, and all QNX timing measurements come from QEMU emulation (**emulated, not representative**).

---

## Architecture (QNX 8.0 Microkernel Multi-Process)

```text
+-------------------+      QNX IPC (MsgSend/Reply)      +-------------------+
|    plant_sim      | --------------------------------> |     dob_node      |
| (6-DoF RK4 plant  |  state, u_applied[8], dt          | (3D Disturbance   |
|  + timer_create)  | <-------------------------------- |  Observer + ring) |
+-------------------+           f_ext_hat[3]            +-------------------+
         |   ^                                                    ^
         |   | u_cmd[8]                                           | SIGKILL /
         |   +------------------------------------------+         | respawn
         |                                              |         |
         |   state + sp + f_ext_hat                     |   +-------------------+
         +-------------------------------+              |   |    supervisor     |
                                         v              |   | (posix_spawn, R5  |
                               +-------------------+    |   |  fault injection, |
                               |     ctrl_node     |    |   |  R4 stress test)  |
                               | (6-DoF Quaternion |    |   +-------------------+
                               |  PD + Feedfwd)    |    |
                               +-------------------+    |
                                         |              |
                                  w_des[6]              |
                                         v              |
                               +-------------------+    |
                               |    alloc_node     | ---+
                               | (Bounded Active-  |
                               |  Set QP + Faults) |
                               +-------------------+
```

### QNX-Specific Technologies Used
- **Native Microkernel IPC (`name_attach` / `name_open` / `MsgSend` / `MsgReceive` / `MsgReply`):** Fixed-size POD structs in [`include/ipc_protocol.h`](include/ipc_protocol.h) with zero dynamic memory allocation in any real-time loop.
- **Process Fault Isolation & Live Recovery (Demo C / R5):** A general `waitpid(-1, WNOHANG)` watchdog in `supervisor` monitors `dob_node`, `ctrl_node`, and `alloc_node`. Killing any worker via `SIGKILL` mid-flight triggers safe fallback in `plant_sim` (`0` deadline misses at 200 Hz) while `supervisor` respawns the node (`6.9–7.3 ms`, *emulated*) and `plant_sim` automatically reconnects via `name_open()`.
- **Real-Time Scheduling & Timing (`SCHED_FIFO`, `timer_create` + `MsgReceivePulse`, `ClockCycles()`):** Deterministic periodic pacing and cycle-accurate telemetry. Under 20 CPU-bound background processes at 200 Hz, default priority (`prio=0`) misses `3000/3000` deadlines (`p50 = 52.0 ms` 3-hop IPC RTT) while `SCHED_FIFO` (`prio=20`) achieves `0/3000` misses (`p50 = 16.01 µs`, *emulated*).

---

## Repository Layout
- [`PRD.md`](PRD.md) — Product requirements, architecture, and milestones.
- [`docs/CODELAB.md`](docs/CODELAB.md) — Step-by-step developer Codelab for building, cross-compiling, and testing this stack on QNX 8.0.
- [`docs/VERIFICATION.md`](docs/VERIFICATION.md) — Calibrated & frozen V&V40-adapted verification criteria (`M1–M6`, `P1–P3`, `S1–S5`, `R1a–R7`).
- [`include/`](include/) — C11 headers (`math_6dof.h`, `rov_model.h`, `allocator_qp.h`, `dob.h`, `controller_6dof.h`, `plant_rov.h`, `ipc_protocol.h`).
- [`src/core/`](src/core/) — Portable zero-heap C11 core shared identically across Host, Colab, and QNX 8.0.
- [`src/qnx/`](src/qnx/) — QNX 8.0 microkernel processes (`dob_node`, `ctrl_node`, `alloc_node`, `plant_sim`, `supervisor`).
- [`src/host_sim/`](src/host_sim/) — Host closed-loop preview (`main_host_sim.c`) and paired Monte Carlo runner (`mc_s1_s5.c`).
- [`tests/`](tests/) — Layer 1 & 2 C11 test suite (`test_math_plant.c`) and SciPy cross-check (`verify_m4_scipy.py`).
- [`tools/`](tools/) — Colab Monte Carlo notebook (`montecarlo_s1_s5_colab.ipynb`), QNX QEMU benchmark runner (`run_qnx_bench.sh`), and telemetry plotter (`plot_telemetry.py`).

---

## Build & Run

### 1. Host Verification (Linux / WSL2 GCC, Python venv)
```bash
make all
make test          # M1-M3, M5-M6, P1-P3, and 100k-case R1b iteration check
make asan          # AddressSanitizer + UndefinedBehaviorSanitizer check
make mc            # S1-S5 Monte Carlo (N=100 paired seeds) -> build/mc_results.csv
./build/host_sim --traj
```
For the **M4** SciPy `lsq_linear` cross-check (`10,000` random cases), use a Python virtual environment:
```bash
python3 -m venv .venv
.venv/bin/pip install numpy scipy matplotlib
.venv/bin/python tests/verify_m4_scipy.py
.venv/bin/python tools/plot_telemetry.py
```

### 2. Google Colab (Layers 1–3)
Open [`tools/montecarlo_s1_s5_colab.ipynb`](tools/montecarlo_s1_s5_colab.ipynb) in Google Colab to compile `src/core/*.c` directly with `gcc`, run `M1–M6`, `P1–P3`, and `S1–S5`, plot distributions, and auto-download `rov_montecarlo_results.zip`.

### 3. QNX 8.0 Target Cross-Compile & QEMU Execution (Layer 4)
Source your QNX SDP 8.0 environment (`qnxsdp-env.bat` on Windows or `qnxsdp-env.sh` on Linux), then build:
```bash
make -f Makefile.qnx all
```
With a booted QNX 8.0 QEMU target accessible over SSH (`127.0.0.1:2222`), upload `build/qnx/gcc_ntox86_64/*` to `/tmp/rov/` on the target and run:
```bash
bash tools/run_qnx_bench.sh
```

---

## Key Results Summary

### Demos A / B / C & Layer 3 Monte Carlo ($N = 100$ paired seeds)
- **Math & Plant (`M1–M6`, `P1–P3`):** All checks pass; `M4` matches `scipy.optimize.lsq_linear` (`method="bvls"`) to `5.588e-09` objective gap over `10,000` cases; empirical max active-set QP iterations over `100,000` random/adversarial cases (`R1b`) is `13` (`0` non-converged).
- **Demo A / S2 (Ocean Current Pulses):** `QP + DOB` achieves lower position RMSE in **99.0% (99/100)** of paired seeds (`mean = 0.7790 m` vs `0.8641 m`).
- **S3 (Heavy 3D Saturation):** Zero thrust-bound violations; attitude-weighted QP lowers attitude RMSE (`mean = 0.1207 rad`, `max = 0.2902` vs naive clipping `mean = 0.1322 rad`, `max = 0.5146`).
- **Demo B / S4 (Single-Thruster Failure Mid-Run):** `0` divergences across 100 seeds; `post/pre` RMSE ratio `mean = 0.0559` and post-fault attitude RMSE `0.0000 rad` vs `0.0997 rad` unaware baseline.
- **S5 (Actuator Energy):** Matches baseline energy (`ratio = 1.0000`).

### QNX 8.0 Multi-Process IPC on QEMU
- **Host vs QNX Output Parity (`R6`):** Exact `0.00000000` difference across `S1` (`0.60077690 m`), `Demo A` (`pos_rmse = 0.70101173 m`, `att_rmse = 0.10951072 rad` with 3D `10°, -8°, 35°` target), and `Demo B` (`pos_rmse = 0.69567489 m`, `att_rmse = 0.10529148 rad`) at 200 Hz.
- **General Watchdog Fault Isolation (`R5` / Demo C):** `SIGKILL` recovery verified across all 3 IPC workers with `0` deadline misses: `dob_node` (`7.017 ms`, `5` fallback ticks), `alloc_node` (`6.909 ms`, `4` fallback ticks), and `ctrl_node` (`7.328 ms`, `4` fallback ticks) (*emulated*).

![ROV Demos Trajectory](docs/figures/rov_demos_trajectory.png)
![QNX Layer 4 Emulated Benchmarks](docs/figures/qnx_jitter_and_r4_r7.png)
