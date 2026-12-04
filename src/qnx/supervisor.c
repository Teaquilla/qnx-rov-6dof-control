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

int main(int argc, char **argv) {
    const char *bin_dir = ".";
    const char *scenario = "demo_a";
    const char *csv_path = NULL;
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
        }
    }

    if (stress_procs < 0) stress_procs = 0;
    if (stress_procs > MAX_STRESS_PROCS) stress_procs = MAX_STRESS_PROCS;

    char path_dob[256], path_ctrl[256], path_alloc[256], path_plant[256];
    snprintf(path_dob, sizeof(path_dob), "%s/dob_node", bin_dir);
    snprintf(path_ctrl, sizeof(path_ctrl), "%s/ctrl_node", bin_dir);
    snprintf(path_alloc, sizeof(path_alloc), "%s/alloc_node", bin_dir);
    snprintf(path_plant, sizeof(path_plant), "%s/plant_sim", bin_dir);

    char prio_str[16], rate_str[16], steps_str[16];
    snprintf(prio_str, sizeof(prio_str), "%d", prio);
    snprintf(rate_str, sizeof(rate_str), "%d", rate_hz);
    snprintf(steps_str, sizeof(steps_str), "%d", steps);

    char *dob_argv[] = {path_dob, "--prio", prio_str, NULL};
    char *ctrl_argv[] = {path_ctrl, "--prio", prio_str, NULL};
    char *alloc_argv[] = {path_alloc, "--prio", prio_str, NULL};

    pid_t pid_dob = spawn_proc(dob_argv);
    pid_t pid_ctrl = spawn_proc(ctrl_argv);
    pid_t pid_alloc = spawn_proc(alloc_argv);
    if (pid_dob <= 0 || pid_ctrl <= 0 || pid_alloc <= 0) {
        return 1;
    }

    if (!wait_service_ready(ROV_SVC_DOB, 3000, NULL) ||
        !wait_service_ready(ROV_SVC_CTRL, 3000, NULL) ||
        !wait_service_ready(ROV_SVC_ALLOC, 3000, NULL)) {
        fprintf(stderr, "[supervisor] one or more worker IPC services failed to start\n");
        kill(pid_dob, SIGTERM);
        kill(pid_ctrl, SIGTERM);
        kill(pid_alloc, SIGTERM);
        return 1;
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
        kill(pid_dob, SIGTERM);
        kill(pid_ctrl, SIGTERM);
        kill(pid_alloc, SIGTERM);
        return 1;
    }

    if (fault_test) {
        struct timespec delay = {kill_delay_ms / 1000, (kill_delay_ms % 1000) * 1000000L};
        nanosleep(&delay, NULL);

        const uint64_t cps = qnx_cycles_per_sec();
        uint64_t t_kill = ClockCycles();
        kill(pid_dob, SIGKILL);
        int st_dob = 0;
        waitpid(pid_dob, &st_dob, 0);
        uint64_t t_reaped = ClockCycles();

        pid_dob = spawn_proc(dob_argv);
        uint64_t t_ready = 0ULL;
        bool back = (pid_dob > 0) && wait_service_ready(ROV_SVC_DOB, 3000, &t_ready);
        double kill_to_ready_ms = back ? (qnx_cycles_to_us(t_ready - t_kill, cps) / 1000.0) : -1.0;
        double respawn_to_ready_ms = back ? (qnx_cycles_to_us(t_ready - t_reaped, cps) / 1000.0) : -1.0;
        printf("[supervisor R5/DemoC] killed dob_node (SIGKILL), respawned pid=%d ready=%d, "
               "kill_to_ready_ms=%.3f, respawn_to_ready_ms=%.3f (emulated)\n",
               (int)pid_dob, back ? 1 : 0, kill_to_ready_ms, respawn_to_ready_ms);
    }

    int plant_status = 0;
    waitpid(pid_plant, &plant_status, 0);

    for (int s = 0; s < stress_procs; ++s) {
        if (stress_pids[s] > 0) {
            kill(stress_pids[s], SIGTERM);
            waitpid(stress_pids[s], NULL, 0);
        }
    }

    kill(pid_dob, SIGTERM);
    kill(pid_ctrl, SIGTERM);
    kill(pid_alloc, SIGTERM);
    waitpid(pid_dob, NULL, 0);
    waitpid(pid_ctrl, NULL, 0);
    waitpid(pid_alloc, NULL, 0);

    return WIFEXITED(plant_status) ? WEXITSTATUS(plant_status) : 1;
}
