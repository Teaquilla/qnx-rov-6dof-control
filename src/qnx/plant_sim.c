#include "ipc_protocol.h"
#include "plant_rov.h"
#include "qnx_common.h"

#include <errno.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define ROV_MAX_LOG_STEPS 20000

/* Fixed-size static telemetry arrays (zero dynamic allocation) */
static double g_wake_jitter_us[ROV_MAX_LOG_STEPS];
static double g_ipc_rtt_us[ROV_MAX_LOG_STEPS];
static double g_step_total_us[ROV_MAX_LOG_STEPS];
static double g_dob_comp_us[ROV_MAX_LOG_STEPS];
static double g_ctrl_comp_us[ROV_MAX_LOG_STEPS];
static double g_alloc_comp_us[ROV_MAX_LOG_STEPS];
static double g_sort_buf[ROV_MAX_LOG_STEPS];

static int cmp_double(const void *a, const void *b) {
    double da = *(const double *)a;
    double db = *(const double *)b;
    if (da < db) return -1;
    if (da > db) return 1;
    return 0;
}

typedef struct {
    double min_v;
    double p50_v;
    double p99_v;
    double p999_v;
    double max_v;
} pct_stats_t;

static pct_stats_t compute_stats(const double *arr, size_t n) {
    pct_stats_t s = {0.0, 0.0, 0.0, 0.0, 0.0};
    if (n == 0U) {
        return s;
    }
    if (n > ROV_MAX_LOG_STEPS) {
        n = ROV_MAX_LOG_STEPS;
    }
    memcpy(g_sort_buf, arr, n * sizeof(double));
    qsort(g_sort_buf, n, sizeof(double), cmp_double);

    s.min_v = g_sort_buf[0];
    s.max_v = g_sort_buf[n - 1U];
    s.p50_v = g_sort_buf[(size_t)(0.50 * (double)(n - 1U))];
    s.p99_v = g_sort_buf[(size_t)(0.99 * (double)(n - 1U))];
    s.p999_v = g_sort_buf[(size_t)(0.999 * (double)(n - 1U))];
    return s;
}

static int connect_with_retry(const char *svc, int timeout_ms) {
    int waited = 0;
    while (!g_qnx_stop && waited <= timeout_ms) {
        int coid = name_open(svc, 0);
        if (coid != -1) {
            return coid;
        }
        struct timespec ts = {0, 10000000L}; /* 10 ms */
        nanosleep(&ts, NULL);
        waited += 10;
    }
    return -1;
}

typedef enum {
    SCEN_S1 = 0,
    SCEN_DEMO_A = 1,
    SCEN_DEMO_B = 2,
    SCEN_DEMO_C = 3
} sim_scenario_t;

