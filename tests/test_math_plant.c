#include "allocator_qp.h"
#include "controller_6dof.h"
#include "dob.h"
#include "math_6dof.h"
#include "plant_rov.h"
#include "rov_model.h"

#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

/* Deterministic PRNG (xorshift64*) for reproducible test vectors */
typedef struct {
    uint64_t state;
} rng_t;

static double rng_uniform(rng_t *rng, double lo, double hi) {
    uint64_t x = rng->state;
    x ^= x >> 12;
    x ^= x << 25;
    x ^= x >> 27;
    rng->state = x;
    uint64_t r = x * 0x2545F4914F6CDD1DULL;
    double unit = (double)(r >> 11) * (1.0 / 9007199254740992.0);
    return lo + (hi - lo) * unit;
}

static bool test_m1_quaternion(void) {
    rng_t rng = {0x123456789ABCDEF0ULL};
    double max_rot_err = 0.0;
    double max_norm_err = 0.0;
    double max_mat_err = 0.0;

    for (int i = 0; i < 10000; ++i) {
        rov_vec3_t axis = rov_vec3_make(
            rng_uniform(&rng, -1.0, 1.0),
            rng_uniform(&rng, -1.0, 1.0),
            rng_uniform(&rng, -1.0, 1.0)
        );
        if (rov_vec3_norm(axis) < 1e-6) {
            axis = rov_vec3_make(0.0, 0.0, 1.0);
        }
        double angle = rng_uniform(&rng, -3.141592653589793, 3.141592653589793);
        rov_quat_t q = rov_quat_from_axis_angle(axis, angle);

        double norm_err = fabs(rov_quat_norm(q) - 1.0);
        if (norm_err > max_norm_err) {
            max_norm_err = norm_err;
        }

        rov_vec3_t v = rov_vec3_make(
            rng_uniform(&rng, -100.0, 100.0),
            rng_uniform(&rng, -100.0, 100.0),
            rng_uniform(&rng, -100.0, 100.0)
        );
        rov_vec3_t v_world = rov_quat_rotate_vec3(q, v);
        rov_vec3_t v_back = rov_quat_inv_rotate_vec3(q, v_world);
        double err = rov_vec3_norm(rov_vec3_sub(v_back, v));
        if (err > max_rot_err) {
            max_rot_err = err;
        }

        rov_mat3_t R = rov_quat_to_mat3(q);
        rov_vec3_t v_mat = rov_mat3_mul_vec3(&R, v);
        double merr = rov_vec3_norm(rov_vec3_sub(v_mat, v_world));
        if (merr > max_mat_err) {
            max_mat_err = merr;
        }
    }

    bool pass = (max_rot_err < 1e-9) && (max_norm_err < 1e-9) && (max_mat_err < 1e-9);
    printf("[M1] Quaternion rotate+inv: max_rot_err=%.3e, max_norm_err=%.3e, max_mat_err=%.3e -> %s\n",
           max_rot_err, max_norm_err, max_mat_err, pass ? "PASS" : "FAIL");
    return pass;
}

static bool test_m2_allocator_feasible(void) {
    rov_model_params_t model;
    rov_allocator_qp_config_t cfg;
    rov_model_init_default(&model);
    rov_allocator_qp_config_default(&cfg);

    rng_t rng = {0xCAFEBABE11223344ULL};
    double max_res = 0.0;
    uint32_t max_iter = 0U;
    int all_conv = 1;

    for (int k = 0; k < 5000; ++k) {
        /* Construct feasible demand w = B * u_true with u_true inside 80% of bounds */
        double u_true[ROV_NUM_THRUSTERS];
        for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
            u_true[i] = rng_uniform(&rng, 0.8 * model.u_min[i], 0.8 * model.u_max[i]);
        }
        double w[ROV_NUM_AXES] = {0.0};
        for (size_t a = 0; a < ROV_NUM_AXES; ++a) {
            for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
                w[a] += model.B[a][i] * u_true[i];
            }
        }

        double u_sol[ROV_NUM_THRUSTERS];
        rov_allocator_qp_info_t info;
        bool ok = rov_allocator_qp_solve(&model, &cfg, w, 0U, u_sol, &info);
        if (!ok || !info.converged) {
            all_conv = 0;
        }
        if (info.wrench_residual_norm > max_res) {
            max_res = info.wrench_residual_norm;
        }
        if (info.iterations > max_iter) {
            max_iter = info.iterations;
        }
    }

    bool pass = (all_conv == 1) && (max_res < 1e-6);
    printf("[M2] Allocator feasible (5000 cases): max_residual=%.3e, max_iter=%u -> %s\n",
           max_res, max_iter, pass ? "PASS" : "FAIL");
    return pass;
}

