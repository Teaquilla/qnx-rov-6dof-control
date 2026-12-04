#ifndef ROV_PLANT_ROV_H
#define ROV_PLANT_ROV_H

#include "rov_model.h"
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Full 6-DoF rigid-body ROV state. */
typedef struct {
    rov_vec3_t pos_world;       /* World position [m] */
    rov_vec3_t vel_world;       /* World linear velocity [m/s] */
    rov_quat_t quat;            /* Unit quaternion (body-to-world) */
    rov_vec3_t omega_body;      /* Body angular velocity [rad/s] */
    double     sim_time_s;      /* Accumulated simulation time [s] */
} rov_plant_state_t;

/** Environment and disturbance configuration for plant simulation. */
typedef struct {
    bool       enable_drag;             /* Enable linear + quadratic hydrodynamic drag */
    bool       enable_restoring;        /* Enable gravity/buoyancy restoring wrench */
    rov_vec3_t current_vel_world;       /* Water current velocity in world frame [m/s] */
    rov_vec3_t ext_force_world;         /* Additional external world force [N] */
    rov_vec3_t ext_torque_body;         /* Additional external body torque [N*m] */
    uint8_t    fault_mask;              /* Bit i=1 disables thruster i in plant */
} rov_plant_env_t;

void rov_plant_state_init(rov_plant_state_t *state);
void rov_plant_env_init(rov_plant_env_t *env);

/**
 * Advance the 6-DoF ROV plant by one fixed step dt using 4th-order Runge-Kutta
 * (RK4) with zero dynamic memory allocation.
 */
bool rov_plant_step_rk4(rov_plant_state_t *state,
                        const rov_model_params_t *model,
                        const rov_plant_env_t *env,
                        const double u_cmd[ROV_NUM_THRUSTERS],
                        double dt);

/** Compute total linear momentum in world frame: p = m * v_world. */
rov_vec3_t rov_plant_linear_momentum(const rov_plant_state_t *state,
                                     const rov_model_params_t *model);

/** Compute total angular momentum in world frame: L = R(q) * (I * omega_body). */
rov_vec3_t rov_plant_angular_momentum_world(const rov_plant_state_t *state,
                                            const rov_model_params_t *model);

#ifdef __cplusplus
}
#endif

#endif /* ROV_PLANT_ROV_H */
