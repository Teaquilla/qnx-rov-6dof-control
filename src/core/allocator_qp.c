#include "allocator_qp.h"

#include <math.h>
#include <stddef.h>
#include <stdint.h>

void rov_allocator_qp_config_default(rov_allocator_qp_config_t *cfg) {
    if (!cfg) {
        return;
    }
    cfg->axis_weights[0] = 1.0;
    cfg->axis_weights[1] = 1.0;
    cfg->axis_weights[2] = 1.0;
    cfg->axis_weights[3] = 12.0; /* Scale by ~1/L and prioritize roll/pitch/yaw under saturation */
    cfg->axis_weights[4] = 12.0;
    cfg->axis_weights[5] = 10.0;
    cfg->reg_lambda = 1e-9;
    cfg->max_iterations = ROV_QP_DEFAULT_MAX_ITER;
    cfg->tol = 1e-10;
}

static double compute_objective(const rov_la_mat_t *H,
                                const double g[ROV_NUM_THRUSTERS],
                                double c0,
                                const double u[ROV_NUM_THRUSTERS]) {
    double quad = 0.0;
    double lin = 0.0;
    for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
        double hu = 0.0;
        for (size_t j = 0; j < ROV_NUM_THRUSTERS; ++j) {
            hu += H->m[i][j] * u[j];
        }
        quad += u[i] * hu;
        lin += g[i] * u[i];
    }
    return 0.5 * quad + lin + c0;
}

static double compute_wrench_residual(const rov_model_params_t *model,
                                      const double w_des[ROV_NUM_AXES],
                                      const double u[ROV_NUM_THRUSTERS]) {
    double err_sq = 0.0;
    for (size_t a = 0; a < ROV_NUM_AXES; ++a) {
        double bu = 0.0;
        for (size_t j = 0; j < ROV_NUM_THRUSTERS; ++j) {
            bu += model->B[a][j] * u[j];
        }
        double diff = bu - w_des[a];
        err_sq += diff * diff;
    }
    return sqrt(err_sq);
}

