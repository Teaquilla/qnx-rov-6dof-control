#ifndef ROV_IPC_PROTOCOL_H
#define ROV_IPC_PROTOCOL_H

#include "controller_6dof.h"
#include "math_6dof.h"
#include "rov_model.h"

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Service names registered via QNX name_attach() */
#define ROV_SVC_DOB   "rov_dob"
#define ROV_SVC_CTRL  "rov_ctrl"
#define ROV_SVC_ALLOC "rov_alloc"

/* Custom message types strictly above QNX _IO_MAX (0x1FF) */
#define ROV_MSG_DOB_STEP    0x1001U
#define ROV_MSG_DOB_RESET   0x1002U
#define ROV_MSG_CTRL_STEP   0x1003U
#define ROV_MSG_ALLOC_STEP  0x1004U
#define ROV_MSG_PING        0x1005U

/* Pulse code for periodic real-time timer in plant_sim */
#define ROV_PULSE_TICK      1

typedef struct {
    uint16_t type;
    uint16_t reserved;
    uint32_t seq;
} rov_ipc_ping_req_t;

typedef struct {
    uint32_t seq;
    int32_t  pid;
} rov_ipc_ping_rep_t;

typedef struct {
    uint16_t   type;
    uint16_t   flags;
    uint32_t   seq;
    double     dt;
    rov_quat_t quat;
    rov_vec3_t vel_world;
    rov_vec3_t omega_body;
    double     u_applied[ROV_NUM_THRUSTERS];
} rov_ipc_dob_req_t;

typedef struct {
    uint32_t   seq;
    uint32_t   status;
    rov_vec3_t f_ext_hat;
    uint64_t   compute_cycles;
} rov_ipc_dob_rep_t;

typedef struct {
    uint16_t       type;
    uint16_t       compensate_dob;
    uint32_t       seq;
    rov_vec3_t     pos_world;
    rov_vec3_t     vel_world;
    rov_quat_t     quat;
    rov_vec3_t     omega_body;
    rov_setpoint_t sp;
    rov_vec3_t     f_ext_hat;
} rov_ipc_ctrl_req_t;

typedef struct {
    uint32_t seq;
    uint32_t status;
    double   w_des[ROV_NUM_AXES];
    uint64_t compute_cycles;
} rov_ipc_ctrl_rep_t;

typedef struct {
    uint16_t type;
    uint8_t  fault_mask;
    uint8_t  use_qp;
    uint32_t seq;
    double   w_des[ROV_NUM_AXES];
} rov_ipc_alloc_req_t;

typedef struct {
    uint32_t seq;
    uint32_t converged;
    uint32_t iterations;
    uint32_t reserved;
    double   u_cmd[ROV_NUM_THRUSTERS];
    uint64_t compute_cycles;
} rov_ipc_alloc_rep_t;

#ifdef __cplusplus
}
#endif

#endif /* ROV_IPC_PROTOCOL_H */
