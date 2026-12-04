#!/usr/bin/env python3
"""
M4 cross-check: compare C11 bounded active-set QP allocator (build/librov_core.so)
against scipy.optimize.lsq_linear over 10,000 randomized test cases.
"""

import ctypes
import math
import os
import sys
import numpy as np
from scipy.optimize import lsq_linear


class RovVec3(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double), ("z", ctypes.c_double)]


class RovModelParams(ctypes.Structure):
    _fields_ = [
        ("mass_kg", ctypes.c_double),
        ("inertia_diag", RovVec3),
        ("gravity_mps2", ctypes.c_double),
        ("buoyancy_force_n", ctypes.c_double),
        ("cog_body_m", RovVec3),
        ("cob_body_m", RovVec3),
        ("drag_lin_force", RovVec3),
        ("drag_quad_force", RovVec3),
        ("drag_lin_torque", RovVec3),
        ("drag_quad_torque", RovVec3),
        ("u_min", ctypes.c_double * 8),
        ("u_max", ctypes.c_double * 8),
        ("B", (ctypes.c_double * 8) * 6),
    ]


class RovAllocatorQpConfig(ctypes.Structure):
    _fields_ = [
        ("axis_weights", ctypes.c_double * 6),
        ("reg_lambda", ctypes.c_double),
        ("max_iterations", ctypes.c_uint32),
        ("tol", ctypes.c_double),
    ]


class RovAllocatorQpInfo(ctypes.Structure):
    _fields_ = [
        ("converged", ctypes.c_bool),
        ("iterations", ctypes.c_uint32),
        ("objective", ctypes.c_double),
        ("wrench_residual_norm", ctypes.c_double),
    ]


def main() -> int:
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    lib_path = os.path.join(repo_root, "build", "librov_core.so")
    if not os.path.exists(lib_path):
        print(f"ERROR: shared library not found: {lib_path}", file=sys.stderr)
        return 2

    lib = ctypes.CDLL(lib_path)
    lib.rov_model_init_default.argtypes = [ctypes.POINTER(RovModelParams)]
    lib.rov_allocator_qp_config_default.argtypes = [ctypes.POINTER(RovAllocatorQpConfig)]
    lib.rov_allocator_qp_solve.argtypes = [
        ctypes.POINTER(RovModelParams),
        ctypes.POINTER(RovAllocatorQpConfig),
        ctypes.POINTER(ctypes.c_double),
        ctypes.c_uint8,
        ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(RovAllocatorQpInfo),
    ]
    lib.rov_allocator_qp_solve.restype = ctypes.c_bool

    model = RovModelParams()
    cfg = RovAllocatorQpConfig()
    lib.rov_model_init_default(ctypes.byref(model))
    lib.rov_allocator_qp_config_default(ctypes.byref(cfg))

    B = np.array([[model.B[r][c] for c in range(8)] for r in range(6)], dtype=np.float64)
    W = np.array([cfg.axis_weights[a] for a in range(6)], dtype=np.float64)
    u_min_base = np.array([model.u_min[i] for i in range(8)], dtype=np.float64)
    u_max_base = np.array([model.u_max[i] for i in range(8)], dtype=np.float64)
    lam = float(cfg.reg_lambda)

    A_reg = np.vstack([W[:, None] * B, math.sqrt(lam) * np.eye(8)])

    rng = np.random.default_rng(20261204)
    n_cases = 10000

    max_obj_gap_reg = 0.0
    max_obj_gap_unreg = 0.0
    max_u_diff = 0.0
    max_iter = 0
    non_conv = 0

    w_c = (ctypes.c_double * 6)()
    u_c = (ctypes.c_double * 8)()
    info = RovAllocatorQpInfo()

    for k in range(n_cases):
        if k % 3 == 0:
            # Feasible demand inside bounds
            u_rand = rng.uniform(0.8 * u_min_base, 0.8 * u_max_base)
            w_np = B @ u_rand
        elif k % 3 == 1:
            # Moderate/saturated demand
            w_np = rng.uniform(-80.0, 80.0, size=6)
        else:
            # Heavy infeasible demand
            w_np = rng.uniform(-300.0, 300.0, size=6)

        fault_mask = int((1 << (k % 8)) if (k % 5 == 0) else 0)
        for a in range(6):
            w_c[a] = float(w_np[a])

        ok = lib.rov_allocator_qp_solve(
            ctypes.byref(model),
            ctypes.byref(cfg),
            w_c,
            ctypes.c_uint8(fault_mask),
            u_c,
            ctypes.byref(info),
        )
        if not ok or not info.converged:
            non_conv += 1
        if info.iterations > max_iter:
            max_iter = int(info.iterations)

        u_sol = np.array([u_c[i] for i in range(8)], dtype=np.float64)

        active_cols = [i for i in range(8) if not ((fault_mask >> i) & 1)]
        lb_sub = u_min_base[active_cols]
        ub_sub = u_max_base[active_cols]
        A_reg_sub = A_reg[:, active_cols]
        A_unreg_sub = (W[:, None] * B)[:, active_cols]

        b_reg = np.concatenate([W * w_np, np.zeros(8)])
        res_reg = lsq_linear(A_reg_sub, b_reg, bounds=(lb_sub, ub_sub), method="bvls", tol=1e-12)
        u_ref_reg = np.zeros(8, dtype=np.float64)
        u_ref_reg[active_cols] = res_reg.x

        obj_c_reg = 0.5 * float(np.sum((A_reg @ u_sol - b_reg) ** 2))
        obj_ref_reg = float(res_reg.cost)
        gap_reg = abs(obj_c_reg - obj_ref_reg)
        if gap_reg > max_obj_gap_reg:
            max_obj_gap_reg = gap_reg

        u_diff = float(np.max(np.abs(u_sol - u_ref_reg)))
        if u_diff > max_u_diff:
            max_u_diff = u_diff

        # Also check unregularized lsq_linear objective gap (method='bvls' avoids TRF early stop on rank-deficient B)
        res_unreg = lsq_linear(A_unreg_sub, W * w_np, bounds=(lb_sub, ub_sub), method="bvls", tol=1e-12)
        obj_c_unreg = 0.5 * float(np.sum((W * (B @ u_sol - w_np)) ** 2))
        gap_unreg = abs(obj_c_unreg - float(res_unreg.cost))
        if gap_unreg > max_obj_gap_unreg:
            max_obj_gap_unreg = gap_unreg

    passed = (non_conv == 0) and (max_obj_gap_reg < 1e-6) and (max_obj_gap_unreg < 1e-6)
    print(
        f"[M4] SciPy lsq_linear cross-check ({n_cases} cases): "
        f"non_conv={non_conv}, max_iter={max_iter}, "
        f"max_obj_gap_reg={max_obj_gap_reg:.3e}, "
        f"max_obj_gap_unreg={max_obj_gap_unreg:.3e}, "
        f"max_u_diff={max_u_diff:.3e} -> {'PASS' if passed else 'FAIL'}"
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
