#ifndef ROV_CONTROLLER_6DOF_H
#define ROV_CONTROLLER_6DOF_H

#include "rov_model.h"
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

/** 6-DoF desired trajectory / setpoint. */
typedef struct {
    rov_vec3_t pos_world;       /* Desired position in world frame [m] */
    rov_vec3_t vel_world;       /* Desired velocity in world frame [m/s] */
    rov_quat_t quat_des;        /* Desired body-to-world orientation */
    rov_vec3_t omega_body;      /* Desired body angular rate [rad/s] */
} rov_setpoint_t;

/** Gains and safety limits for the 6-DoF quaternion + translation controller. */
typedef struct {
    rov_vec3_t kp_pos;          /* Translational position proportional gains [N/m] */
    rov_vec3_t kd_pos;          /* Translational velocity damping gains [N/(m/s)] */
    double     max_vel_cmd;     /* Velocity command limit from outer pos loop [m/s] */
    rov_vec3_t kp_att;          /* Attitude proportional gains [N*m/rad] */
    rov_vec3_t kd_att;          /* Angular rate damping gains [N*m/(rad/s)] */
    bool       compensate_restoring; /* Feedforward buoyancy/gravity restoring */
    bool       compensate_dob;       /* Feedforward DOB world disturbance */
} rov_ctrl_config_t;

void rov_ctrl_config_default(rov_ctrl_config_t *cfg);

/**
 * Compute desired 6-DoF body-frame wrench w_des = [fx, fy, fz, tx, ty, tz]
 * from current state, setpoint, and estimated world disturbance force.
 */
void rov_ctrl_compute_wrench(const rov_ctrl_config_t *cfg,
                             const rov_model_params_t *model,
                             rov_vec3_t pos_world,
                             rov_vec3_t vel_world,
                             rov_quat_t q_curr,
                             rov_vec3_t omega_body,
                             const rov_setpoint_t *sp,
                             rov_vec3_t f_ext_hat_world,
                             double w_des_out[ROV_NUM_AXES]);

#ifdef __cplusplus
}
#endif

#endif /* ROV_CONTROLLER_6DOF_H */
