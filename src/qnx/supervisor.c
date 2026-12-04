#include "ipc_protocol.h"
#include "qnx_common.h"

#include <errno.h>
#include <spawn.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

extern char **environ;

#define MAX_STRESS_PROCS 32
#define NUM_WORKERS      3

typedef struct {
    const char *name;
    const char *svc_name;
    char        bin_path[256];
    pid_t       pid;
    uint32_t    respawns;
} worker_slot_t;

static pid_t spawn_proc(char *const argv[]) {
    pid_t pid = -1;
    int rc = posix_spawn(&pid, argv[0], NULL, NULL, argv, environ);
    if (rc != 0) {
        fprintf(stderr, "[supervisor] posix_spawn(%s) failed: %s\n", argv[0], strerror(rc));
        return -1;
    }
    return pid;
}

static bool wait_service_ready(const char *svc, int timeout_ms, uint64_t *ready_cyc_out) {
    int elapsed = 0;
    while (elapsed <= timeout_ms) {
        int coid = name_open(svc, 0);
        if (coid != -1) {
            rov_ipc_ping_req_t req = {ROV_MSG_PING, 0U, 1U};
            rov_ipc_ping_rep_t rep = {0U, 0};
            if (MsgSend(coid, &req, sizeof(req), &rep, sizeof(rep)) == 0) {
                if (ready_cyc_out) {
                    *ready_cyc_out = ClockCycles();
                }
                name_close(coid);
                return true;
            }
            name_close(coid);
        }
        struct timespec ts = {0, 2000000L}; /* 2 ms poll */
        nanosleep(&ts, NULL);
        elapsed += 2;
    }
    return false;
}

static int run_cpu_burn_worker(void) {
    qnx_install_signal_handlers();
    volatile uint64_t acc = 1ULL;
    while (!g_qnx_stop) {
        acc = acc * 6364136223846793005ULL + 1442695040888963407ULL;
    }
    return (int)(acc & 1ULL);
}

static double elapsed_ms(const struct timespec *start, const struct timespec *now) {
    double sec = (double)(now->tv_sec - start->tv_sec);
    double nsec = (double)(now->tv_nsec - start->tv_nsec);
    return sec * 1000.0 + nsec / 1e6;
}

