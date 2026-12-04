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
#include <string.h>

typedef struct {
    double pos_rmse_m;
    double att_rmse_rad;
    double overshoot_pct;
    double settling_time_s;
    double energy_u2;
    uint32_t max_qp_iter;
    bool constraint_ok;
    bool finite_ok;
} sim_metrics_t;

static sim_metrics_t run_episode(bool use_qp,
                                 bool use_dob,
                                 bool inject_current,
                                 bool inject_fault,
                                 rov_vec3_t target_pos,
                                 rov_quat_t target_quat,
                                 double duration_s,
                                 double dt,
                                 const char *traj_csv) {
    FILE *tfp = traj_csv ? fopen(traj_csv, "w") : NULL;
    if (tfp) {
        fprintf(tfp, "t,px,py,pz,att_err,u0,u1,u2,u3,u4,u5,u6,u7,fhat_x,fhat_y,fhat_z\n");
    }
    rov_model_params_t model;
    rov_allocator_qp_config_t qp_cfg;
    rov_dob_config_t dob_cfg;
    rov_ctrl_config_t ctrl_cfg;
    rov_plant_state_t plant;
    rov_plant_env_t env;
    rov_dob_state_t dob;

    rov_model_init_default(&model);
    rov_allocator_qp_config_default(&qp_cfg);
    rov_dob_config_default(&dob_cfg);
    rov_ctrl_config_default(&ctrl_cfg);
    rov_plant_state_init(&plant);
    rov_plant_env_init(&env);
    rov_dob_reset(&dob);

    ctrl_cfg.compensate_dob = use_dob;

    rov_setpoint_t sp;
    sp.pos_world = target_pos;
    sp.vel_world = rov_vec3_zero();
    sp.quat_des = rov_quat_normalize(target_quat);
    sp.omega_body = rov_vec3_zero();

    const int steps = (int)(duration_s / dt);
    double pos_err_sq_sum = 0.0;
    double att_err_sq_sum = 0.0;
    double energy_sum = 0.0;
    double max_pos_x = 0.0;
    double settle_t = duration_s;
    bool in_band = false;
    uint32_t max_iter = 0U;
    bool constraint_ok = true;
    bool finite_ok = true;

    double u_cmd[ROV_NUM_THRUSTERS] = {0.0};
    rov_vec3_t f_hat = rov_vec3_zero();

    for (int k = 0; k < steps; ++k) {
        double t = (double)k * dt;

        if (inject_current && t >= 2.0 && t <= 7.0) {
            env.current_vel_world = rov_vec3_make(0.35, 0.85, -0.20);
            env.ext_torque_body = rov_vec3_make(0.25, -0.20, 0.30);
        } else if (inject_fault) {
            env.current_vel_world = rov_vec3_make(0.25, 0.30, -0.05);
            env.ext_torque_body = rov_vec3_zero();
        } else {
            env.current_vel_world = rov_vec3_zero();
            env.ext_torque_body = rov_vec3_zero();
        }

        uint8_t fault_mask = (inject_fault && t >= 4.0) ? (uint8_t)(1U << 0) : 0U;
        env.fault_mask = fault_mask;

        double w_des[ROV_NUM_AXES];
        rov_ctrl_compute_wrench(&ctrl_cfg, &model,
                                plant.pos_world, plant.vel_world,
                                plant.quat, plant.omega_body,
                                &sp, f_hat, w_des);

        if (use_qp) {
            rov_allocator_qp_info_t info;
            rov_allocator_qp_solve(&model, &qp_cfg, w_des, fault_mask, u_cmd, &info);
            if (info.iterations > max_iter) {
                max_iter = info.iterations;
            }
        } else {
            rov_allocator_naive_clip(&model, w_des, fault_mask, false, u_cmd);
        }

        for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
            if (!isfinite(u_cmd[i]) ||
                u_cmd[i] < model.u_min[i] - 1e-12 ||
                u_cmd[i] > model.u_max[i] + 1e-12) {
                constraint_ok = false;
            }
            double u_actual = ((fault_mask & (uint8_t)(1U << i)) != 0U) ? 0.0 : u_cmd[i];
            energy_sum += u_actual * u_actual * dt;
        }

        if (!rov_plant_step_rk4(&plant, &model, &env, u_cmd, dt)) {
            finite_ok = false;
            break;
        }

        if (use_dob) {
            double u_obs[ROV_NUM_THRUSTERS];
            for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
                u_obs[i] = ((fault_mask & (uint8_t)(1U << i)) != 0U) ? 0.0 : u_cmd[i];
            }
            f_hat = rov_dob_update(&dob, &dob_cfg, &model,
                                   plant.quat, plant.vel_world, plant.omega_body,
                                   u_obs, dt);
        }

        rov_vec3_t pos_err = rov_vec3_sub(sp.pos_world, plant.pos_world);
        rov_vec3_t att_err = rov_quat_error_body(sp.quat_des, plant.quat);
        double pe = rov_vec3_norm(pos_err);
        double ae = rov_vec3_norm(att_err);

        if (tfp && (k % 4 == 0)) {
            double u_log[ROV_NUM_THRUSTERS];
            for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
                u_log[i] = ((fault_mask & (uint8_t)(1U << i)) != 0U) ? 0.0 : u_cmd[i];
            }
            fprintf(tfp, "%.4f,%.5f,%.5f,%.5f,%.6f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f\n",
                    t, plant.pos_world.x, plant.pos_world.y, plant.pos_world.z, ae,
                    u_log[0], u_log[1], u_log[2], u_log[3],
                    u_log[4], u_log[5], u_log[6], u_log[7],
                    f_hat.x, f_hat.y, f_hat.z);
        }

        pos_err_sq_sum += pe * pe;
        att_err_sq_sum += ae * ae;

        if (plant.pos_world.x > max_pos_x) {
            max_pos_x = plant.pos_world.x;
        }
        double target_norm = rov_vec3_norm(target_pos);
        if (target_norm > 1e-6) {
            if (pe <= 0.02 * target_norm) {
                if (!in_band) {
                    in_band = true;
                    settle_t = t;
                }
            } else {
                in_band = false;
                settle_t = duration_s;
            }
        }
    }

    sim_metrics_t m;
    if (tfp) {
        fclose(tfp);
    }
    m.pos_rmse_m = sqrt(pos_err_sq_sum / (double)steps);
    m.att_rmse_rad = sqrt(att_err_sq_sum / (double)steps);
    m.overshoot_pct = (target_pos.x > 1e-6)
        ? fmax(0.0, (max_pos_x - target_pos.x) / target_pos.x * 100.0)
        : 0.0;
    m.settling_time_s = settle_t;
    m.energy_u2 = energy_sum;
    m.max_qp_iter = max_iter;
    m.constraint_ok = constraint_ok;
    m.finite_ok = finite_ok;
    return m;
}

