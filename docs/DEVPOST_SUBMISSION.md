# Devpost Submission Copy & 3-Minute Demo Video Script

> Submission copy & demo video script for **QNX Global Hackathon 2026** (*Robotics and Medical Track*).

---

## Part 1 — Devpost Submission Fields

### Project Title
**Deterministic 6-DoF ROV Flight Control & Fault-Tolerant QP Allocator on QNX 8.0**

### Tagline (<= 100 chars)
Zero-heap C11 6-DoF ROV controller split into 5 QNX 8.0 microkernel processes with live fault recovery.

### Built With (Tags)
`qnx`, `qnx-8.0`, `c`, `c11`, `rtos`, `robotics`, `ipc`, `quadratic-programming`, `qemu`, `python`, `matplotlib`, `google-colab`

---

### Inspiration
Mission-critical underwater ROVs and autonomous vehicles face two simultaneous hazards: **physical disturbances and actuator failures** (ocean current pulses, thruster saturation, or a dead thruster mid-dive) and **software-level failures** (scheduling starvation under heavy CPU load or an estimator crash taking down a monolithic flight binary). We wanted to build an auditable, zero-heap-allocation 6-DoF flight control stack from scratch in pure C11 and prove how **QNX 8.0's microkernel architecture** solves both real-time determinism and fault containment cleanly.

### What it does
Our project implements a complete **6-DoF 8-thruster vectored ROV control stack** decomposed into **five isolated QNX 8.0 processes** communicating strictly via native QNX IPC (`name_attach`, `name_open`, `MsgSend`, `MsgReceive`, `MsgReply`):

1. **`dob_node` (`rov_dob`)** — Real-time 3D Disturbance Observer using a fixed-capacity ring buffer to estimate external ocean-current forces.
2. **`ctrl_node` (`rov_ctrl`)** — 6-DoF quaternion attitude PD + damped translational controller with disturbance feedforward.
3. **`alloc_node` (`rov_alloc`)** — Bounded active-set QP thruster allocator (`6x8` effectiveness matrix, strict box constraints `[u_min, u_max]`, and live single-thruster fault-mask reallocation).
4. **`plant_sim`** — 200 Hz RK4 6-DoF rigid-body ROV plant paced by `timer_create(CLOCK_MONOTONIC)` + `MsgReceivePulse`, instrumented with `ClockCycles()`, featuring safe zero-feedforward fallback and automatic IPC reconnection.
5. **`supervisor`** — Process manager (`posix_spawn`), readiness ping coordinator, live fault-injection harness (`SIGKILL` mid-flight), and 20-process CPU stress generator.

### How we built it
- **Zero-heap portable C11 core (`src/core/`):** Every matrix, vector, ring buffer, and active-set QP working set is statically sized on the stack—no `malloc`/`new` anywhere in the control loop, and zero external optimization libraries or ROS dependencies.
- **Native QNX 8.0 IPC (`src/qnx/` & `include/ipc_protocol.h`):** Fixed-size POD request/reply structs with custom message IDs strictly above QNX's `_IO_MAX` (`0x1FF`). All five binaries cross-compile warning-free using `qcc -Vgcc_ntox86_64 -std=c11 -D_QNX_SOURCE -O2 -Wall -Wextra -Werror -pedantic`.
- **4-Layer V&V40-Adapted Verification (`docs/VERIFICATION.md`):**
  - *Layer 1 (Math):* Quaternion round-trip (`2.38e-13`), allocator vs `scipy.optimize.lsq_linear` BVLS over 10,000 random cases (`max_obj_gap = 5.588e-09`), and 100,000 adversarial cases (`max_iter = 13`, `0` non-converged).
  - *Layer 2 (Plant):* Momentum conservation (`3.73e-12`), analytic quadratic-drag terminal velocity (`3.73e-15`), and RK4 time-step convergence (`2.15e-08`).
  - *Layer 3 (Monte Carlo, N=100 paired seeds on Host & Google Colab):* `QP+DOB` beats naive clipping in **99/100 (99.0%)** of ocean-current seeds; single-thruster mid-run failure achieves **`0` divergences** and **`0.0000 rad`** post-fault attitude RMSE vs `0.0997 rad` unaware baseline.
  - *Layer 4 (QNX 8.0 on QEMU x86_64 KVM):* Exact **`0.00000000`** Host-vs-QNX parity (`R6`) including 6-DoF `10°, -8°, 35°` orientation tracking; under 20 CPU-bound stressors at 200 Hz (`R4`), default priority misses **`3000/3000`** deadlines (`p50 = 52.0 ms`) while `SCHED_FIFO` achieves **`0/3000`** misses (`p50 = 16.01 µs` 3-hop IPC RTT); general `waitpid(-1)` watchdog recovers `SIGKILL` of `dob_node` (`7.017 ms`), `alloc_node` (`6.909 ms`), or `ctrl_node` (`7.328 ms`) with `0` deadline misses.
