#ifndef ROV_MODEL_H
#define ROV_MODEL_H

#include "math_6dof.h"
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define ROV_NUM_AXES      6
#define ROV_NUM_THRUSTERS 8

/**
 * Physical parameters for a generic 8-thruster vectored underwater ROV.
 * Coordinate convention: body frame +X forward, +Y left, +Z up;
 * world frame +Z up.
 */
typedef struct {
    double mass_kg;                     /* Rigid-body mass [kg] */
    rov_vec3_t inertia_diag;            /* Principal moments (Ixx, Iyy, Izz) [kg*m^2] */
    double gravity_mps2;                /* Gravitational acceleration [m/s^2] */
    double buoyancy_force_n;            /* Upward buoyancy force [N] */
    rov_vec3_t cog_body_m;              /* Center of gravity in body frame [m] */
    rov_vec3_t cob_body_m;              /* Center of buoyancy in body frame [m] */

    /* Linear and quadratic hydrodynamic drag coefficients in body frame */
    rov_vec3_t drag_lin_force;          /* [N / (m/s)] */
    rov_vec3_t drag_quad_force;         /* [N / (m/s)^2] */
    rov_vec3_t drag_lin_torque;         /* [N*m / (rad/s)] */
    rov_vec3_t drag_quad_torque;        /* [N*m / (rad/s)^2] */

    /* Symmetric thruster bounds and effectiveness matrix B (6x8) */
    double u_min[ROV_NUM_THRUSTERS];    /* Lower thrust bound per thruster [N] */
    double u_max[ROV_NUM_THRUSTERS];    /* Upper thrust bound per thruster [N] */
    double B[ROV_NUM_AXES][ROV_NUM_THRUSTERS]; /* Wrench w = B * u */
} rov_model_params_t;

/** Initialize default generic 8-thruster vectored ROV parameters. */
void rov_model_init_default(rov_model_params_t *params);

/** Compute body-frame wrench w[6] = [fx, fy, fz, tx, ty, tz] from thruster commands u[8]. */
void rov_model_thruster_wrench(const rov_model_params_t *params,
                               const double u[ROV_NUM_THRUSTERS],
                               rov_vec3_t *out_force_body,
                               rov_vec3_t *out_torque_body);

/** Compute hydrostatic gravity + buoyancy restoring force and torque in body frame. */
void rov_model_restoring_wrench(const rov_model_params_t *params,
                                rov_quat_t q_body_to_world,
                                rov_vec3_t *out_force_body,
                                rov_vec3_t *out_torque_body);

/** Compute linear + quadratic hydrodynamic drag force and torque in body frame. */
void rov_model_drag_wrench(const rov_model_params_t *params,
                           rov_vec3_t vel_rel_body,
                           rov_vec3_t omega_body,
                           rov_vec3_t *out_force_body,
                           rov_vec3_t *out_torque_body);

/**
 * Apply fault mask (bit i = 1 -> thruster i disabled -> 0.0) and clamp u[i]
 * to [u_min[i], u_max[i]].
 */
void rov_model_apply_limits_and_faults(const rov_model_params_t *params,
                                       uint8_t fault_mask,
                                       double u[ROV_NUM_THRUSTERS]);

#ifdef __cplusplus
}
#endif

#endif /* ROV_MODEL_H */