int main(int argc, char **argv) {
    bool dump_traj = (argc > 1 && strcmp(argv[1], "--traj") == 0);
    const double dt = 0.005;
    const double T = 12.0;
    const double deg2rad = 3.14159265358979323846 / 180.0;
    const rov_quat_t demo_quat = rov_quat_from_euler_zyx(10.0 * deg2rad, -8.0 * deg2rad, 35.0 * deg2rad);

    printf("=== Host Closed-Loop Baseline Preview (12s, dt=5ms) ===\n");

    sim_metrics_t s1 = run_episode(true, true, false, false,
                                   rov_vec3_make(2.0, 0.0, 0.0), rov_quat_identity(), T, dt, NULL);
    printf("[S1 preview] Step setpoint (no dist): pos_rmse=%.8f m, att_rmse=%.8f rad, E=%.4f, overshoot=%.2f%%, settle=%.2f s, max_iter=%u\n",
           s1.pos_rmse_m, s1.att_rmse_rad, s1.energy_u2, s1.overshoot_pct, s1.settling_time_s, s1.max_qp_iter);

    sim_metrics_t s2_naive = run_episode(false, false, true, false,
                                         rov_vec3_make(2.0, 1.0, 0.5), demo_quat, T, dt,
                                         dump_traj ? "build/traj_demo_a_naive.csv" : NULL);
    sim_metrics_t s2_qp = run_episode(true, true, true, false,
                                      rov_vec3_make(2.0, 1.0, 0.5), demo_quat, T, dt,
                                      dump_traj ? "build/traj_demo_a_qp.csv" : NULL);
    printf("[Demo A preview] Current pulse - Naive+NoDOB: pos_rmse=%.8f m, att_rmse=%.8f rad, E=%.4f\n",
           s2_naive.pos_rmse_m, s2_naive.att_rmse_rad, s2_naive.energy_u2);
    printf("[Demo A preview] Current pulse - QP+DOB:      pos_rmse=%.8f m, att_rmse=%.8f rad, E=%.4f, max_iter=%u\n",
           s2_qp.pos_rmse_m, s2_qp.att_rmse_rad, s2_qp.energy_u2, s2_qp.max_qp_iter);

    sim_metrics_t s4_nofault = run_episode(false, true, false, true,
                                           rov_vec3_make(2.0, 1.0, 0.5), demo_quat, T, dt,
                                           dump_traj ? "build/traj_demo_b_naive.csv" : NULL);
    sim_metrics_t s4_qp = run_episode(true, true, false, true,
                                      rov_vec3_make(2.0, 1.0, 0.5), demo_quat, T, dt,
                                      dump_traj ? "build/traj_demo_b_qp.csv" : NULL);
    printf("[Demo B preview] T0 fault @4s - Naive (unaware): pos_rmse=%.8f m, att_rmse=%.8f rad, E=%.4f\n",
           s4_nofault.pos_rmse_m, s4_nofault.att_rmse_rad, s4_nofault.energy_u2);
    printf("[Demo B preview] T0 fault @4s - QP (reconfig):   pos_rmse=%.8f m, att_rmse=%.8f rad, E=%.4f, max_iter=%u\n",
           s4_qp.pos_rmse_m, s4_qp.att_rmse_rad, s4_qp.energy_u2, s4_qp.max_qp_iter);

    return (s1.finite_ok && s2_qp.finite_ok && s4_qp.finite_ok) ? 0 : 1;
}