- **Reproducible Codelab (`docs/CODELAB.md`):** A step-by-step developer guide covering host verification, QNX IPC protocol design, `qcc` cross-compilation, QEMU deployment, `SCHED_FIFO` stress testing, and live fault recovery.

### Challenges we ran into
- **Strict QNX message boundaries:** Early IPC testing required ensuring custom message types stay above `_IO_MAX` (`0x1FF`) and cleanly distinguishing kernel disconnect pulses (`rcvid == 0`) from client messages.
- **No physical QNX hardware:** Because we ran QNX 8.0 on QEMU (`x86_64` KVM) without a physical target board, virtual timer coalescing appeared at `1000 Hz` under stress (`wake_jitter p99 = 1,979 µs` despite `10.67 µs` IPC RTT). Rather than hiding this, we adopted an explicit ASME V&V40-inspired credibility statement labeling all timing numbers as *emulated, not representative* and reporting empirical maximums rather than claiming proven WCET bounds.

### Accomplishments that we're proud of
- **Bit-identical Host-vs-QNX parity (`0.00000000` diff)** across 4 decoupled microkernel processes at 200 Hz (including non-zero 6-DoF orientation maneuvers).
- **Zero-crash live `SIGKILL` recovery in `6.9–7.3 ms`** (`0` deadline misses) across all 3 worker processes (`dob_node`, `alloc_node`, `ctrl_node`), proving full QNX microkernel fault isolation.
- **Dramatic `R4` scheduling contrast (`3000/3000` misses vs `0/3000` misses)** under 20 competing CPU-bound processes (`52.0 ms` vs `16.01 µs` median 3-hop IPC RTT).
- **Disciplined, reproducible verification** spanning ASan/UBSan, 10,000-case SciPy BVLS cross-checking, 100-seed paired Monte Carlo on Host + Colab, and native QNX 8.0 QEMU execution.

### What we learned
- Designing fixed-size, zero-heap C11 core libraries first makes porting to QNX 8.0 IPC remarkably clean and deterministic.
- Microkernel IPC decomposition turns fault tolerance from an afterthought into a testable runtime guarantee (`SIGKILL` + safe fallback + `name_open()` reconnect).
- Honest credibility framing (separating functional proofs from emulated timing) makes embedded benchmarking far more trustworthy.

### What's next
- Run the exact same `Makefile.qnx` binaries (`QNX_ARCH=gcc_ntoaarch64le`) on bare-metal **Raspberry Pi 5** or industrial ARM64 hardware to replace emulated timing with physical hardware jitter benchmarks.
- Extend `supervisor` with a QNX Resource Manager (`/dev/rov_telemetry`) for live external telemetry streaming and multi-thruster fault diagnosis.

---

## Part 2 — 3-Minute Demo Video Script & Storyboard

**Target Length:** `2:45 – 3:00` (1080p, crisp terminal font `16–18 pt`, clean dark theme).

