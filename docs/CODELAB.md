# Codelab: Building a Deterministic 6-DoF Multi-Process Robot Controller on QNX 8.0

> **Event & Track:** QNX Global Hackathon 2026 — *Robotics and Medical*
> **Estimated Time:** 45–60 minutes
> **Target Environment:** QNX SDP 8.0 (*QNX Everywhere* non-commercial license) + QNX 8.0 QEMU x86_64 Quick Start image + Linux/WSL2 host toolchain

In this hands-on codelab, you will take a portable, zero-heap-allocation **C11 6-DoF underwater ROV flight-control stack** (8-thruster vectored frame with a bounded active-set QP allocator and 3D Disturbance Observer) and decompose it into **five isolated QNX 8.0 microkernel processes** communicating over native QNX IPC (`name_attach` / `MsgSend` / `MsgReceive` / `MsgReply`), paced by a periodic real-time timer (`timer_create` + `MsgReceivePulse`) under `SCHED_FIFO`.

By the end of this tutorial, you will be able to:
1. Build and verify a zero-heap C11 control core on a host machine (including ASan/UBSan and a 10,000-case SciPy reference cross-check).
2. Design a fixed-size QNX IPC protocol safely above `_IO_MAX` (`0x1FF`) and wire synchronous client-server nodes with `name_attach()` / `name_open()`.
3. Cross-compile all five QNX binaries cleanly with `qcc -Vgcc_ntox86_64 -std=c11 -Wall -Wextra -Werror -pedantic`.
4. Verify bit-level numerical parity (`0.00000000` delta) between single-process host execution and 4-process QNX IPC execution.
5. Demonstrate two signature QNX microkernel advantages live:
   - **Real-time scheduling under heavy CPU contention (`R4`):** 20 CPU-bound background processes at 200 Hz (`prio=0` vs `SCHED_FIFO prio=20`).
   - **Process-level fault isolation & live recovery (`R5` / Demo C):** sending `SIGKILL` to the Disturbance Observer mid-flight without crashing the control loop or missing a deadline.

> **Emulation Disclaimer:** If you run this codelab on QEMU rather than physical QNX hardware, all timing and jitter metrics are **emulated and not representative** of bare-metal QNX real-time performance. Functional behaviors (IPC, `SCHED_FIFO` priority behavior, fault isolation, and numerical parity) remain fully valid.

---

## Prerequisites

- **Host environment (Linux or WSL2):** `gcc`, `make`, `python3`, `sshpass`, `tar`.
- **QNX Software Development Platform (SDP) 8.0:** Free non-commercial license via *QNX Everywhere* (`qcc` and `qnxsdp-env.sh` / `qnxsdp-env.bat`).
- **QNX 8.0 QEMU x86_64 Quick Start target:** Booted with SSH port forwarding on `127.0.0.1:2222` (default quickstart credentials `qnxuser` / `qnxuser`).

---

## Step 1: Verify the Portable Zero-Heap C11 Core on Host

Before touching QNX IPC, we keep all flight-control math completely OS-independent inside `src/core/` (`math_6dof.c`, `rov_model.c`, `allocator_qp.c`, `dob.c`, `controller_6dof.c`, `plant_rov.c`) with **zero `malloc`/`calloc`/`realloc` calls** inside any periodic step.

Run the host build, unit tests, sanitizer pass, and Monte Carlo suite:

```bash
make all
make test          # M1-M3, M5-M6, P1-P3, and 100,000-case R1b allocator iteration check
make asan          # AddressSanitizer + UndefinedBehaviorSanitizer check
make mc            # S1-S5 paired Monte Carlo (N=100 seeds) -> build/mc_results.csv
./build/host_sim --traj
```

Optional: verify our active-set QP allocator (`M4`) against `scipy.optimize.lsq_linear` (`method="bvls"`) over 10,000 random 6-DoF wrench demands inside an isolated virtual environment:

```bash
python3 -m venv .venv
.venv/bin/pip install numpy scipy matplotlib
.venv/bin/python tests/verify_m4_scipy.py
```