static bool test_m3_allocator_infeasible_and_bounds(void) {
    rov_model_params_t model;
    rov_allocator_qp_config_t cfg;
    rov_model_init_default(&model);
    rov_allocator_qp_config_default(&cfg);

    rng_t rng = {0x9988776655443322ULL};
    uint32_t max_iter = 0U;
    uint32_t non_conv = 0U;
    bool bounds_ok = true;
    bool finite_ok = true;

    /* 10^5 random + adversarial (extreme / near-parallel / active-limit) cases */
    for (int k = 0; k < 100000; ++k) {
        double w[ROV_NUM_AXES];
        double scale = (k % 5 == 0) ? 500.0 : ((k % 5 == 1) ? 120.0 : 40.0);
        for (size_t a = 0; a < ROV_NUM_AXES; ++a) {
            w[a] = rng_uniform(&rng, -scale, scale);
        }
        if (k % 10 == 2) {
            /* Near-parallel / extreme coupled surge+yaw+heave+roll */
            w[0] = 300.0;
            w[1] = 1e-4 * rng_uniform(&rng, -1.0, 1.0);
            w[5] = 80.0;
        }
        uint8_t fault = (k % 9 == 0) ? (uint8_t)(1U << (k % 8)) : 0U;

        double u_sol[ROV_NUM_THRUSTERS];
        rov_allocator_qp_info_t info;
        bool ok = rov_allocator_qp_solve(&model, &cfg, w, fault, u_sol, &info);
        if (!ok || !info.converged) {
            non_conv++;
        }
        if (info.iterations > max_iter) {
            max_iter = info.iterations;
        }
        for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
            if (!isfinite(u_sol[i])) {
                finite_ok = false;
            }
            if ((fault & (uint8_t)(1U << i)) != 0U) {
                if (fabs(u_sol[i]) > 1e-12) {
                    bounds_ok = false;
                }
            } else {
                if (u_sol[i] < model.u_min[i] - 1e-12 || u_sol[i] > model.u_max[i] + 1e-12) {
                    bounds_ok = false;
                }
            }
        }
    }

    bool pass = finite_ok && bounds_ok && (non_conv == 0U);
    printf("[M3/R1b] Allocator 100k random/adversarial: bounds=%s, finite=%s, non_conv=%u, max_iter=%u -> %s\n",
           bounds_ok ? "OK" : "BAD", finite_ok ? "OK" : "BAD", non_conv, max_iter, pass ? "PASS" : "FAIL");
    return pass;
}

static bool test_m5_fault_mask(void) {
    rov_model_params_t model;
    rov_allocator_qp_config_t cfg;
    rov_model_init_default(&model);
    rov_allocator_qp_config_default(&cfg);

    /* Demand pure surge + heave + yaw with each thruster individually faulted */
    const double w[ROV_NUM_AXES] = {20.0, 5.0, 18.0, 0.5, -0.4, 2.0};
    bool pass = true;
    double max_res = 0.0;

    for (uint8_t tid = 0U; tid < ROV_NUM_THRUSTERS; ++tid) {
        uint8_t mask = (uint8_t)(1U << tid);
        double u_sol[ROV_NUM_THRUSTERS];
        rov_allocator_qp_info_t info;
        bool ok = rov_allocator_qp_solve(&model, &cfg, w, mask, u_sol, &info);
        if (!ok || fabs(u_sol[tid]) > 1e-12) {
            pass = false;
        }
        for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
            if (!isfinite(u_sol[i]) || u_sol[i] < model.u_min[i] - 1e-12 || u_sol[i] > model.u_max[i] + 1e-12) {
                pass = false;
            }
        }
        if (info.wrench_residual_norm > max_res) {
            max_res = info.wrench_residual_norm;
        }
    }

    if (max_res > 1e-6) {
        pass = false;
    }

    printf("[M5] Single-thruster fault mask (all 8 cases): max_residual=%.3e -> %s\n",
           max_res, pass ? "PASS" : "FAIL");
    return pass;
}

