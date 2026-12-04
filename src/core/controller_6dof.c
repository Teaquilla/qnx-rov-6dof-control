#include "controller_6dof.h"

#include <math.h>

void rov_ctrl_config_default(rov_ctrl_config_t *cfg) {
    if (!cfg) {
        return;
    }
    cfg->kp_pos = rov_vec3_make(27.0, 27.0, 32.0);
    cfg->kd_pos = rov_vec3_make(36.0, 36.0, 40.0);
    cfg->max_vel_cmd = 1.5;
    cfg->kp_att = rov_vec3_make(8.0, 9.0, 10.0);
    cfg->kd_att = rov_vec3_make(3.2, 3.6, 4.2);
    cfg->compensate_restoring = true;
    cfg->compensate_dob = true;
}

void rov_ctrl_compute_wrench(const rov_ctrl_config_t *cfg,
                             const rov_model_params_t *model,
                             rov_vec3_t pos_world,
                             rov_vec3_t vel_world,
                             rov_quat_t q_curr,
                             rov_vec3_t omega_body,
                             const rov_setpoint_t *sp,
                             rov_vec3_t f_ext_hat_world,
                             double w_des_out[ROV_NUM_AXES]) {
    if (!cfg || !model || !sp || !w_des_out) {
        return;
    }

    /* Translational outer loop with velocity limiting */
    rov_vec3_t pos_err = rov_vec3_sub(sp->pos_world, pos_world);
    rov_vec3_t vel_fb_rate = rov_vec3_make(
        (cfg->kd_pos.x > 1e-9) ? (cfg->kp_pos.x / cfg->kd_pos.x) * pos_err.x : 0.0,
        (cfg->kd_pos.y > 1e-9) ? (cfg->kp_pos.y / cfg->kd_pos.y) * pos_err.y : 0.0,
        (cfg->kd_pos.z > 1e-9) ? (cfg->kp_pos.z / cfg->kd_pos.z) * pos_err.z : 0.0
    );
    rov_vec3_t vel_cmd = rov_vec3_add(sp->vel_world, rov_vec3_clamp_norm(vel_fb_rate, cfg->max_vel_cmd));
    rov_vec3_t vel_err = rov_vec3_sub(vel_cmd, vel_world);

    rov_vec3_t f_world = rov_vec3_make(
        cfg->kd_pos.x * vel_err.x,
        cfg->kd_pos.y * vel_err.y,
        cfg->kd_pos.z * vel_err.z
    );

    if (cfg->compensate_dob && rov_vec3_is_finite(f_ext_hat_world)) {
        f_world = rov_vec3_sub(f_world, f_ext_hat_world);
    }

    rov_vec3_t f_des_body = rov_quat_inv_rotate_vec3(q_curr, f_world);

    /* Quaternion attitude PD + rate damping in body frame */
    rov_vec3_t att_err = rov_quat_error_body(sp->quat_des, q_curr);
    rov_vec3_t omega_err = rov_vec3_sub(sp->omega_body, omega_body);

    rov_vec3_t tau_des_body = rov_vec3_make(
        cfg->kp_att.x * att_err.x + cfg->kd_att.x * omega_err.x,
        cfg->kp_att.y * att_err.y + cfg->kd_att.y * omega_err.y,
        cfg->kp_att.z * att_err.z + cfg->kd_att.z * omega_err.z
    );

    /* Optional restoring wrench feedforward */
    if (cfg->compensate_restoring) {
        rov_vec3_t f_rest_b, tau_rest_b;
        rov_model_restoring_wrench(model, q_curr, &f_rest_b, &tau_rest_b);
        f_des_body = rov_vec3_sub(f_des_body, f_rest_b);
        tau_des_body = rov_vec3_sub(tau_des_body, tau_rest_b);
    }

    w_des_out[0] = f_des_body.x;
    w_des_out[1] = f_des_body.y;
    w_des_out[2] = f_des_body.z;
    w_des_out[3] = tau_des_body.x;
    w_des_out[4] = tau_des_body.y;
    w_des_out[5] = tau_des_body.z;
}
