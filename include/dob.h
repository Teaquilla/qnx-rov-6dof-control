#ifndef ROV_DOB_H
#define ROV_DOB_H

#include "rov_model.h"
#include <stdbool.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define ROV_DOB_RING_CAP 16U

/** Configuration for the 3D translational Disturbance Observer. */
typedef struct {
    double cutoff_rad_s;        /* First-order LPF bandwidth omega_c [rad/s] */
    double max_force_n;         /* Saturation bound on estimated disturbance [N] */
    size_t window_len;          /* Ring-buffer averaging length (1..ROV_DOB_RING_CAP) */
} rov_dob_config_t;

/** Fixed-capacity state for the 3D Disturbance Observer (zero heap allocation). */
typedef struct {
    bool initialized;
    rov_vec3_t z_state;                         /* Momentum observer internal state */
    rov_vec3_t f_ext_lpf;                       /* Instantaneous LPF estimate [N] */
    rov_vec3_t f_ext_hat;                       /* Ring-buffered / output estimate [N] */
    rov_vec3_t ring_buf[ROV_DOB_RING_CAP];      /* Fixed-capacity history ring buffer */
    size_t ring_head;
    size_t ring_count;
} rov_dob_state_t;

void rov_dob_config_default(rov_dob_config_t *cfg);
void rov_dob_reset(rov_dob_state_t *state);

/**
 * Update the 3D world-frame external disturbance force estimate given current
 * vehicle state and known thruster command u[8].
 */
rov_vec3_t rov_dob_update(rov_dob_state_t *state,
                          const rov_dob_config_t *cfg,
                          const rov_model_params_t *model,
                          rov_quat_t q_body_to_world,
                          rov_vec3_t vel_world,
                          rov_vec3_t omega_body,
                          const double u_applied[ROV_NUM_THRUSTERS],
                          double dt);

#ifdef __cplusplus
}
#endif

#endif /* ROV_DOB_H */