bool rov_allocator_qp_solve(const rov_model_params_t *model,
                            const rov_allocator_qp_config_t *cfg,
                            const double w_des[ROV_NUM_AXES],
                            uint8_t fault_mask,
                            double u_out[ROV_NUM_THRUSTERS],
                            rov_allocator_qp_info_t *info_out) {
    if (!model || !cfg || !w_des || !u_out) {
        return false;
    }

    for (size_t a = 0; a < ROV_NUM_AXES; ++a) {
        if (!isfinite(w_des[a]) || !isfinite(cfg->axis_weights[a])) {
            return false;
        }
    }

    rov_la_mat_t H = {{{0.0}}};
    double g[ROV_NUM_THRUSTERS] = {0.0};
    double c0 = 0.0;

    for (size_t a = 0; a < ROV_NUM_AXES; ++a) {
        double w2 = cfg->axis_weights[a] * cfg->axis_weights[a];
        c0 += 0.5 * w2 * w_des[a] * w_des[a];
        for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
            double w2b = w2 * model->B[a][i];
            g[i] -= w2b * w_des[a];
            for (size_t j = 0; j < ROV_NUM_THRUSTERS; ++j) {
                H.m[i][j] += w2b * model->B[a][j];
            }
        }
    }

    double reg = (cfg->reg_lambda > 1e-12) ? cfg->reg_lambda : 1e-12;
    for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
        H.m[i][i] += reg;
    }

    double lb[ROV_NUM_THRUSTERS];
    double ub[ROV_NUM_THRUSTERS];
    double u[ROV_NUM_THRUSTERS];
    /* active[i]: 0 = free, -1 = lower bound, +1 = upper bound, 2 = permanently fixed */
    int8_t active[ROV_NUM_THRUSTERS];

    for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
        if ((fault_mask & (uint8_t)(1U << i)) != 0U) {
            lb[i] = 0.0;
            ub[i] = 0.0;
        } else {
            lb[i] = model->u_min[i];
            ub[i] = model->u_max[i];
            if (lb[i] > ub[i]) {
                double mid = 0.5 * (lb[i] + ub[i]);
                lb[i] = mid;
                ub[i] = mid;
            }
        }

        u[i] = 0.0;
        if (u[i] < lb[i]) {
            u[i] = lb[i];
        } else if (u[i] > ub[i]) {
            u[i] = ub[i];
        }

        if (fabs(ub[i] - lb[i]) <= 1e-15) {
            active[i] = 2;
        } else {
            active[i] = 0;
        }
    }

    const uint32_t max_iter = (cfg->max_iterations > 0U) ? cfg->max_iterations : ROV_QP_DEFAULT_MAX_ITER;
    const double tol = (cfg->tol > 0.0) ? cfg->tol : 1e-10;
    const double grad_tol = 1e-9;
    const double step_tol = 1e-11;

    bool converged = false;
    uint32_t iter = 0U;
    double prev_obj = compute_objective(&H, g, c0, u);
    uint32_t stall_count = 0U;

    for (iter = 0U; iter < max_iter; ++iter) {
        size_t free_idx[ROV_NUM_THRUSTERS];
        size_t n_free = 0U;
        double grad[ROV_NUM_THRUSTERS];
        double grad_free_inf = 0.0;

        for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
            double grad_i = g[i];
            for (size_t j = 0; j < ROV_NUM_THRUSTERS; ++j) {
                grad_i += H.m[i][j] * u[j];
            }
            grad[i] = grad_i;
            if (active[i] == 0) {
                free_idx[n_free++] = i;
                double ag = fabs(grad_i);
                if (ag > grad_free_inf) {
                    grad_free_inf = ag;
                }
            }
        }

        double p[ROV_NUM_THRUSTERS] = {0.0};
        double p_inf = 0.0;
        bool at_subspace_min = (n_free == 0U) || (grad_free_inf <= grad_tol);

        if (!at_subspace_min) {
            rov_la_mat_t H_ff = {{{0.0}}};
            double rhs[ROV_LA_MAX_DIM] = {0.0};
            double p_free[ROV_LA_MAX_DIM] = {0.0};

            for (size_t r = 0; r < n_free; ++r) {
                size_t ir = free_idx[r];
                rhs[r] = -grad[ir];
                for (size_t c = 0; c < n_free; ++c) {
                    H_ff.m[r][c] = H.m[ir][free_idx[c]];
                }
            }

            if (!rov_cholesky_solve(n_free, &H_ff, rhs, p_free)) {
                break;
            }

            for (size_t r = 0; r < n_free; ++r) {
                size_t ir = free_idx[r];
                p[ir] = p_free[r];
                double ap = fabs(p[ir]);
                if (ap > p_inf) {
                    p_inf = ap;
                }
            }

            if (p_inf <= step_tol) {
                at_subspace_min = true;
            }
        }

        if (at_subspace_min) {
            /* Free-subspace minimum reached: check KKT multipliers on active bounds */
            int drop_idx = -1;
            double max_viol = tol;
            bool use_bland = (stall_count >= 4U);

            for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
                double viol = 0.0;
                if (active[i] == -1) {
                    viol = -grad[i]; /* Optimal requires grad[i] >= 0 */
                } else if (active[i] == +1) {
                    viol = grad[i];  /* Optimal requires grad[i] <= 0 */
                } else {
                    continue;
                }

                if (viol > tol) {
                    if (use_bland) {
                        drop_idx = (int)i;
                        break;
                    }
                    if (viol > max_viol) {
                        max_viol = viol;
                        drop_idx = (int)i;
                    }
                }
            }

            if (drop_idx < 0) {
                converged = true;
                break;
            }

            active[drop_idx] = 0;
            stall_count++;
        } else {
            /* Compute maximum feasible step alpha in [0, 1] */
            double alpha = 1.0;
            int block_idx = -1;
            int8_t block_side = 0;

            for (size_t r = 0; r < n_free; ++r) {
                size_t i = free_idx[r];
                if (p[i] < -1e-15) {
                    double cand = (lb[i] - u[i]) / p[i];
                    if (cand < 0.0) {
                        cand = 0.0;
                    }
                    if (cand < alpha) {
                        alpha = cand;
                        block_idx = (int)i;
                        block_side = -1;
                    }
                } else if (p[i] > 1e-15) {
                    double cand = (ub[i] - u[i]) / p[i];
                    if (cand < 0.0) {
                        cand = 0.0;
                    }
                    if (cand < alpha) {
                        alpha = cand;
                        block_idx = (int)i;
                        block_side = +1;
                    }
                }
            }

            for (size_t r = 0; r < n_free; ++r) {
                size_t i = free_idx[r];
                u[i] += alpha * p[i];
                if (u[i] < lb[i]) {
                    u[i] = lb[i];
                } else if (u[i] > ub[i]) {
                    u[i] = ub[i];
                }
            }

            if (block_idx >= 0) {
                u[block_idx] = (block_side < 0) ? lb[block_idx] : ub[block_idx];
                active[block_idx] = block_side;
            }

            double cur_obj = compute_objective(&H, g, c0, u);
            if (cur_obj < prev_obj - 1e-14) {
                prev_obj = cur_obj;
                stall_count = 0U;
            } else {
                stall_count++;
            }
        }
    }

    for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
        if ((fault_mask & (uint8_t)(1U << i)) != 0U) {
            u_out[i] = 0.0;
        } else {
            double val = u[i];
            if (!isfinite(val)) {
                val = 0.0;
            }
            if (val < lb[i]) {
                val = lb[i];
            } else if (val > ub[i]) {
                val = ub[i];
            }
            u_out[i] = val;
        }
    }

    if (info_out) {
        info_out->converged = converged;
        info_out->iterations = converged ? (iter + 1U) : iter;
        info_out->objective = compute_objective(&H, g, c0, u_out);
        info_out->wrench_residual_norm = compute_wrench_residual(model, w_des, u_out);
    }

    return converged;
}