static bool test_m6_dob_constant_force(void) {
    rov_model_params_t model;
    rov_plant_state_t plant;
    rov_plant_env_t env;
    rov_dob_config_t dob_cfg;
    rov_dob_state_t dob;

    rov_model_init_default(&model);
    rov_plant_state_init(&plant);
    rov_plant_env_init(&env);
    rov_dob_config_default(&dob_cfg);
    rov_dob_reset(&dob);

    const rov_vec3_t f_true = rov_vec3_make(12.0, -7.5, 4.0);
    env.ext_force_world = f_true;
    const double u_zero[ROV_NUM_THRUSTERS] = {0.0};
    const double dt = 0.005; /* 200 Hz */
    const int steps = 600;   /* 3.0 seconds */

    rov_vec3_t f_hat = rov_vec3_zero();
    for (int k = 0; k < steps; ++k) {
        rov_plant_step_rk4(&plant, &model, &env, u_zero, dt);
        f_hat = rov_dob_update(&dob, &dob_cfg, &model,
                               plant.quat, plant.vel_world, plant.omega_body,
                               u_zero, dt);
    }

    double err_norm = rov_vec3_norm(rov_vec3_sub(f_hat, f_true));
    double rel_err = err_norm / rov_vec3_norm(f_true);
    bool pass = (rel_err < 0.05);
    printf("[M6] DOB constant force: f_hat=(%.3f, %.3f, %.3f) vs true=(%.3f, %.3f, %.3f), rel_err=%.3f%% -> %s\n",
           f_hat.x, f_hat.y, f_hat.z, f_true.x, f_true.y, f_true.z, rel_err * 100.0,
           pass ? "PASS" : "FAIL");
    return pass;
}

static bool test_p1_momentum_conservation(void) {
    rov_model_params_t model;
    rov_plant_state_t plant;
    rov_plant_env_t env;

    rov_model_init_default(&model);
    rov_plant_state_init(&plant);
    rov_plant_env_init(&env);
    env.enable_drag = false;
    env.enable_restoring = false;

    plant.vel_world = rov_vec3_make(1.2, -0.7, 0.4);
    plant.quat = rov_quat_from_axis_angle(rov_vec3_make(1.0, 2.0, -1.0), 0.7);
    plant.omega_body = rov_vec3_make(0.8, -1.1, 0.5);

    const rov_vec3_t p0 = rov_plant_linear_momentum(&plant, &model);
    const rov_vec3_t L0 = rov_plant_angular_momentum_world(&plant, &model);
    const double p0_norm = rov_vec3_norm(p0);
    const double L0_norm = rov_vec3_norm(L0);

    const double u_zero[ROV_NUM_THRUSTERS] = {0.0};
    const double dt = 0.005;
    double max_p_drift = 0.0;
    double max_L_drift = 0.0;

    for (int k = 0; k < 2000; ++k) { /* 10.0 seconds */
        rov_plant_step_rk4(&plant, &model, &env, u_zero, dt);
        rov_vec3_t p = rov_plant_linear_momentum(&plant, &model);
        rov_vec3_t L = rov_plant_angular_momentum_world(&plant, &model);
        double dp = rov_vec3_norm(rov_vec3_sub(p, p0)) / p0_norm;
        double dL = rov_vec3_norm(rov_vec3_sub(L, L0)) / L0_norm;
        if (dp > max_p_drift) {
            max_p_drift = dp;
        }
        if (dL > max_L_drift) {
            max_L_drift = dL;
        }
    }

    bool pass = (max_p_drift < 1e-9) && (max_L_drift < 1e-9);
    printf("[P1] Momentum conservation (10s): rel_p_drift=%.3e, rel_L_drift=%.3e -> %s\n",
           max_p_drift, max_L_drift, pass ? "PASS" : "FAIL");
    return pass;
}

