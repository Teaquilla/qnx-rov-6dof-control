#include "dob.h"
#include "qnx_common.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef union {
    struct _pulse    pulse;
    uint16_t         type;
    rov_ipc_ping_req_t ping;
    rov_ipc_dob_req_t  dob;
    uint8_t          raw[256];
} dob_rx_msg_t;

int main(int argc, char **argv) {
    int prio = 0;
    const char *svc_name = ROV_SVC_DOB;

    for (int i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--prio") == 0 && i + 1 < argc) {
            prio = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--service") == 0 && i + 1 < argc) {
            svc_name = argv[++i];
        }
    }

    qnx_install_signal_handlers();
    qnx_set_realtime_prio("dob_node", prio);

    name_attach_t *attach = name_attach(NULL, svc_name, 0U);
    if (!attach) {
        fprintf(stderr, "[dob_node] name_attach(%s) failed: %s\n", svc_name, strerror(errno));
        return 1;
    }

    rov_model_params_t model;
    rov_dob_config_t cfg;
    rov_dob_state_t state;
    rov_model_init_default(&model);
    rov_dob_config_default(&cfg);
    rov_dob_reset(&state);

    while (!g_qnx_stop) {
        dob_rx_msg_t rx;
        rcvid_t rcvid = MsgReceive(attach->chid, &rx, sizeof(rx), NULL);
        if (rcvid == -1) {
            if (errno == EINTR) {
                continue;
            }
            break;
        }
        if (qnx_handle_sys_msg(rcvid, &rx)) {
            continue;
        }

        if (rx.type == ROV_MSG_PING) {
            rov_ipc_ping_rep_t rep;
            rep.seq = rx.ping.seq;
            rep.pid = (int32_t)getpid();
            MsgReply(rcvid, EOK, &rep, sizeof(rep));
        } else if (rx.type == ROV_MSG_DOB_RESET) {
            rov_dob_reset(&state);
            rov_ipc_dob_rep_t rep;
            memset(&rep, 0, sizeof(rep));
            rep.seq = rx.dob.seq;
            rep.status = 0U;
            MsgReply(rcvid, EOK, &rep, sizeof(rep));
        } else if (rx.type == ROV_MSG_DOB_STEP) {
            uint64_t t0 = ClockCycles();
            rov_vec3_t f_hat = rov_dob_update(&state, &cfg, &model,
                                              rx.dob.quat,
                                              rx.dob.vel_world,
                                              rx.dob.omega_body,
                                              rx.dob.u_applied,
                                              rx.dob.dt);
            uint64_t t1 = ClockCycles();

            rov_ipc_dob_rep_t rep;
            rep.seq = rx.dob.seq;
            rep.status = 0U;
            rep.f_ext_hat = f_hat;
            rep.compute_cycles = t1 - t0;
            MsgReply(rcvid, EOK, &rep, sizeof(rep));
        } else {
            MsgError(rcvid, ENOSYS);
        }
    }

    name_detach(attach, 0U);
    return 0;
}
