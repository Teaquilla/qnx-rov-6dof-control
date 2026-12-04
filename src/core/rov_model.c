#include "rov_model.h"

#include <math.h>

void rov_model_init_default(rov_model_params_t *params) {
    if (!params) {
        return;
    }

    params->mass_kg = 13.5;
    params->inertia_diag = rov_vec3_make(0.26, 0.32, 0.42);
    params->gravity_mps2 = 9.81;
    params->buoyancy_force_n = params->mass_kg * params->gravity_mps2;
    params->cog_body_m = rov_vec3_make(0.0, 0.0, 0.0);
    params->cob_body_m = rov_vec3_make(0.0, 0.0, 0.025);

    params->drag_lin_force = rov_vec3_make(4.0, 6.0, 7.0);
    params->drag_quad_force = rov_vec3_make(18.0, 28.0, 34.0);
    params->drag_lin_torque = rov_vec3_make(0.4, 0.5, 0.6);
    params->drag_quad_torque = rov_vec3_make(0.8, 1.0, 1.2);

    for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
        params->u_min[i] = -40.0;
        params->u_max[i] = 40.0;
    }

    for (size_t r = 0; r < ROV_NUM_AXES; ++r) {
        for (size_t c = 0; c < ROV_NUM_THRUSTERS; ++c) {
            params->B[r][c] = 0.0;
        }
    }

    /*
     * Generic 8-thruster vectored ROV layout:
     * Thrusters 0..3: horizontal +/-45 deg at corners (+/-Lx, +/-Ly, 0)
     * Thrusters 4..7: vertical (+Z) at corners (+/-Lvx, +/-Lvy, 0)
     */
    const double s45 = 0.70710678118654752440; /* 1 / sqrt(2) */
    const double lx = 0.18;
    const double ly = 0.14;
    const double lvx = 0.16;
    const double lvy = 0.13;

    const double h_pos[4][2] = {
        {+lx, +ly}, /* T0: front-left */
        {+lx, -ly}, /* T1: front-right */
        {-lx, +ly}, /* T2: rear-left */
        {-lx, -ly}  /* T3: rear-right */
    };
    const double h_dir[4][2] = {
        {+s45, -s45},
        {+s45, +s45},
        {+s45, +s45},
        {+s45, -s45}
    };

    for (size_t i = 0; i < 4; ++i) {
        double rx = h_pos[i][0];
        double ry = h_pos[i][1];
        double fx = h_dir[i][0];
        double fy = h_dir[i][1];

        params->B[0][i] = fx;
        params->B[1][i] = fy;
        params->B[5][i] = rx * fy - ry * fx; /* tau_z = r x f */
    }

    const double v_pos[4][2] = {
        {+lvx, +lvy}, /* T4: front-left vertical */
        {+lvx, -lvy}, /* T5: front-right vertical */
        {-lvx, +lvy}, /* T6: rear-left vertical */
        {-lvx, -lvy}  /* T7: rear-right vertical */
    };

    for (size_t i = 0; i < 4; ++i) {
        size_t col = 4U + i;
        double rx = v_pos[i][0];
        double ry = v_pos[i][1];

        params->B[2][col] = 1.0;  /* Fz */
        params->B[3][col] = +ry;  /* tau_x = ry * Fz - rz * Fy */
        params->B[4][col] = -rx;  /* tau_y = rz * Fx - rx * Fz */
    }
}

void rov_model_thruster_wrench(const rov_model_params_t *params,
                               const double u[ROV_NUM_THRUSTERS],
                               rov_vec3_t *out_force_body,
                               rov_vec3_t *out_torque_body) {
    double w[ROV_NUM_AXES] = {0.0};
    for (size_t r = 0; r < ROV_NUM_AXES; ++r) {
        double acc = 0.0;
        for (size_t c = 0; c < ROV_NUM_THRUSTERS; ++c) {
            acc += params->B[r][c] * u[c];
        }
        w[r] = acc;
    }

    if (out_force_body) {
        *out_force_body = rov_vec3_make(w[0], w[1], w[2]);
    }
    if (out_torque_body) {
        *out_torque_body = rov_vec3_make(w[3], w[4], w[5]);
    }
}

void rov_model_restoring_wrench(const rov_model_params_t *params,
                                rov_quat_t q_body_to_world,
                                rov_vec3_t *out_force_body,
                                rov_vec3_t *out_torque_body) {
    double weight = params->mass_kg * params->gravity_mps2;
    rov_vec3_t f_grav_world = rov_vec3_make(0.0, 0.0, -weight);
    rov_vec3_t f_buoy_world = rov_vec3_make(0.0, 0.0, +params->buoyancy_force_n);

    rov_vec3_t f_grav_body = rov_quat_inv_rotate_vec3(q_body_to_world, f_grav_world);
    rov_vec3_t f_buoy_body = rov_quat_inv_rotate_vec3(q_body_to_world, f_buoy_world);

    rov_vec3_t f_net = rov_vec3_add(f_grav_body, f_buoy_body);
    rov_vec3_t tau_grav = rov_vec3_cross(params->cog_body_m, f_grav_body);
    rov_vec3_t tau_buoy = rov_vec3_cross(params->cob_body_m, f_buoy_body);
    rov_vec3_t tau_net = rov_vec3_add(tau_grav, tau_buoy);

    if (out_force_body) {
        *out_force_body = f_net;
    }
    if (out_torque_body) {
        *out_torque_body = tau_net;
    }
}

static double drag_component(double v, double d_lin, double d_quad) {
    return -(d_lin * v + d_quad * v * fabs(v));
}

void rov_model_drag_wrench(const rov_model_params_t *params,
                           rov_vec3_t vel_rel_body,
                           rov_vec3_t omega_body,
                           rov_vec3_t *out_force_body,
                           rov_vec3_t *out_torque_body) {
    if (out_force_body) {
        *out_force_body = rov_vec3_make(
            drag_component(vel_rel_body.x, params->drag_lin_force.x, params->drag_quad_force.x),
            drag_component(vel_rel_body.y, params->drag_lin_force.y, params->drag_quad_force.y),
            drag_component(vel_rel_body.z, params->drag_lin_force.z, params->drag_quad_force.z)
        );
    }
    if (out_torque_body) {
        *out_torque_body = rov_vec3_make(
            drag_component(omega_body.x, params->drag_lin_torque.x, params->drag_quad_torque.x),
            drag_component(omega_body.y, params->drag_lin_torque.y, params->drag_quad_torque.y),
            drag_component(omega_body.z, params->drag_lin_torque.z, params->drag_quad_torque.z)
        );
    }
}

void rov_model_apply_limits_and_faults(const rov_model_params_t *params,
                                       uint8_t fault_mask,
                                       double u[ROV_NUM_THRUSTERS]) {
    for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
        if ((fault_mask & (uint8_t)(1U << i)) != 0U) {
            u[i] = 0.0;
            continue;
        }
        double val = u[i];
        if (!isfinite(val)) {
            val = 0.0;
        }
        if (val < params->u_min[i]) {
            val = params->u_min[i];
        } else if (val > params->u_max[i]) {
            val = params->u_max[i];
        }
        u[i] = val;
    }
}