static bool test_p2_terminal_velocity(void) {
    rov_model_params_t model;
    rov_plant_state_t plant;
    rov_plant_env_t env;

    rov_model_init_default(&model);
    rov_plant_state_init(&plant);
    rov_plant_env_init(&env);
    env.enable_drag = true;
    env.enable_restoring = false;

    /* Pure surge thrust: equal u on T0..T3 gives Fx = 4 * (1/sqrt(2)) * u_val */
    const double u_val = 15.0;
    const double u_cmd[ROV_NUM_THRUSTERS] = {u_val, u_val, u_val, u_val, 0.0, 0.0, 0.0, 0.0};
    const double fx_const = 4.0 * 0.70710678118654752440 * u_val;

    /* Analytic terminal velocity: d_lin * v + d_quad * v^2 = fx_const */
    const double d_lin = model.drag_lin_force.x;
    const double d_quad = model.drag_quad_force.x;
    const double v_analytic = (-d_lin + sqrt(d_lin * d_lin + 4.0 * d_quad * fx_const)) / (2.0 * d_quad);

    const double dt = 0.005;
    for (int k = 0; k < 4000; ++k) { /* 20.0 seconds */
        rov_plant_step_rk4(&plant, &model, &env, u_cmd, dt);
    }

    double v_sim = plant.vel_world.x;
    double rel_err = fabs(v_sim - v_analytic) / v_analytic;
    bool pass = (rel_err < 0.01);
    printf("[P2] Terminal velocity: v_sim=%.6f m/s vs v_analytic=%.6f m/s, rel_err=%.3e -> %s\n",
           v_sim, v_analytic, rel_err, pass ? "PASS" : "FAIL");
    return pass;
}

static bool test_p3_timestep_convergence(void) {
    rov_model_params_t model;
    rov_model_init_default(&model);

    rov_plant_state_t s1, s2;
    rov_plant_env_t env;
    rov_plant_state_init(&s1);
    rov_plant_state_init(&s2);
    rov_plant_env_init(&env);
    env.current_vel_world = rov_vec3_make(0.25, -0.15, 0.05);

    /* Non-trivial coupled thruster input */
    const double u_cmd[ROV_NUM_THRUSTERS] = {14.0, 8.0, 12.0, 10.0, 3.0, -1.0, 2.5, -0.5};
    const double T = 5.0;
    const double dt1 = 0.01;
    const double dt2 = 0.005;
    const int n1 = (int)(T / dt1);
    const int n2 = (int)(T / dt2);

    for (int k = 0; k < n1; ++k) {
        rov_plant_step_rk4(&s1, &model, &env, u_cmd, dt1);
    }
    for (int k = 0; k < n2; ++k) {
        rov_plant_step_rk4(&s2, &model, &env, u_cmd, dt2);
    }

    double pos_diff = rov_vec3_norm(rov_vec3_sub(s1.pos_world, s2.pos_world));
    double pos_norm = rov_vec3_norm(s2.pos_world);
    double rel_pos_diff = pos_diff / ((pos_norm > 1e-6) ? pos_norm : 1.0);

    double vel_diff = rov_vec3_norm(rov_vec3_sub(s1.vel_world, s2.vel_world));
    double vel_norm = rov_vec3_norm(s2.vel_world);
    double rel_vel_diff = vel_diff / ((vel_norm > 1e-6) ? vel_norm : 1.0);

    bool pass = (rel_pos_diff < 0.01) && (rel_vel_diff < 0.01);
    printf("[P3] Time-step convergence (dt=0.01 vs 0.005): rel_pos_diff=%.3e, rel_vel_diff=%.3e -> %s\n",
           rel_pos_diff, rel_vel_diff, pass ? "PASS" : "FAIL");
    return pass;
}

int main(void) {
    printf("=== ROV 6-DoF Core Verification (Phase 1: M1-M3, M5-M6, P1-P3) ===\n");
    bool ok = true;
    ok &= test_m1_quaternion();
    ok &= test_m2_allocator_feasible();
    ok &= test_m3_allocator_infeasible_and_bounds();
    ok &= test_m5_fault_mask();
    ok &= test_m6_dob_constant_force();
    ok &= test_p1_momentum_conservation();
    ok &= test_p2_terminal_velocity();
    ok &= test_p3_timestep_convergence();

    printf("=== Summary: %s ===\n", ok ? "ALL PASSED" : "SOME FAILED");
    return ok ? 0 : 1;
}
