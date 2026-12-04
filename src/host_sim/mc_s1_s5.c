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

typedef struct {
    uint64_t state;
} mc_rng_t;

static double mc_uniform(mc_rng_t *rng, double lo, double hi) {
    uint64_t x = rng->state;
    x ^= x >> 12;
    x ^= x << 25;
    x ^= x >> 27;
    rng->state = x;
    uint64_t r = x * 0x2545F4914F6CDD1DULL;
    double u = (double)(r >> 11) * (1.0 / 9007199254740992.0);
    return lo + (hi - lo) * u;
}

typedef struct {
    double pos_rmse_m;
    double att_rmse_rad;
    double pre_fault_pos_rmse_m;
    double post_fault_pos_rmse_m;
    double post_fault_att_rmse_rad;
    double overshoot_pct;
    double settling_time_s;
    double energy_u2;
    uint32_t max_qp_iter;
    uint32_t bound_violations;
    bool has_nan;
    bool diverged;
} mc_metrics_t;

typedef struct {
    bool use_qp;
    bool use_dob;
    bool allocator_aware_of_fault;
    rov_vec3_t init_pos;
    rov_quat_t init_quat;
    rov_vec3_t target_pos;
    rov_quat_t target_quat;
    rov_vec3_t current_vel;
    double current_start_s;
    double current_end_s;
    uint8_t fault_mask;
    double fault_time_s;
    double duration_s;
    double dt;
} mc_case_t;

