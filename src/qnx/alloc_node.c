#include "allocator_qp.h"
#include "qnx_common.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef union {
    struct _pulse      pulse;
    uint16_t           type;
    rov_ipc_ping_req_t  ping;
    rov_ipc_alloc_req_t alloc;
    uint8_t            raw[256];
} alloc_rx_msg_t;

int main(int argc, char **argv) {
    int prio = 0;
    const char *svc_name = ROV_SVC_ALLOC;

    for (int i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--prio") == 0 && i + 1 < argc) {
            prio = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--service") == 0 && i + 1 < argc) {
            svc_name = argv[++i];
        }
    }

    qnx_install_signal_handlers();
    qnx_set_realtime_prio("alloc_node", prio);

    name_attach_t *attach = name_attach(NULL, svc_name, 0U);
    if (!attach) {
        fprintf(stderr, "[alloc_node] name_attach(%s) failed: %s\n", svc_name, strerror(errno));
        return 1;
    }

    rov_model_params_t model;
    rov_allocator_qp_config_t cfg;
    rov_model_init_default(&model);
    rov_allocator_qp_config_default(&cfg);

    while (!g_qnx_stop) {
        alloc_rx_msg_t rx;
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
        } else if (rx.type == ROV_MSG_ALLOC_STEP) {
            rov_ipc_alloc_rep_t rep;
            memset(&rep, 0, sizeof(rep));
            rep.seq = rx.alloc.seq;

            uint64_t t0 = ClockCycles();
            if (rx.alloc.use_qp != 0U) {
                rov_allocator_qp_info_t info;
                bool ok = rov_allocator_qp_solve(&model, &cfg,
                                                 rx.alloc.w_des,
                                                 rx.alloc.fault_mask,
                                                 rep.u_cmd,
                                                 &info);
                rep.converged = (ok && info.converged) ? 1U : 0U;
                rep.iterations = info.iterations;
            } else {
                bool ok = rov_allocator_naive_clip(&model,
                                                   rx.alloc.w_des,
                                                   rx.alloc.fault_mask,
                                                   (rx.alloc.fault_mask != 0U),
                                                   rep.u_cmd);
                rep.converged = ok ? 1U : 0U;
                rep.iterations = 1U;
            }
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