int main(int argc, char **argv) {
    const char *bin_dir = ".";
    const char *scenario = "demo_a";
    const char *csv_path = NULL;
    const char *kill_target = "dob";
    int rate_hz = 200;
    int steps = 2400;
    int prio = 0;
    int stress_procs = 0;
    bool fault_test = false;
    int kill_delay_ms = 3000;

    for (int i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--cpu-burn") == 0) {
            return run_cpu_burn_worker();
        } else if (strcmp(argv[i], "--bin-dir") == 0 && i + 1 < argc) {
            bin_dir = argv[++i];
        } else if (strcmp(argv[i], "--scenario") == 0 && i + 1 < argc) {
            scenario = argv[++i];
        } else if (strcmp(argv[i], "--csv") == 0 && i + 1 < argc) {
            csv_path = argv[++i];
        } else if (strcmp(argv[i], "--rate-hz") == 0 && i + 1 < argc) {
            rate_hz = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--steps") == 0 && i + 1 < argc) {
            steps = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--prio") == 0 && i + 1 < argc) {
            prio = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--stress") == 0 && i + 1 < argc) {
            stress_procs = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--fault-test") == 0) {
            fault_test = true;
        } else if (strcmp(argv[i], "--kill-delay-ms") == 0 && i + 1 < argc) {
            kill_delay_ms = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--kill-target") == 0 && i + 1 < argc) {
            kill_target = argv[++i];
        }
    }

    if (stress_procs < 0) stress_procs = 0;
    if (stress_procs > MAX_STRESS_PROCS) stress_procs = MAX_STRESS_PROCS;

    int target_idx = 0;
    if (strcmp(kill_target, "ctrl") == 0) {
        target_idx = 1;
    } else if (strcmp(kill_target, "alloc") == 0) {
        target_idx = 2;
    }

    char path_plant[256];
    snprintf(path_plant, sizeof(path_plant), "%s/plant_sim", bin_dir);

    worker_slot_t workers[NUM_WORKERS];
    memset(workers, 0, sizeof(workers));
    workers[0].name = "dob";
    workers[0].svc_name = ROV_SVC_DOB;
    snprintf(workers[0].bin_path, sizeof(workers[0].bin_path), "%s/dob_node", bin_dir);

    workers[1].name = "ctrl";
    workers[1].svc_name = ROV_SVC_CTRL;
    snprintf(workers[1].bin_path, sizeof(workers[1].bin_path), "%s/ctrl_node", bin_dir);

    workers[2].name = "alloc";
    workers[2].svc_name = ROV_SVC_ALLOC;
    snprintf(workers[2].bin_path, sizeof(workers[2].bin_path), "%s/alloc_node", bin_dir);

    char prio_str[16], rate_str[16], steps_str[16];
    snprintf(prio_str, sizeof(prio_str), "%d", prio);
    snprintf(rate_str, sizeof(rate_str), "%d", rate_hz);
    snprintf(steps_str, sizeof(steps_str), "%d", steps);

    for (int w = 0; w < NUM_WORKERS; ++w) {
        char *w_argv[] = {workers[w].bin_path, "--prio", prio_str, NULL};
        workers[w].pid = spawn_proc(w_argv);
        if (workers[w].pid <= 0) {
            for (int j = 0; j < w; ++j) {
                kill(workers[j].pid, SIGTERM);
                waitpid(workers[j].pid, NULL, 0);
            }
            return 1;
        }
    }

    for (int w = 0; w < NUM_WORKERS; ++w) {
        if (!wait_service_ready(workers[w].svc_name, 3000, NULL)) {
            fprintf(stderr, "[supervisor] worker %s IPC service failed to start\n", workers[w].name);
            for (int j = 0; j < NUM_WORKERS; ++j) {
                kill(workers[j].pid, SIGTERM);
                waitpid(workers[j].pid, NULL, 0);
            }
            return 1;
        }
    }

    pid_t stress_pids[MAX_STRESS_PROCS];
    for (int s = 0; s < stress_procs; ++s) {
        char *burn_argv[] = {argv[0], "--cpu-burn", NULL};
        stress_pids[s] = spawn_proc(burn_argv);
    }

    char *plant_argv[16];
    int p_idx = 0;
    plant_argv[p_idx++] = path_plant;
    plant_argv[p_idx++] = "--scenario";
    plant_argv[p_idx++] = (char *)scenario;
    plant_argv[p_idx++] = "--rate-hz";
    plant_argv[p_idx++] = rate_str;
    plant_argv[p_idx++] = "--steps";
    plant_argv[p_idx++] = steps_str;
    plant_argv[p_idx++] = "--prio";
    plant_argv[p_idx++] = prio_str;
    if (csv_path) {
        plant_argv[p_idx++] = "--csv";
        plant_argv[p_idx++] = (char *)csv_path;
    }
    plant_argv[p_idx] = NULL;

    pid_t pid_plant = spawn_proc(plant_argv);
    if (pid_plant <= 0) {
        for (int s = 0; s < stress_procs; ++s) {
            if (stress_pids[s] > 0) {
                kill(stress_pids[s], SIGTERM);
                waitpid(stress_pids[s], NULL, 0);
            }
        }
        for (int w = 0; w < NUM_WORKERS; ++w) {
            kill(workers[w].pid, SIGTERM);
            waitpid(workers[w].pid, NULL, 0);
        }
        return 1;
    }

    const uint64_t cps = qnx_cycles_per_sec();
    struct timespec t_start, t_now;
    clock_gettime(CLOCK_MONOTONIC, &t_start);

    bool fault_injected = false;
    uint64_t t_kill_cyc = 0ULL;
    pid_t killed_pid = -1;
    bool plant_done = false;
    int plant_status = 0;

    while (!plant_done) {
        if (fault_test && !fault_injected) {
            clock_gettime(CLOCK_MONOTONIC, &t_now);
            if (elapsed_ms(&t_start, &t_now) >= (double)kill_delay_ms) {
                killed_pid = workers[target_idx].pid;
                t_kill_cyc = ClockCycles();
                kill(killed_pid, SIGKILL);
                fault_injected = true;
            }
        }

        int st = 0;
        pid_t dead_pid;
        while ((dead_pid = waitpid(-1, &st, WNOHANG)) > 0) {
            if (dead_pid == pid_plant) {
                plant_done = true;
                plant_status = st;
                break;
            }

            for (int w = 0; w < NUM_WORKERS; ++w) {
                if (workers[w].pid == dead_pid) {
                    uint64_t t_reaped = ClockCycles();
                    char *w_argv[] = {workers[w].bin_path, "--prio", prio_str, NULL};
                    pid_t new_pid = spawn_proc(w_argv);
                    uint64_t t_ready = 0ULL;
                    bool back = (new_pid > 0) && wait_service_ready(workers[w].svc_name, 3000, &t_ready);
                    workers[w].pid = new_pid;
                    workers[w].respawns++;

                    double respawn_ms = back ? (qnx_cycles_to_us(t_ready - t_reaped, cps) / 1000.0) : -1.0;
                    double kill_ms = (back && fault_injected && dead_pid == killed_pid)
                        ? (qnx_cycles_to_us(t_ready - t_kill_cyc, cps) / 1000.0)
                        : respawn_ms;
                    printf("[supervisor R5/watchdog] target=%s_node old_pid=%d -> respawn_pid=%d "
                           "ready=%d kill_to_ready_ms=%.3f respawn_to_ready_ms=%.3f (emulated)\n",
                           workers[w].name, (int)dead_pid, (int)new_pid,
                           back ? 1 : 0, kill_ms, respawn_ms);
                    break;
                }
            }
        }

        if (!plant_done) {
            struct timespec poll_ts = {0, 2000000L}; /* 2 ms watchdog tick */
            nanosleep(&poll_ts, NULL);
        }
    }

    for (int s = 0; s < stress_procs; ++s) {
        if (stress_pids[s] > 0) {
            kill(stress_pids[s], SIGTERM);
            waitpid(stress_pids[s], NULL, 0);
        }
    }

    for (int w = 0; w < NUM_WORKERS; ++w) {
        if (workers[w].pid > 0) {
            kill(workers[w].pid, SIGTERM);
            waitpid(workers[w].pid, NULL, 0);
        }
    }

    while (waitpid(-1, NULL, WNOHANG) > 0) {
        /* Drain any remaining child status */
    }

    return WIFEXITED(plant_status) ? WEXITSTATUS(plant_status) : 1;
}