static mc_metrics_t run_case(const mc_case_t *c) {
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

    plant.pos_world = c->init_pos;
    plant.quat = rov_quat_normalize(c->init_quat);
    ctrl_cfg.compensate_dob = c->use_dob;

    rov_setpoint_t sp;
    sp.pos_world = c->target_pos;
    sp.vel_world = rov_vec3_zero();
    sp.quat_des = rov_quat_normalize(c->target_quat);
    sp.omega_body = rov_vec3_zero();

    const int steps = (int)(c->duration_s / c->dt + 0.5);
    const rov_vec3_t start_to_goal = rov_vec3_sub(sp.pos_world, c->init_pos);
    const double step_dist = rov_vec3_norm(start_to_goal);
    const rov_vec3_t step_dir = (step_dist > 1e-9)
        ? rov_vec3_scale(start_to_goal, 1.0 / step_dist)
        : rov_vec3_make(1.0, 0.0, 0.0);

    double pos_err_sq = 0.0;
    double att_err_sq = 0.0;
    double pre_pos_sq = 0.0;
    double post_pos_sq = 0.0;
    double post_att_sq = 0.0;
    int pre_n = 0;
    int post_n = 0;

    double max_proj = step_dist;
    double settle_t = c->duration_s;
    bool in_band = false;
    double energy = 0.0;
    uint32_t max_iter = 0U;
    uint32_t violations = 0U;
    bool has_nan = false;
    bool diverged = false;

    double u_cmd[ROV_NUM_THRUSTERS] = {0.0};
    rov_vec3_t f_hat = rov_vec3_zero();

    for (int k = 0; k < steps; ++k) {
        double t = (double)k * c->dt;

        if (t >= c->current_start_s && t <= c->current_end_s) {
            env.current_vel_world = c->current_vel;
        } else {
            env.current_vel_world = rov_vec3_zero();
        }

        uint8_t plant_fault = (c->fault_mask != 0U && t >= c->fault_time_s) ? c->fault_mask : 0U;
        uint8_t alloc_fault = (c->allocator_aware_of_fault) ? plant_fault : 0U;
        env.fault_mask = plant_fault;

        double w_des[ROV_NUM_AXES];
        rov_ctrl_compute_wrench(&ctrl_cfg, &model,
                                plant.pos_world, plant.vel_world,
                                plant.quat, plant.omega_body,
                                &sp, f_hat, w_des);

        if (c->use_qp) {
            rov_allocator_qp_info_t info;
            rov_allocator_qp_solve(&model, &qp_cfg, w_des, alloc_fault, u_cmd, &info);
            if (info.iterations > max_iter) {
                max_iter = info.iterations;
            }
        } else {
            rov_allocator_naive_clip(&model, w_des, alloc_fault, c->allocator_aware_of_fault, u_cmd);
        }

        double u_actual[ROV_NUM_THRUSTERS];
        for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
            if (!isfinite(u_cmd[i])) {
                has_nan = true;
                u_cmd[i] = 0.0;
            }
            if (u_cmd[i] < model.u_min[i] - 1e-9 || u_cmd[i] > model.u_max[i] + 1e-9) {
                violations++;
            }
            u_actual[i] = ((plant_fault & (uint8_t)(1U << i)) != 0U) ? 0.0 : u_cmd[i];
            energy += u_actual[i] * u_actual[i] * c->dt;
        }

        if (!rov_plant_step_rk4(&plant, &model, &env, u_cmd, c->dt)) {
            has_nan = true;
            diverged = true;
            break;
        }

        if (rov_vec3_norm(plant.pos_world) > 100.0 || rov_vec3_norm(plant.vel_world) > 50.0) {
            diverged = true;
        }

        if (c->use_dob) {
            f_hat = rov_dob_update(&dob, &dob_cfg, &model,
                                   plant.quat, plant.vel_world, plant.omega_body,
                                   u_actual, c->dt);
            if (!rov_vec3_is_finite(f_hat)) {
                has_nan = true;
            }
        }

        double pe = rov_vec3_norm(rov_vec3_sub(sp.pos_world, plant.pos_world));
        double ae = rov_vec3_norm(rov_quat_error_body(sp.quat_des, plant.quat));
        pos_err_sq += pe * pe;
        att_err_sq += ae * ae;

        if (c->fault_mask != 0U) {
            if (t < c->fault_time_s) {
                pre_pos_sq += pe * pe;
                pre_n++;
            } else {
                post_pos_sq += pe * pe;
                post_att_sq += ae * ae;
                post_n++;
            }
        }

        if (step_dist > 1e-6) {
            double proj = rov_vec3_dot(rov_vec3_sub(plant.pos_world, c->init_pos), step_dir);
            if (proj > max_proj) {
                max_proj = proj;
            }
            if (pe <= 0.02 * step_dist) {
                if (!in_band) {
                    in_band = true;
                    settle_t = t;
                }
            } else {
                in_band = false;
                settle_t = c->duration_s;
            }
        }
    }

    mc_metrics_t m;
    m.pos_rmse_m = sqrt(pos_err_sq / (double)steps);
    m.att_rmse_rad = sqrt(att_err_sq / (double)steps);
    m.pre_fault_pos_rmse_m = (pre_n > 0) ? sqrt(pre_pos_sq / (double)pre_n) : 0.0;
    m.post_fault_pos_rmse_m = (post_n > 0) ? sqrt(post_pos_sq / (double)post_n) : 0.0;
    m.post_fault_att_rmse_rad = (post_n > 0) ? sqrt(post_att_sq / (double)post_n) : 0.0;
    m.overshoot_pct = (step_dist > 1e-6)
        ? fmax(0.0, (max_proj - step_dist) / step_dist * 100.0)
        : 0.0;
    m.settling_time_s = settle_t;
    m.energy_u2 = energy;
    m.max_qp_iter = max_iter;
    m.bound_violations = violations;
    m.has_nan = has_nan;
    m.diverged = diverged;
    return m;
}

static rov_quat_t random_small_quat(mc_rng_t *rng, double max_angle_rad) {
    rov_vec3_t axis = rov_vec3_make(
        mc_uniform(rng, -1.0, 1.0),
        mc_uniform(rng, -1.0, 1.0),
        mc_uniform(rng, -1.0, 1.0)
    );
    if (rov_vec3_norm(axis) < 1e-6) {
        axis = rov_vec3_make(0.0, 0.0, 1.0);
    }
    return rov_quat_from_axis_angle(axis, mc_uniform(rng, -max_angle_rad, max_angle_rad));
}

static void write_row(FILE *fp, const char *scenario, int seed, const char *method,
                      const mc_metrics_t *m) {
    fprintf(fp, "%s,%d,%s,%.6f,%.6f,%.6f,%.6f,%.6f,%.4f,%.4f,%.4f,%u,%u,%d,%d\n",
            scenario, seed, method,
            m->pos_rmse_m, m->att_rmse_rad,
            m->pre_fault_pos_rmse_m, m->post_fault_pos_rmse_m, m->post_fault_att_rmse_rad,
            m->overshoot_pct, m->settling_time_s, m->energy_u2,
            m->max_qp_iter, m->bound_violations,
            m->has_nan ? 1 : 0, m->diverged ? 1 : 0);
}