**Expected checkpoints:**
- `M1–M3`, `M5–M6`, `P1–P3`: all `PASS` (`0` bound violations, `0` NaN/Inf).
- `R1b` (`100,000` random + adversarial demands): `max_iter = 13`, `0` non-converged.
- `M4` vs SciPy BVLS (`10,000` cases): `max_obj_gap = 5.588e-09` (`< 1e-6`).
- `S2` (ocean current pulses, 100 paired seeds): `QP + DOB` beats naive clipping in **99/100 (99.0%)** of seeds.

---

## Step 2: Understand the QNX Microkernel Architecture & IPC Protocol

Instead of one monolithic binary where a bug in an estimator crashes the whole robot, we split the control loop into **five QNX processes**:

```text
plant_sim (200 Hz timer pulse)
   ├── MsgSend(ROV_MSG_DOB_STEP)   ──▶ dob_node   ("rov_dob")
   ├── MsgSend(ROV_MSG_CTRL_STEP)  ──▶ ctrl_node  ("rov_ctrl")
   └── MsgSend(ROV_MSG_ALLOC_STEP) ──▶ alloc_node ("rov_alloc")

supervisor (posix_spawn, readiness ping, SIGKILL fault injection, CPU stress)
```

Inspect [`include/ipc_protocol.h`](../include/ipc_protocol.h). Notice four QNX-specific design rules used here:

1. **Service discovery with `name_attach()` / `name_open()`:**
   Each server registers a global channel name (`"rov_dob"`, `"rov_ctrl"`, `"rov_alloc"`), so clients reconnect cleanly by name after a crash/respawn without hardcoded PIDs or channel IDs.
2. **Custom message IDs strictly above `_IO_MAX` (`0x1FF`):**
   QNX reserves message types `0x0000..0x01FF` for system/resource-manager messages (such as `_IO_CONNECT` sent during `name_open()`). All application messages start at `0x1001U` (`ROV_MSG_DOB_STEP`, `ROV_MSG_CTRL_STEP`, `ROV_MSG_ALLOC_STEP`, `ROV_MSG_PING`), while server loops reply `ENOSYS` or `EOK` appropriately to system messages and ignore disconnect pulses (`rcvid == 0`).
3. **Fixed-size POD structs only:**
   Every request and reply (`rov_ipc_dob_req_t`, `rov_ipc_ctrl_req_t`, `rov_ipc_alloc_req_t`) is a flat, stack-allocated C struct—no pointer chasing, no serialization heap allocations.
4. **Periodic real-time pacing via pulses (`ROV_PULSE_TICK`):**
   `plant_sim` configures `timer_create(CLOCK_MONOTONIC, &sev, &tid)` with `SIGEV_PULSE_INIT` targeting its own channel, and wakes up deterministically on `MsgReceivePulse()`. Cycle compute and IPC RTT timings are captured with `ClockCycles()` and converted via `SYSPAGE_ENTRY(qtime)->cycles_per_sec`.

---

## Step 3: Cross-Compile for QNX 8.0 (`qcc`)

Source your QNX SDP 8.0 environment first:

- **Linux / WSL2:**
  ```bash
  source ~/qnx800/qnxsdp-env.sh
  ```
- **Windows (`cmd`):**
  ```bat
  call C:\qnx800\qnxsdp-env.bat
  ```

Now cross-compile all five QNX binaries using [`Makefile.qnx`](../Makefile.qnx):

```bash
make -f Makefile.qnx all
```

`Makefile.qnx` compiles the exact same `src/core/*.c` files with strict flags:
```text
qcc -Vgcc_ntox86_64 -std=c11 -D_QNX_SOURCE -O2 -Wall -Wextra -Werror -pedantic -Iinclude
```

Verify that all five ELF binaries exist under `build/qnx/gcc_ntox86_64/`:
`dob_node`, `ctrl_node`, `alloc_node`, `plant_sim`, `supervisor`.

> **Tip:** To target ARM64 (e.g., Raspberry Pi 5 or QEMU `aarch64`) instead of `x86_64`, simply override the architecture flag:
> `make -f Makefile.qnx QNX_ARCH=gcc_ntoaarch64le all`

---

## Step 4: Deploy to QNX 8.0 QEMU & Verify Exact Parity (`R6`)

With your QNX 8.0 QEMU target running and SSH exposed on `127.0.0.1:2222`, upload the five binaries to `/tmp/rov/` on the target:

