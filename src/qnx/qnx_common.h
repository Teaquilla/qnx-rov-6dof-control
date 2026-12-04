#ifndef ROV_QNX_COMMON_H
#define ROV_QNX_COMMON_H

#include "ipc_protocol.h"

#include <errno.h>
#include <sched.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/iomsg.h>
#include <sys/neutrino.h>
#include <sys/syspage.h>
#include <unistd.h>

static volatile sig_atomic_t g_qnx_stop = 0;

static void qnx_sig_handler(int signo) {
    (void)signo;
    g_qnx_stop = 1;
}

static inline void qnx_install_signal_handlers(void) {
    struct sigaction sa;
    memset(&sa, 0, sizeof(sa));
    sa.sa_handler = qnx_sig_handler;
    sigemptyset(&sa.sa_mask);
    sigaction(SIGTERM, &sa, NULL);
    sigaction(SIGINT, &sa, NULL);
}

static inline void qnx_set_realtime_prio(const char *tag, int prio) {
    if (prio <= 0) {
        return;
    }
    struct sched_param sp;
    memset(&sp, 0, sizeof(sp));
    sp.sched_priority = prio;
    if (SchedSet(0, 0, SCHED_FIFO, &sp) == -1) {
        fprintf(stderr, "[%s] warning: SchedSet(SCHED_FIFO, %d) failed: %s\n",
                tag, prio, strerror(errno));
    }
}

static inline uint64_t qnx_cycles_per_sec(void) {
    uint64_t cps = SYSPAGE_ENTRY(qtime)->cycles_per_sec;
    return (cps > 0ULL) ? cps : 1000000000ULL;
}

static inline double qnx_cycles_to_us(uint64_t cycles, uint64_t cps) {
    return ((double)cycles * 1e6) / (double)cps;
}

static inline double qnx_cycles_to_ns(uint64_t cycles, uint64_t cps) {
    return ((double)cycles * 1e9) / (double)cps;
}

/*
 * Handle QNX system pulses and standard I/O connect messages on a name_attach channel.
 * Returns true if the received item was a system event (already handled), false if
 * it is an application message needing processing and MsgReply().
 */
static inline bool qnx_handle_sys_msg(rcvid_t rcvid, const void *buf) {
    if (rcvid == 0) {
        const struct _pulse *p = (const struct _pulse *)buf;
        if (p->code == _PULSE_CODE_DISCONNECT) {
            ConnectDetach(p->scoid);
        }
        return true;
    }
    const uint16_t *type_ptr = (const uint16_t *)buf;
    if (*type_ptr == _IO_CONNECT) {
        MsgReply(rcvid, EOK, NULL, 0);
        return true;
    }
    if (*type_ptr >= _IO_BASE && *type_ptr <= _IO_MAX) {
        MsgError(rcvid, ENOSYS);
        return true;
    }
    return false;
}

#endif /* ROV_QNX_COMMON_H */
