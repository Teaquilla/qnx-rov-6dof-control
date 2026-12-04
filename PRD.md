# PRD: Deterministic 6-DoF Autonomous Underwater ROV Control & Fault-Tolerant QP Thruster Allocator on QNX 8.0

## 1. Overview & Hackathon Target
- **Event:** QNX Global Hackathon 2026 (Devpost)
- **Submission Deadline:** December 15, 2026
- **Primary Track:** Robotics and Medical
- **Key Technical Focus:**
  - Native QNX 8.0 microkernel IPC, real-time priority scheduling (`SCHED_FIFO`), process-level fault isolation & live recovery, and `ClockCycles()` instrumentation
  - Reproducible developer Codelab (`docs/CODELAB.md`) covering build, cross-compile, and verification on QNX 8.0
- **Target Platform:** QNX Software Development Platform (SDP) 8.0 (*QNX Everywhere*), running on **QEMU** (`x86_64` / `aarch64`). No real hardware is available, so timing results are emulated (see `docs/VERIFICATION.md`).

## 2. Problem Statement
Autonomous Underwater Vehicles (AUVs) and 6-DoF vectored Remotely Operated Vehicles (ROVs) operate in mission-critical environments with strong ocean current disturbances, nonlinear drag, strict thruster saturation bounds, and risk of actuator or software module failure. Monolithic control stacks on general-purpose OSes suffer from scheduling jitter and single-point-of-failure crashes, while naive thruster clipping causes severe attitude drift or loss of control when thrusters saturate or fail.

## 3. Solution Summary
Build a **deterministic, zero-heap-allocation C/C++ 6-DoF ROV flight control stack** running natively on **QNX 8.0 RTOS**, decomposed into isolated microkernel processes communicating via native **QNX IPC (`MsgSend` / `MsgReceive` / `MsgReply`)**.

Core engineering highlights:
1. **Bounded Active-Set QP Control Allocator (8-Thruster Vectored ROV):** Solves the standard constrained weighted least-squares allocation problem ($\min \|W(B u - w_{\text{des}})\|^2$ subject to $u_{\min} \le u \le u_{\max}$) using fixed-size `6x8` / `8x8` linear algebra with bounded iterations—supporting **real-time thruster fault reconfiguration** (automatically reallocating thrust when 1 thruster fails mid-mission).
2. **Real-Time Disturbance Observer (DOB):** Estimates external ocean-current disturbance forces in real time using a fixed-capacity ring buffer and low-pass filter, feeding disturbance rejection into the 6-DoF controller.
3. **6-DoF Quaternion Attitude & Position Controller:** Textbook coupled quaternion attitude PD + damped translational tracking with velocity limiting and disturbance feedforward.
4. **Microkernel Fault Isolation & Live Recovery:** Demonstrates killing and automatically respawning an isolated control/estimator process (`dob_node` or `alloc_node`) mid-mission without crashing the vehicle loop or breaking real-time deadlines.

## 4. Vehicle Model (Generic 8-Thruster Vectored ROV)
Standard symmetric heavy-ROV configuration (inspired by open textbook ROV frames):
- **4 horizontal vectored thrusters** mounted at $\pm 45^\circ$ in the XY plane (surge, sway, yaw).
- **4 vertical thrusters** mounted symmetrically in Z (heave, roll, pitch).
- **Rigid-body 6-DoF plant** with linear + quadratic hydrodynamic drag, buoyancy/restoring torque, symmetric thrust bounds $[u_{\min}, u_{\max}]$, and configurable time-varying ocean current pulses.

## 5. System Architecture (QNX Microkernel Multi-Process)

```text
+-------------------+      QNX IPC (MsgSend/Reply)      +-------------------+
|    plant_sim      | --------------------------------> |     dob_node      |
| (6-DoF ROV plant  |  state (pos, vel, q, omega, f)    | (Current/Force    |
|  + current pulses)| <-------------------------------- |  Disturbance Obs) |
+-------------------+         f_ext_hat (3D)            +-------------------+
         |   ^                                                   |
         |   | thruster_cmd u[8]                                 v
         |   +------------------------------------------ +-------------------+
         |                                               |    alloc_node     |
         |         state + f_ext_hat                     | (Bounded QP 8-DOF |
         +---------------------------------------------> |  Thruster Alloc)  |
                                                         +-------------------+
                                                                 ^
                                              f_des, tau_des     |
                                                         +-------------------+
                                                         |     ctrl_node     |
                                                         | (6-DoF Quaternion |
                                                         |  & Wrench PD Law) |
                                                         +-------------------+
```