| Time | Visual / Screen | Voiceover / On-Screen Narration |
| :--- | :--- | :--- |
| **0:00 – 0:25** | Title slide + Architecture diagram from `README.md` (5 QNX processes + arrows). | *"Autonomous underwater ROVs face ocean current pulses, thruster failures, and software faults. In a monolithic controller, one crashed estimator takes down the whole vehicle. We built a zero-heap C11 6-DoF ROV flight-control stack split into five isolated QNX 8.0 microkernel processes communicating over native `MsgSend` and `MsgReply` IPC."* |
| **0:25 – 0:55** | Split screen: Terminal running `make -f Makefile.qnx all` (zero warnings) + SSH into QNX 8.0 QEMU running `uname -a`. Show `include/ipc_protocol.h` briefly (`ROV_SVC_DOB`, `ROV_MSG_DOB_STEP`, fixed-size structs). | *"All flight math—quaternion control, a bounded active-set QP thruster allocator, and a 3D Disturbance Observer—is pure zero-heap C11 compiled cleanly with QNX SDP 8.0 `qcc`. Each node registers a QNX channel via `name_attach`, exchanging fixed-size structs above `_IO_MAX`, paced by a 200 Hz `timer_create` pulse loop with `ClockCycles()` instrumentation."* |
| **0:55 – 1:35** | **Live Terminal Demo 1 (`R4` Stress Test):** Run `supervisor --prio 0 --stress 20` (show `3000/3000` deadline misses & `52.0 ms` RTT), then run `supervisor --prio 20 --stress 20` (show **`0/3000` misses & `16.0 µs` RTT**). Flash `docs/figures/qnx_jitter_and_r4_r7.png`. | *"First, real-time scheduling under heavy load. With 20 CPU-bound background processes fighting for CPU at 200 Hz, default priority misses every single deadline—3,000 out of 3,000—with 52 millisecond IPC round-trips. Turning on QNX `SCHED_FIFO` priority drops deadline misses to zero out of 3,000, with 16 microsecond median 3-hop IPC latency. Note that all timing numbers are measured on QEMU emulation and explicitly labeled as emulated, not bare-metal."* |
| **1:35 – 2:15** | **Live Terminal Demo 2 (`Demo C / R5` Fault Isolation):** Run `supervisor --scenario demo_c --rate-hz 200 --steps 2400 --prio 20 --fault-test --kill-delay-ms 3000 --kill-target dob` (and optionally `--kill-target alloc`). Highlight `SIGKILL` line, `dob_fallback_ticks=5`, `dob_reconnects=1`, `kill_to_ready_ms=7.017 ms`, `deadline_misses=0`. | *"Second, microkernel fault isolation. At three seconds—right in the middle of an ocean-current pulse—the supervisor sends `SIGKILL` to `dob_node`. Because each node lives in its own address space, `plant_sim`, `ctrl_node`, and `alloc_node` keep running with zero crashes and zero deadline misses. `plant_sim` enters a safe fallback for five ticks, our general `waitpid` watchdog respawns `dob_node` in 7 milliseconds, and IPC automatically reconnects."* |
| **2:15 – 2:45** | Show `docs/figures/rov_demos_trajectory.png` (Demo A 3D trajectory + Demo B single-thruster failure reallocation) + quick terminal snippet showing `R6` Host-vs-QNX parity (`0.00000000` diff) and `verify_m4_scipy.py` (`5.588e-09` gap). | *"For closed-loop verification across 100 paired Monte Carlo seeds, our QP allocator and Disturbance Observer beat naive clipping in 99 out of 100 current-pulse runs, and keep zero attitude error even when thruster T0 dies mid-flight. Against SciPy's BVLS solver over 10,000 cases, the objective gap is 5.6 times 10 to the minus 9—and our 4-process QNX build matches the single-process host to 8 decimal places."* |
| **2:45 – 3:00** | Show `docs/CODELAB.md` & `docs/VERIFICATION.md` on screen + closing slide with GitHub repo link. | *"Everything—including our V&V40-adapted verification suite, Google Colab notebook, and step-by-step QNX 8.0 Codelab—is open-source and reproducible. Thank you for watching!"* |

### Quick Recording Checklist
- [ ] Run `bash tools/run_qnx_bench.sh` once beforehand so QNX binaries are already in `/tmp/rov/`.
- [ ] Record the two live terminal runs (`R4` contrast and `Demo C / R5` `SIGKILL` respawn) directly from QNX QEMU SSH—do **not** fake terminal output.
- [ ] Keep the emulation disclaimer visible on screen when showing timing numbers.
- [ ] Double-check terminal prompt shows `qnxuser@qnx` (no personal name, local Windows path, or unrelated folder names visible in screen recordings).