bool rov_allocator_naive_clip(const rov_model_params_t *model,
                              const double w_des[ROV_NUM_AXES],
                              uint8_t fault_mask,
                              bool apply_fault_mask,
                              double u_out[ROV_NUM_THRUSTERS]) {
    if (!model || !w_des || !u_out) {
        return false;
    }

    /* Minimum-norm unconstrained pseudoinverse: u = B^T * (B * B^T)^{-1} * w_des */
    rov_la_mat_t BBt = {{{0.0}}};
    double b_rhs[ROV_LA_MAX_DIM] = {0.0};
    double y[ROV_LA_MAX_DIM] = {0.0};

    for (size_t r = 0; r < ROV_NUM_AXES; ++r) {
        b_rhs[r] = w_des[r];
        for (size_t c = 0; c < ROV_NUM_AXES; ++c) {
            double s = 0.0;
            for (size_t k = 0; k < ROV_NUM_THRUSTERS; ++k) {
                s += model->B[r][k] * model->B[c][k];
            }
            BBt.m[r][c] = s;
        }
        BBt.m[r][r] += 1e-12;
    }

    if (!rov_cholesky_solve(ROV_NUM_AXES, &BBt, b_rhs, y)) {
        for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
            u_out[i] = 0.0;
        }
        return false;
    }

    for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
        double ui = 0.0;
        for (size_t r = 0; r < ROV_NUM_AXES; ++r) {
            ui += model->B[r][i] * y[r];
        }
        u_out[i] = ui;
    }

    uint8_t mask = apply_fault_mask ? fault_mask : 0U;
    rov_model_apply_limits_and_faults(model, mask, u_out);
    return true;
}