int main(int argc, char **argv) {
    const char *csv_path = (argc > 1) ? argv[1] : "build/mc_results.csv";
    FILE *fp = fopen(csv_path, "w");
    if (!fp) {
        fprintf(stderr, "Failed to open output CSV: %s\n", csv_path);
        return 1;
    }

    fprintf(fp,
            "scenario,seed,method,pos_rmse_m,att_rmse_rad,"
            "pre_fault_pos_rmse_m,post_fault_pos_rmse_m,post_fault_att_rmse_rad,"
            "overshoot_pct,settling_time_s,energy_u2,max_qp_iter,"
            "bound_violations,has_nan,diverged\n");

    const int N = 100;
    const double dt = 0.005;

    int s1_ok = 0, s2_wins = 0, s3_wins = 0, s4_safe = 0, s5_inv_ok = 0;
    double s1_max_os = 0.0, s1_max_settle = 0.0;
    double s2_mean_qp = 0.0, s2_mean_naive = 0.0;
    double s3_mean_att_qp = 0.0, s3_mean_att_naive = 0.0;
    double s4_mean_ratio = 0.0, s4_mean_att_qp = 0.0, s4_mean_att_nofault = 0.0;
    double s5_mean_e_qp = 0.0, s5_mean_e_base = 0.0;
    uint32_t total_violations = 0U, total_nans = 0U, total_div = 0U;

    for (int seed = 0; seed < N; ++seed) {
        mc_rng_t rng = {0x9E3779B97F4A7C15ULL ^ ((uint64_t)(seed + 1) * 0xBF58476D1CE4E5B9ULL)};

        /* S1: Step setpoint, no disturbance */
        {
            mc_case_t c = {0};
            c.use_qp = true;
            c.use_dob = true;
            c.allocator_aware_of_fault = true;
            c.init_pos = rov_vec3_zero();
            c.init_quat = rov_quat_identity();
            c.target_pos = rov_vec3_make(
                mc_uniform(&rng, 1.2, 2.8),
                mc_uniform(&rng, -1.2, 1.2),
                mc_uniform(&rng, -0.8, 0.8)
            );
            c.target_quat = rov_quat_identity();
            c.duration_s = 12.0;
            c.dt = dt;
            mc_metrics_t m = run_case(&c);
            write_row(fp, "S1", seed, "qp_dob", &m);
            if (!m.has_nan && !m.diverged && m.bound_violations == 0U && m.overshoot_pct < 5.0) {
                s1_ok++;
            }
            if (m.overshoot_pct > s1_max_os) s1_max_os = m.overshoot_pct;
            if (m.settling_time_s > s1_max_settle) s1_max_settle = m.settling_time_s;
            total_violations += m.bound_violations;
            total_nans += m.has_nan ? 1U : 0U;
            total_div += m.diverged ? 1U : 0U;
        }

        /* S2: Current pulses (paired A/B: QP+DOB vs Naive+NoDOB) */
        {
            mc_case_t c = {0};
            c.allocator_aware_of_fault = true;
            c.init_pos = rov_vec3_zero();
            c.init_quat = random_small_quat(&rng, 0.12);
            c.target_pos = rov_vec3_make(
                mc_uniform(&rng, 1.5, 3.0),
                mc_uniform(&rng, -1.5, 1.5),
                mc_uniform(&rng, -0.8, 0.8)
            );
            c.target_quat = rov_quat_identity();
            double speed = mc_uniform(&rng, 0.65, 1.15);
            double az = mc_uniform(&rng, -3.141592653589793, 3.141592653589793);
            c.current_vel = rov_vec3_make(speed * cos(az), speed * sin(az), mc_uniform(&rng, -0.3, 0.3));
            c.current_start_s = mc_uniform(&rng, 1.5, 3.0);
            c.current_end_s = c.current_start_s + mc_uniform(&rng, 4.0, 6.0);
            c.duration_s = 12.0;
            c.dt = dt;

            c.use_qp = true;
            c.use_dob = true;
            mc_metrics_t m_qp = run_case(&c);
            write_row(fp, "S2", seed, "qp_dob", &m_qp);

            c.use_qp = false;
            c.use_dob = false;
            mc_metrics_t m_naive = run_case(&c);
            write_row(fp, "S2", seed, "naive_nodob", &m_naive);

            if (m_qp.pos_rmse_m < m_naive.pos_rmse_m) s2_wins++;
            s2_mean_qp += m_qp.pos_rmse_m / N;
            s2_mean_naive += m_naive.pos_rmse_m / N;
            total_violations += m_qp.bound_violations + m_naive.bound_violations;
            total_nans += (m_qp.has_nan || m_naive.has_nan) ? 1U : 0U;
            total_div += (m_qp.diverged || m_naive.diverged) ? 1U : 0U;
        }

        /* S3: Heavy saturation (paired A/B: QP vs Naive clipping) */
        {
            mc_case_t c = {0};
            c.use_dob = true;
            c.allocator_aware_of_fault = true;
            c.init_pos = rov_vec3_zero();
            c.init_quat = random_small_quat(&rng, 0.95);
            c.target_pos = rov_vec3_make(
                mc_uniform(&rng, 3.0, 6.0),
                mc_uniform(&rng, -4.0, 4.0),
                mc_uniform(&rng, -2.5, 2.5)
            );
            c.target_quat = random_small_quat(&rng, 0.85);
            double s3_spd = mc_uniform(&rng, 2.0, 2.6);
            double s3_az = mc_uniform(&rng, -3.141592653589793, 3.141592653589793);
            double s3_vz_mag = mc_uniform(&rng, 1.5, 2.1);
            double s3_vz_sign = (seed % 2 == 0) ? 1.0 : -1.0;
            c.current_vel = rov_vec3_make(
                s3_spd * cos(s3_az),
                s3_spd * sin(s3_az),
                s3_vz_sign * s3_vz_mag
            );
            c.current_start_s = 0.0;
            c.current_end_s = 8.0;
            c.duration_s = 12.0;
            c.dt = dt;

            c.use_qp = true;
            mc_metrics_t m_qp = run_case(&c);
            write_row(fp, "S3", seed, "qp", &m_qp);

            c.use_qp = false;
            mc_metrics_t m_naive = run_case(&c);
            write_row(fp, "S3", seed, "naive", &m_naive);

            if (m_qp.att_rmse_rad <= m_naive.att_rmse_rad) s3_wins++;
            s3_mean_att_qp += m_qp.att_rmse_rad / N;
            s3_mean_att_naive += m_naive.att_rmse_rad / N;
            total_violations += m_qp.bound_violations + m_naive.bound_violations;
            total_nans += (m_qp.has_nan || m_naive.has_nan) ? 1U : 0U;
            total_div += (m_qp.diverged || m_naive.diverged) ? 1U : 0U;
        }

        /* S4: One thruster fails mid-run (paired: QP reallocation vs unaware) */
        {
            mc_case_t c = {0};
            c.use_dob = true;
            c.init_pos = rov_vec3_zero();
            c.init_quat = rov_quat_identity();
            c.target_pos = rov_vec3_make(
                mc_uniform(&rng, 1.8, 3.0),
                mc_uniform(&rng, -1.5, 1.5),
                mc_uniform(&rng, -0.8, 0.8)
            );
            c.target_quat = rov_quat_identity();
            c.current_vel = rov_vec3_make(
                mc_uniform(&rng, 0.3, 0.7),
                mc_uniform(&rng, -0.6, 0.6),
                mc_uniform(&rng, -0.2, 0.2)
            );
            c.current_start_s = 1.0;
            c.current_end_s = 12.0;
            c.fault_mask = (uint8_t)(1U << (seed % ROV_NUM_THRUSTERS));
            c.fault_time_s = mc_uniform(&rng, 3.0, 4.5);
            c.duration_s = 14.0;
            c.dt = dt;

            c.use_qp = true;
            c.allocator_aware_of_fault = true;
            mc_metrics_t m_re = run_case(&c);
            write_row(fp, "S4", seed, "qp_realloc", &m_re);

            c.use_qp = false;
            c.allocator_aware_of_fault = false;
            mc_metrics_t m_no = run_case(&c);
            write_row(fp, "S4", seed, "no_realloc", &m_no);

            if (!m_re.diverged && !m_re.has_nan) s4_safe++;
            double ratio = (m_re.pre_fault_pos_rmse_m > 1e-6)
                ? (m_re.post_fault_pos_rmse_m / m_re.pre_fault_pos_rmse_m)
                : 0.0;
            s4_mean_ratio += ratio / N;
            s4_mean_att_qp += m_re.post_fault_att_rmse_rad / N;
            s4_mean_att_nofault += m_no.post_fault_att_rmse_rad / N;
            total_violations += m_re.bound_violations + m_no.bound_violations;
            total_nans += (m_re.has_nan || m_no.has_nan) ? 1U : 0U;
            total_div += (m_re.diverged || m_no.diverged) ? 1U : 0U;
        }

        /* S5: Energy comparison (paired: QP vs Naive baseline, nominal mission) */
        {
            mc_case_t c = {0};
            c.use_dob = true;
            c.allocator_aware_of_fault = true;
            c.init_pos = rov_vec3_zero();
            c.init_quat = random_small_quat(&rng, 0.15);
            c.target_pos = rov_vec3_make(
                mc_uniform(&rng, 1.5, 3.0),
                mc_uniform(&rng, -1.2, 1.2),
                mc_uniform(&rng, -0.8, 0.8)
            );
            c.target_quat = rov_quat_identity();
            c.current_vel = rov_vec3_make(
                mc_uniform(&rng, -0.4, 0.4),
                mc_uniform(&rng, -0.4, 0.4),
                mc_uniform(&rng, -0.2, 0.2)
            );
            c.current_start_s = 1.0;
            c.current_end_s = 9.0;
            c.duration_s = 12.0;
            c.dt = dt;

            c.use_qp = true;
            mc_metrics_t m_qp = run_case(&c);
            write_row(fp, "S5", seed, "qp", &m_qp);

            c.use_qp = false;
            mc_metrics_t m_base = run_case(&c);
            write_row(fp, "S5", seed, "naive_baseline", &m_base);

            if (!m_qp.has_nan && !m_qp.diverged && m_qp.bound_violations == 0U) s5_inv_ok++;
            s5_mean_e_qp += m_qp.energy_u2 / N;
            s5_mean_e_base += m_base.energy_u2 / N;
            total_violations += m_qp.bound_violations + m_base.bound_violations;
            total_nans += (m_qp.has_nan || m_base.has_nan) ? 1U : 0U;
            total_div += (m_qp.diverged || m_base.diverged) ? 1U : 0U;
        }
    }

    fclose(fp);

    printf("=== Monte Carlo S1-S5 Summary (N=%d paired seeds per scenario) ===\n", N);
    printf("[S1] Step no-dist: pass_os<5%%=%d/%d, max_overshoot=%.3f%%, max_settle=%.2fs\n",
           s1_ok, N, s1_max_os, s1_max_settle);
    printf("[S2] Current pulses: QP+DOB wins=%d/%d (%.1f%%), mean_rmse QP+DOB=%.4fm vs Naive=%.4fm\n",
           s2_wins, N, 100.0 * s2_wins / N, s2_mean_qp, s2_mean_naive);
    printf("[S3] Heavy saturation: QP att_wins=%d/%d (%.1f%%), mean_att QP=%.4frad vs Naive=%.4frad\n",
           s3_wins, N, 100.0 * s3_wins / N, s3_mean_att_qp, s3_mean_att_naive);
    printf("[S4] Mid-run thruster fault: safe=%d/%d, mean_post/pre_ratio=%.3f, mean_post_att QP=%.4f vs Unaware=%.4f rad\n",
           s4_safe, N, s4_mean_ratio, s4_mean_att_qp, s4_mean_att_nofault);
    printf("[S5] Energy: valid=%d/%d, mean_E QP=%.2f vs Baseline=%.2f (ratio=%.4f)\n",
           s5_inv_ok, N, s5_mean_e_qp, s5_mean_e_base, s5_mean_e_qp / s5_mean_e_base);
    printf("[Invariants] bound_violations=%u, has_nan=%u, diverged=%u\n",
           total_violations, total_nans, total_div);

    return (total_violations == 0U && total_nans == 0U && total_div == 0U) ? 0 : 1;
}