```bash
sshpass -p qnxuser ssh -p 2222 -o StrictHostKeyChecking=no qnxuser@127.0.0.1 "mkdir -p /tmp/rov"
tar -cf - -C build/qnx/gcc_ntox86_64 dob_node ctrl_node alloc_node plant_sim supervisor \
  | sshpass -p qnxuser ssh -p 2222 -o StrictHostKeyChecking=no qnxuser@127.0.0.1 "tar -xf - -C /tmp/rov && chmod +x /tmp/rov/*"
```

SSH into QNX and verify the OS and process runtime:

```bash
ssh -p 2222 qnxuser@127.0.0.1
uname -a
```

Run **Demo A** (ocean current pulses) and **Demo B** (single-thruster failure reallocation) over 4-process QNX IPC at 200 Hz (`SCHED_FIFO`, priority 20):

```bash
sudo /tmp/rov/supervisor --bin-dir /tmp/rov --scenario demo_a --rate-hz 200 --steps 2400 --prio 20 --stress 0
sudo /tmp/rov/supervisor --bin-dir /tmp/rov --scenario demo_b --rate-hz 200 --steps 2400 --prio 20 --stress 0
```

Compare the printed `pos_rmse`, `att_rmse`, and `E` against `./build/host_sim` from Step 1:
- **S1:** `pos_rmse = 0.60077690 m`, `att_rmse = 0.00000000 rad`, `E = 322.8866` — delta **`0.00000000`**
- **Demo A (6-DoF `10°, -8°, 35°` + current pulse):** `pos_rmse = 0.70101173 m`, `att_rmse = 0.10951072 rad`, `E = 988.8665` — delta **`0.00000000`**
- **Demo B (6-DoF `10°, -8°, 35°` + T0 fault @4s):** `pos_rmse = 0.69567489 m`, `att_rmse = 0.10529148 rad`, `E = 449.6436` — delta **`0.00000000`**

This proves our QNX IPC decomposition preserves bit-identical numerical behavior.

---

## Step 5: Real-Time Priority Scheduling Under Heavy CPU Stress (`R4`)

Now reproduce the stark difference between default timesharing priority (`--prio 0`) and real-time `SCHED_FIFO` priority (`--prio 20`) while `supervisor` spawns **20 CPU-bound background processes** (`--stress 20`) competing for CPU at 200 Hz (5,000 µs period):

```bash
# 1) Default priority under 20 CPU-bound stressors
sudo /tmp/rov/supervisor --bin-dir /tmp/rov --scenario demo_a --rate-hz 200 --steps 3000 --prio 0 --stress 20

# 2) SCHED_FIFO priority 20 under the exact same 20 CPU-bound stressors
sudo /tmp/rov/supervisor --bin-dir /tmp/rov --scenario demo_a --rate-hz 200 --steps 3000 --prio 20 --stress 20
```

**Observed results on QNX 8.0 QEMU (`x86_64` KVM, *emulated*):**

| Configuration (`200 Hz`, `N=3000`, `20` stressors) | Deadline Misses | 3-Hop IPC RTT (`p50`) | 3-Hop IPC RTT (`max`) |
| :--- | :---: | :---: | :---: |
| Default priority (`--prio 0`) | **3000 / 3000 (100%)** | `52,034.21 µs` | `87,945.12 µs` |
| `SCHED_FIFO` (`--prio 20`) | **0 / 3000 (0%)** | `16.01 µs` | `180.93 µs` |

Notice how QNX's `SCHED_FIFO` preemption + priority inheritance across `MsgSend` keeps all 3 IPC hops well inside the 5,000 µs control period even under heavy background contention.

---

## Step 6: Live Microkernel Fault Isolation & Recovery (`Demo C / R5`)

In a monolithic control process, a fatal fault inside an estimator brings down the entire robot. In QNX's microkernel design, `dob_node` runs in an isolated address space.

Run Demo C, where `supervisor` monitors all three worker PIDs with `waitpid(-1, &status, WNOHANG)` and sends `SIGKILL` to the chosen target (`--kill-target dob|ctrl|alloc`) at `t = 3.0 s` right during an ocean-current pulse:

```bash
sudo /tmp/rov/supervisor --bin-dir /tmp/rov --scenario demo_c --rate-hz 200 --steps 2400 --prio 20 --fault-test --kill-delay-ms 3000 --kill-target dob
sudo /tmp/rov/supervisor --bin-dir /tmp/rov --scenario demo_c --rate-hz 200 --steps 2400 --prio 20 --fault-test --kill-delay-ms 3000 --kill-target alloc
sudo /tmp/rov/supervisor --bin-dir /tmp/rov --scenario demo_c --rate-hz 200 --steps 2400 --prio 20 --fault-test --kill-delay-ms 3000 --kill-target ctrl
```

**What happens step-by-step:**
1. At `t = 3.0 s`, `supervisor` sends `SIGKILL` to the selected worker (`dob_node`, `alloc_node`, or `ctrl_node`).
2. `plant_sim`'s `MsgSend()` immediately returns an error (`ESRCH` / `EBADF`). Rather than crashing or blocking, `plant_sim` closes the stale connection, switches to a **safe fallback** (`f_ext_hat = 0` for `dob`, zero wrench for `ctrl`, zero thrust for `alloc`), and keeps closing the 200 Hz loop.
3. `supervisor` detects child termination via `waitpid(-1, &status, WNOHANG)`, respawns the node via `posix_spawn()` at the same `SCHED_FIFO` priority, and waits for `ROV_MSG_PING` readiness.
4. `plant_sim` automatically re-opens the service via `name_open()` and resumes closed-loop operation.

**Observed result (QNX 8.0 QEMU, *emulated*):**
- Surviving processes: **zero crashes**, **`0 / 2400` deadline misses** across all three kill targets
- `dob_node`: `dob_fallback_ticks = 5`, `dob_reconnects = 1`, `kill_to_ready_ms = 7.017 ms` (`respawn_to_ready_ms = 3.848 ms`)
- `alloc_node`: `alloc_fallback_ticks = 4`, `alloc_reconnects = 1`, `kill_to_ready_ms = 6.909 ms` (`respawn_to_ready_ms = 3.932 ms`)
- `ctrl_node`: `ctrl_fallback_ticks = 4`, `ctrl_reconnects = 1`, `kill_to_ready_ms = 7.328 ms` (`respawn_to_ready_ms = 4.245 ms`)

---

## Step 7: Run the Full Benchmark Matrix & Generate Plots

You can automate Steps 5–6 plus the `10–1000 Hz` rate sweep (`R7`) from the host with one command:

```bash
bash tools/run_qnx_bench.sh
.venv/bin/python tools/plot_telemetry.py
```

This pulls all CSV logs back into `build/qnx_bench/` and regenerates the two summary figures in `docs/figures/`:
- `docs/figures/rov_demos_trajectory.png` — 3D trajectories, current-pulse rejection (Demo A), and single-thruster fault reallocation (Demo B).
- `docs/figures/qnx_jitter_and_r4_r7.png` — R4 latency histogram, R3/R4 wake-jitter CDF, R7 rate sweep (`10–1000 Hz`), and Demo C fault-recovery timeline.

---

## Common QNX 8.0 Pitfalls & Troubleshooting

- **Missing QNX extensions at compile time:** Always pass `-D_QNX_SOURCE` when combining strict `-std=c11` with QNX headers (`<sys/neutrino.h>`, `<sys/dispatch.h>`, `<sys/syspage.h>`).
- **`name_open()` failing or server exiting unexpectedly:** Ensure your custom message types are strictly `> _IO_MAX` (`0x1FF`), and handle `rcvid == 0` (kernel pulses such as `_PULSE_CODE_DISCONNECT`) without calling `MsgReply()` on a pulse.
- **`SCHED_FIFO` permission denied:** Run `supervisor` with `sudo` on the QNX Quick Start image so real-time priority promotion (`PROCMGR_AID_PRIORITY`) is permitted.
- **High wakeup jitter at 1000 Hz on QEMU:** On virtualized QEMU under 20-CPU stress, we observed emulated `wake_jitter_us` reaching `p99 = 1,978.87 µs` (`max = 2,053.85 µs`) at `1000 Hz` due to virtual timer coalescing even though 3-hop IPC RTT stayed at `p50 = 10.67 µs`. Always distinguish emulated timing from bare-metal QNX hardware measurements.