### Processes & QNX-Specific Features
| Process | Responsibility | QNX RTOS Feature Utilized |
| :--- | :--- | :--- |
| `plant_sim` | 6-DoF ROV dynamics + hydrodynamic drag + current pulse injector + telemetry logging | Periodic real-time timer (`timer_create` + `MsgReceivePulse`), cycle timing via `ClockCycles()` |
| `dob_node` | Real-time external current/force estimation (fixed-size ring buffer + low-pass filter) | Isolated address space, `name_attach()` / `MsgReceive()` IPC server |
| `ctrl_node` | 6-DoF quaternion error, damped position/velocity tracking, disturbance feedforward | Real-time scheduling (`SCHED_FIFO`), priority inheritance across IPC |
| `alloc_node` | Standard bounded active-set QP allocator (`6x8` effectiveness matrix $B$, box constraints $[u_{\min}, u_{\max}]$, live fault mask) | Isolated IPC service; bounded worst-case execution time (WCET) |
| `supervisor` *(optional)* | Watchdog & fault-injection harness (kills/respawns `dob_node` or injects single-thruster failure) | Showcases QNX microkernel fault isolation & rapid process recovery |

## 6. Technical Constraints & Non-Goals
### Must Have (Constraints)
- **Language:** C11 or C++17 (no heavy third-party runtime dependencies; fixed-size stack/static arrays only inside the real-time loop).
- **Zero Dynamic Allocation:** No `malloc`/`new` inside periodic plant, DOB, controller, or QP allocator steps.
- **100% Clean & Self-Contained:** Built from scratch using standard open robotics/control theory formulas; safe for public open-source publication on GitHub and Devpost.

### Out of Scope (Non-Goals)
- No ROS / ROS2 dependency.
- No heavy external optimization libraries (e.g., OSQP/CasADi) required at runtime—use a compact, auditable, fixed-size C/C++ active-set QP solver.
- No computer vision, sonar SLAM, or global path planning in MVP.

## 7. Success Metrics & Verification Plan
Full, test-ID-level criteria live in [`docs/VERIFICATION.md`](docs/VERIFICATION.md). Summary:

1. **Math correctness (host):** allocator respects thrust limits and matches a reference solver; quaternion, DOB, and fault-mask checks (M1-M6).
2. **Plant checks:** momentum, terminal velocity, and time-step convergence (P1-P3).
3. **Closed-loop Monte Carlo (paired A/B, 100 seeds):** QP+DOB vs naive clipping under current pulses, saturation, and a thruster failure (S1-S5).
4. **Real-time on QNX (R1-R7):** no real hardware is available, so timing results come from emulation and are labeled **"emulated, not representative"**. Functional evidence (process fault isolation, host-vs-QNX parity, worst-case allocator iteration count) remains valid.

All results are **simulation results**: the plant is self-made and not validated against a real ROV. All numeric thresholds are proposals until calibrated on baseline runs.

Demos:
   - **Demo A (Current Disturbance + Saturation):** Naive clipping vs. Bounded QP Allocator + DOB under strong lateral ocean-current pulses.
   - **Demo B (Thruster Failure Reconfiguration):** Disabling 1 thruster mid-trajectory and verifying real-time QP reallocation.
   - **Demo C (QNX Process Fault Isolation):** Killing `dob_node` mid-flight, verifying safe fallback in `ctrl_node` and automatic respawn via `supervisor` without crashing `plant_sim`.

## 8. Proposed Repository Structure
```text
QNX/
├── PRD.md
├── README.md
├── CMakeLists.txt (or QNX Makefile)
├── include/
│   ├── ipc_protocol.h      # Fixed-size packed structs for QNX MsgSend/Reply
│   ├── math_6dof.h         # Vector3, Quaternion, fixed-size Matrix utilities
│   ├── rov_model.h         # 8-thruster vectored ROV parameters & effectiveness matrix B
│   ├── allocator_qp.h      # Standard bounded active-set QP thruster allocator
│   ├── dob.h               # Fixed-capacity Disturbance Observer
│   ├── controller_6dof.h   # 6-DoF quaternion + translation PD controller
│   └── plant_rov.h         # 6-DoF ROV dynamics + hydrodynamic drag + current pulses
├── src/
│   ├── core/               # Portable C/C++ implementation (host + QNX)
│   ├── qnx/                # QNX 8.0 IPC processes (plant_sim, dob_node, ctrl_node, alloc_node, supervisor)
│   └── host_sim/           # Portable host simulation runner for rapid verification
├── tests/                  # Unit tests (QP bounds, quaternion math, DOB, thruster fault)
├── tools/                  # Telemetry plotter (jitter histogram + 3D trajectory replay)
└── docs/                   # Architecture diagram, QNX setup guide / Codelab
```

## 9. Milestones (Target: December 15, 2026)
- **Phase 1 — Portable C/C++ Core & Unit Tests:** Implement `math_6dof`, `rov_model`, `allocator_qp`, `dob`, `controller_6dof`, and `plant_rov` with zero heap allocation; validate stability, current rejection, and thruster fault reallocation on host.
- **Phase 2 — QNX SDP 8.0 Setup & Native IPC Integration:** Boot QNX 8.0 target on QEMU, cross-compile all nodes (`qcc`), wire `name_attach` / `MsgSend` / `MsgReceive` / `MsgReply` + `SCHED_FIFO` + periodic timer pulses.
- **Phase 3 — Benchmarks, Fault-Recovery Demo & Packaging:** Collect `ClockCycles()` latency/jitter stats, run Demos A/B/C, generate plots, and finalize `README.md`, optional Codelab, and Devpost submission video.