int main(int argc, char **argv) {
    int rate_hz = 200;
    int steps = 2400;
    int prio = 0;
    bool use_qp = true;
    bool use_dob = true;
    sim_scenario_t scen = SCEN_DEMO_A;
    const char *scen_name = "demo_a";
    const char *csv_path = NULL;

    for (int i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--rate-hz") == 0 && i + 1 < argc) {
            rate_hz = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--steps") == 0 && i + 1 < argc) {
            steps = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--prio") == 0 && i + 1 < argc) {
            prio = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--naive") == 0) {
            use_qp = false;
        } else if (strcmp(argv[i], "--no-dob") == 0) {
            use_dob = false;
        } else if (strcmp(argv[i], "--csv") == 0 && i + 1 < argc) {
            csv_path = argv[++i];
        } else if (strcmp(argv[i], "--scenario") == 0 && i + 1 < argc) {
            scen_name = argv[++i];
            if (strcmp(scen_name, "s1") == 0) {
                scen = SCEN_S1;
            } else if (strcmp(scen_name, "demo_a") == 0 || strcmp(scen_name, "parity") == 0) {
                scen = SCEN_DEMO_A;
            } else if (strcmp(scen_name, "demo_b") == 0) {
                scen = SCEN_DEMO_B;
            } else if (strcmp(scen_name, "demo_c") == 0) {
                scen = SCEN_DEMO_C;
            }
        }
    }

    if (rate_hz < 10) rate_hz = 10;
    if (rate_hz > 2000) rate_hz = 2000;
    if (steps < 1) steps = 1;
    if (steps > ROV_MAX_LOG_STEPS) steps = ROV_MAX_LOG_STEPS;

    qnx_install_signal_handlers();
    qnx_set_realtime_prio("plant_sim", prio);

    int coid_ctrl = connect_with_retry(ROV_SVC_CTRL, 5000);
    int coid_alloc = connect_with_retry(ROV_SVC_ALLOC, 5000);
    int coid_dob = use_dob ? connect_with_retry(ROV_SVC_DOB, 5000) : -1;

    if (coid_ctrl == -1 || coid_alloc == -1 || (use_dob && coid_dob == -1)) {
        fprintf(stderr, "[plant_sim] failed to connect IPC services (ctrl=%d alloc=%d dob=%d)\n",
                coid_ctrl, coid_alloc, coid_dob);
        return 1;
    }

    if (use_dob) {
        rov_ipc_dob_req_t reset_req;
        rov_ipc_dob_rep_t reset_rep;
        memset(&reset_req, 0, sizeof(reset_req));
        reset_req.type = ROV_MSG_DOB_RESET;
        MsgSend(coid_dob, &reset_req, sizeof(reset_req), &reset_rep, sizeof(reset_rep));
    }

    int chid = ChannelCreate(0U);
    if (chid == -1) {
        fprintf(stderr, "[plant_sim] ChannelCreate failed: %s\n", strerror(errno));
        return 1;
    }
    int self_coid = ConnectAttach(ND_LOCAL_NODE, 0, chid, _NTO_SIDE_CHANNEL, 0U);
    if (self_coid == -1) {
        fprintf(stderr, "[plant_sim] ConnectAttach failed: %s\n", strerror(errno));
        return 1;
    }

    struct sigevent ev;
    int pulse_prio = (prio > 0) ? prio : -1;
    SIGEV_PULSE_INIT(&ev, self_coid, pulse_prio, ROV_PULSE_TICK, 0);

    timer_t timer_id;
    if (timer_create(CLOCK_MONOTONIC, &ev, &timer_id) == -1) {
        fprintf(stderr, "[plant_sim] timer_create failed: %s\n", strerror(errno));
        return 1;
    }

    const long period_ns = 1000000000L / (long)rate_hz;
    const double dt = 1.0 / (double)rate_hz;

    struct itimerspec its;
    its.it_value.tv_sec = period_ns / 1000000000L;
    its.it_value.tv_nsec = period_ns % 1000000000L;
    its.it_interval.tv_sec = its.it_value.tv_sec;
    its.it_interval.tv_nsec = its.it_value.tv_nsec;

    rov_model_params_t model;
    rov_plant_state_t plant;
    rov_plant_env_t env;
    rov_model_init_default(&model);
    rov_plant_state_init(&plant);
    rov_plant_env_init(&env);

    const double deg2rad = 3.14159265358979323846 / 180.0;
    rov_setpoint_t sp;
    sp.pos_world = (scen == SCEN_S1) ? rov_vec3_make(2.0, 0.0, 0.0) : rov_vec3_make(2.0, 1.0, 0.5);
    sp.vel_world = rov_vec3_zero();
    sp.quat_des = (scen == SCEN_S1)
        ? rov_quat_identity()
        : rov_quat_from_euler_zyx(10.0 * deg2rad, -8.0 * deg2rad, 35.0 * deg2rad);
    sp.omega_body = rov_vec3_zero();

    const uint64_t cps = qnx_cycles_per_sec();
    const uint64_t period_cycles = (uint64_t)(((double)cps * (double)period_ns) / 1e9);

    rov_vec3_t f_hat = rov_vec3_zero();
    double u_cmd[ROV_NUM_THRUSTERS] = {0.0};

    double pos_err_sq_sum = 0.0;
    double att_err_sq_sum = 0.0;
    double energy_sum = 0.0;
    uint32_t max_qp_iter = 0U;
    uint32_t deadline_misses = 0U;
    uint32_t dob_fallback_ticks = 0U;
    uint32_t dob_reconnects = 0U;
    uint32_t ctrl_fallback_ticks = 0U;
    uint32_t ctrl_reconnects = 0U;
    uint32_t alloc_fallback_ticks = 0U;
    uint32_t alloc_reconnects = 0U;
    const int reconnect_div = (rate_hz / 50 > 1) ? (rate_hz / 50) : 1;

    if (timer_settime(timer_id, 0, &its, NULL) == -1) {
        fprintf(stderr, "[plant_sim] timer_settime failed: %s\n", strerror(errno));
        return 1;
    }

    uint64_t t_expected = 0ULL;
    int completed_steps = 0;

    for (int k = 0; k < steps && !g_qnx_stop; ++k) {
        struct _pulse pulse;
        int rc = MsgReceivePulse(chid, &pulse, sizeof(pulse), NULL);
        if (rc == -1) {
            if (errno == EINTR) {
                --k;
                continue;
            }
            break;
        }
        if (pulse.code != ROV_PULSE_TICK) {
            --k;
            continue;
        }

        uint64_t t_wake = ClockCycles();
        if (k == 0) {
            t_expected = t_wake;
        } else {
            t_expected += period_cycles;
        }
        int64_t jitter_cyc = (int64_t)t_wake - (int64_t)t_expected;
        if (jitter_cyc < 0) jitter_cyc = -jitter_cyc;
        g_wake_jitter_us[k] = qnx_cycles_to_us((uint64_t)jitter_cyc, cps);

        double t_sim = (double)k * dt;
        if ((scen == SCEN_DEMO_A && t_sim >= 2.0 && t_sim <= 7.0) ||
            (scen == SCEN_DEMO_C && t_sim >= 1.5 && t_sim <= 9.0)) {
            env.current_vel_world = rov_vec3_make(0.35, 0.85, -0.20);
            env.ext_torque_body = rov_vec3_make(0.25, -0.20, 0.30);
        } else if (scen == SCEN_DEMO_B) {
            env.current_vel_world = rov_vec3_make(0.25, 0.30, -0.05);
            env.ext_torque_body = rov_vec3_zero();
        } else {
            env.current_vel_world = rov_vec3_zero();
            env.ext_torque_body = rov_vec3_zero();
        }

        uint8_t fault_mask = (scen == SCEN_DEMO_B && t_sim >= 4.0) ? (uint8_t)(1U << 0) : 0U;
        env.fault_mask = fault_mask;

        uint64_t ipc_cycles = 0ULL;

        /* 1. ctrl_node IPC with safe fallback & live reconnect */
        double w_des[ROV_NUM_AXES] = {0.0};
        g_ctrl_comp_us[k] = 0.0;
        if (coid_ctrl == -1 && (k % reconnect_div == 0)) {
            int new_coid = name_open(ROV_SVC_CTRL, 0);
            if (new_coid != -1) {
                coid_ctrl = new_coid;
                ctrl_reconnects++;
            }
        }
        if (coid_ctrl != -1) {
            rov_ipc_ctrl_req_t ctrl_req;
            rov_ipc_ctrl_rep_t ctrl_rep;
            memset(&ctrl_req, 0, sizeof(ctrl_req));
            ctrl_req.type = ROV_MSG_CTRL_STEP;
            ctrl_req.compensate_dob = use_dob ? 1U : 0U;
            ctrl_req.seq = (uint32_t)k;
            ctrl_req.pos_world = plant.pos_world;
            ctrl_req.vel_world = plant.vel_world;
            ctrl_req.quat = plant.quat;
            ctrl_req.omega_body = plant.omega_body;
            ctrl_req.sp = sp;
            ctrl_req.f_ext_hat = f_hat;

            uint64_t t0 = ClockCycles();
            int rc_ctrl = MsgSend(coid_ctrl, &ctrl_req, sizeof(ctrl_req), &ctrl_rep, sizeof(ctrl_rep));
            uint64_t t1 = ClockCycles();
            if (rc_ctrl == -1) {
                name_close(coid_ctrl);
                coid_ctrl = -1;
                ctrl_fallback_ticks++;
            } else {
                ipc_cycles += (t1 - t0);
                g_ctrl_comp_us[k] = qnx_cycles_to_us(ctrl_rep.compute_cycles, cps);
                for (size_t a = 0; a < ROV_NUM_AXES; ++a) {
                    w_des[a] = ctrl_rep.w_des[a];
                }
            }
        } else {
            ctrl_fallback_ticks++;
        }

        /* 2. alloc_node IPC with safe zero-thrust fallback & live reconnect */
        g_alloc_comp_us[k] = 0.0;
        if (coid_alloc == -1 && (k % reconnect_div == 0)) {
            int new_coid = name_open(ROV_SVC_ALLOC, 0);
            if (new_coid != -1) {
                coid_alloc = new_coid;
                alloc_reconnects++;
            }
        }
        if (coid_alloc != -1) {
            rov_ipc_alloc_req_t alloc_req;
            rov_ipc_alloc_rep_t alloc_rep;
            memset(&alloc_req, 0, sizeof(alloc_req));
            alloc_req.type = ROV_MSG_ALLOC_STEP;
            alloc_req.fault_mask = fault_mask;
            alloc_req.use_qp = use_qp ? 1U : 0U;
            alloc_req.seq = (uint32_t)k;
            for (size_t a = 0; a < ROV_NUM_AXES; ++a) {
                alloc_req.w_des[a] = w_des[a];
            }

            uint64_t t0 = ClockCycles();
            int rc_alloc = MsgSend(coid_alloc, &alloc_req, sizeof(alloc_req), &alloc_rep, sizeof(alloc_rep));
            uint64_t t1 = ClockCycles();
            if (rc_alloc == -1) {
                name_close(coid_alloc);
                coid_alloc = -1;
                memset(u_cmd, 0, sizeof(u_cmd));
                alloc_fallback_ticks++;
            } else {
                ipc_cycles += (t1 - t0);
                g_alloc_comp_us[k] = qnx_cycles_to_us(alloc_rep.compute_cycles, cps);
                if (alloc_rep.iterations > max_qp_iter) {
                    max_qp_iter = alloc_rep.iterations;
                }
                for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
                    u_cmd[i] = alloc_rep.u_cmd[i];
                }
            }
        } else {
            memset(u_cmd, 0, sizeof(u_cmd));
            alloc_fallback_ticks++;
        }

        /* 3. Plant dynamics step */
        double u_actual[ROV_NUM_THRUSTERS];
        for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
            u_actual[i] = ((fault_mask & (uint8_t)(1U << i)) != 0U) ? 0.0 : u_cmd[i];
            energy_sum += u_actual[i] * u_actual[i] * dt;
        }
        rov_plant_step_rk4(&plant, &model, &env, u_cmd, dt);

        /* 4. dob_node IPC with fault-isolation fallback & live reconnect */
        g_dob_comp_us[k] = 0.0;
        if (use_dob) {
            if (coid_dob == -1 && (k % reconnect_div == 0)) {
                int new_coid = name_open(ROV_SVC_DOB, 0);
                if (new_coid != -1) {
                    coid_dob = new_coid;
                    dob_reconnects++;
                    rov_ipc_dob_req_t reset_req;
                    rov_ipc_dob_rep_t reset_rep;
                    memset(&reset_req, 0, sizeof(reset_req));
                    reset_req.type = ROV_MSG_DOB_RESET;
                    MsgSend(coid_dob, &reset_req, sizeof(reset_req), &reset_rep, sizeof(reset_rep));
                }
            }

            if (coid_dob != -1) {
                rov_ipc_dob_req_t dob_req;
                rov_ipc_dob_rep_t dob_rep;
                memset(&dob_req, 0, sizeof(dob_req));
                dob_req.type = ROV_MSG_DOB_STEP;
                dob_req.seq = (uint32_t)k;
                dob_req.dt = dt;
                dob_req.quat = plant.quat;
                dob_req.vel_world = plant.vel_world;
                dob_req.omega_body = plant.omega_body;
                for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
                    dob_req.u_applied[i] = u_actual[i];
                }

                uint64_t t0 = ClockCycles();
                int rc_dob = MsgSend(coid_dob, &dob_req, sizeof(dob_req), &dob_rep, sizeof(dob_rep));
                uint64_t t1 = ClockCycles();
                if (rc_dob == -1) {
                    name_close(coid_dob);
                    coid_dob = -1;
                    f_hat = rov_vec3_zero();
                    dob_fallback_ticks++;
                } else {
                    ipc_cycles += (t1 - t0);
                    f_hat = dob_rep.f_ext_hat;
                    g_dob_comp_us[k] = qnx_cycles_to_us(dob_rep.compute_cycles, cps);
                }
            } else {
                f_hat = rov_vec3_zero();
                dob_fallback_ticks++;
            }
        }

        uint64_t t_end = ClockCycles();
        uint64_t step_cycles = t_end - t_wake;
        g_ipc_rtt_us[k] = qnx_cycles_to_us(ipc_cycles, cps);
        g_step_total_us[k] = qnx_cycles_to_us(step_cycles, cps);
        if (step_cycles > period_cycles) {
            deadline_misses++;
        }

        double pe = rov_vec3_norm(rov_vec3_sub(sp.pos_world, plant.pos_world));
        double ae = rov_vec3_norm(rov_quat_error_body(sp.quat_des, plant.quat));
        pos_err_sq_sum += pe * pe;
        att_err_sq_sum += ae * ae;
        completed_steps = k + 1;
    }

    timer_delete(timer_id);
    ConnectDetach(self_coid);
    ChannelDestroy(chid);
    if (coid_ctrl != -1) name_close(coid_ctrl);
    if (coid_alloc != -1) name_close(coid_alloc);
    if (coid_dob != -1) name_close(coid_dob);

    double pos_rmse = (completed_steps > 0) ? sqrt(pos_err_sq_sum / (double)completed_steps) : 0.0;
    double att_rmse = (completed_steps > 0) ? sqrt(att_err_sq_sum / (double)completed_steps) : 0.0;

    pct_stats_t jit = compute_stats(g_wake_jitter_us, (size_t)completed_steps);
    pct_stats_t rtt = compute_stats(g_ipc_rtt_us, (size_t)completed_steps);
    pct_stats_t tot = compute_stats(g_step_total_us, (size_t)completed_steps);
    pct_stats_t qp_us = compute_stats(g_alloc_comp_us, (size_t)completed_steps);

    printf("=== QNX 8.0 plant_sim Report (emulated, not representative) ===\n");
    printf("scenario=%s rate_hz=%d steps=%d prio=%d qp=%d dob=%d cps=%llu\n",
           scen_name, rate_hz, completed_steps, prio, use_qp ? 1 : 0, use_dob ? 1 : 0,
           (unsigned long long)cps);
    printf("parity: pos_rmse=%.8f m, att_rmse=%.8f rad, energy=%.4f, max_qp_iter=%u\n",
           pos_rmse, att_rmse, energy_sum, max_qp_iter);
    printf("final_pos=(%.8f, %.8f, %.8f) final_vel=(%.8f, %.8f, %.8f)\n",
           plant.pos_world.x, plant.pos_world.y, plant.pos_world.z,
           plant.vel_world.x, plant.vel_world.y, plant.vel_world.z);
    printf("fault_isolation: dob_fallback_ticks=%u dob_reconnects=%u "
           "ctrl_fallback_ticks=%u ctrl_reconnects=%u "
           "alloc_fallback_ticks=%u alloc_reconnects=%u deadline_misses=%u\n",
           dob_fallback_ticks, dob_reconnects,
           ctrl_fallback_ticks, ctrl_reconnects,
           alloc_fallback_ticks, alloc_reconnects,
           deadline_misses);
    printf("wake_jitter_us (emulated): min=%.2f p50=%.2f p99=%.2f p99.9=%.2f max=%.2f\n",
           jit.min_v, jit.p50_v, jit.p99_v, jit.p999_v, jit.max_v);
    printf("ipc_rtt_us     (emulated): min=%.2f p50=%.2f p99=%.2f p99.9=%.2f max=%.2f\n",
           rtt.min_v, rtt.p50_v, rtt.p99_v, rtt.p999_v, rtt.max_v);
    printf("step_total_us  (emulated): min=%.2f p50=%.2f p99=%.2f p99.9=%.2f max=%.2f\n",
           tot.min_v, tot.p50_v, tot.p99_v, tot.p999_v, tot.max_v);
    printf("alloc_qp_us    (emulated): min=%.2f p50=%.2f p99=%.2f p99.9=%.2f max=%.2f\n",
           qp_us.min_v, qp_us.p50_v, qp_us.p99_v, qp_us.p999_v, qp_us.max_v);

    if (csv_path) {
        FILE *fp = fopen(csv_path, "w");
        if (fp) {
            fprintf(fp, "step,wake_jitter_us,ipc_rtt_us,step_total_us,ctrl_us,alloc_us,dob_us\n");
            for (int k = 0; k < completed_steps; ++k) {
                fprintf(fp, "%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f\n",
                        k, g_wake_jitter_us[k], g_ipc_rtt_us[k], g_step_total_us[k],
                        g_ctrl_comp_us[k], g_alloc_comp_us[k], g_dob_comp_us[k]);
            }
            fclose(fp);
        }
    }

    return 0;
}
