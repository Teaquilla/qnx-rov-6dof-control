#include "controller_6dof.h"
#include "qnx_common.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef union {
    struct _pulse     pulse;
    uint16_t          type;
    rov_ipc_ping_req_t ping;
    rov_ipc_ctrl_req_t ctrl;
    uint8_t           raw[256];
} ctrl_rx_msg_t;

int main(int argc, char **argv) {
    int prio = 0;
    const char *svc_name = ROV_SVC_CTRL;

    for (int i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--prio") == 0 && i + 1 < argc) {
            prio = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--service") == 0 && i + 1 < argc) {
            svc_name = argv[++i];
        }
    }

    qnx_install_signal_handlers();
    qnx_set_realtime_prio("ctrl_node", prio);

    name_attach_t *attach = name_attach(NULL, svc_name, 0U);
    if (!attach) {
        fprintf(stderr, "[ctrl_node] name_attach(%s) failed: %s\n", svc_name, strerror(errno));
        return 1;
    }

    rov_model_params_t model;
    rov_ctrl_config_t cfg;
    rov_model_init_default(&model);
    rov_ctrl_config_default(&cfg);

    while (!g_qnx_stop) {
        ctrl_rx_msg_t rx;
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
        } else if (rx.type == ROV_MSG_CTRL_STEP) {
            rov_ctrl_config_t local_cfg = cfg;
            local_cfg.compensate_dob = (rx.ctrl.compensate_dob != 0U);

            rov_ipc_ctrl_rep_t rep;
            memset(&rep, 0, sizeof(rep));
            rep.seq = rx.ctrl.seq;
            rep.status = 0U;

            uint64_t t0 = ClockCycles();
            rov_ctrl_compute_wrench(&local_cfg, &model,
                                    rx.ctrl.pos_world,
                                    rx.ctrl.vel_world,
                                    rx.ctrl.quat,
                                    rx.ctrl.omega_body,
                                    &rx.ctrl.sp,
                                    rx.ctrl.f_ext_hat,
                                    rep.w_des);
            uint64_t t1 = ClockCycles();
            rep.compute_cycles = t1 - t0;
            MsgReply(rcvid, EOK, &rep, sizeof(rep));
        } else {
            MsgError(rcvid, ENOSYS);
        }
    }

    name_detach(attach, 0U);
    return 0;
}
