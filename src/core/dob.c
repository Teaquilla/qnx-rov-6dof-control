#include "dob.h"

#include <math.h>
#include <stddef.h>

void rov_dob_config_default(rov_dob_config_t *cfg) {
    if (!cfg) {
        return;
    }
    cfg->cutoff_rad_s = 4.0;
    cfg->max_force_n = 150.0;
    cfg->window_len = 4U;
}

void rov_dob_reset(rov_dob_state_t *state) {
    if (!state) {
        return;
    }
    state->initialized = false;
    state->z_state = rov_vec3_zero();
    state->f_ext_lpf = rov_vec3_zero();
    state->f_ext_hat = rov_vec3_zero();
    for (size_t i = 0; i < ROV_DOB_RING_CAP; ++i) {
        state->ring_buf[i] = rov_vec3_zero();
    }
    state->ring_head = 0U;
    state->ring_count = 0U;
}

rov_vec3_t rov_dob_update(rov_dob_state_t *state,
                          const rov_dob_config_t *cfg,
                          const rov_model_params_t *model,
                          rov_quat_t q_body_to_world,
                          rov_vec3_t vel_world,
                          rov_vec3_t omega_body,
                          const double u_applied[ROV_NUM_THRUSTERS],
                          double dt) {
    if (!state || !cfg || !model || !u_applied || dt <= 0.0) {
        return state ? state->f_ext_hat : rov_vec3_zero();
    }

    const double wc = (cfg->cutoff_rad_s > 0.0) ? cfg->cutoff_rad_s : 1.0;
    const double m = model->mass_kg;

    /* Nominal modeled world force (thrusters + restoring + still-water drag) */
    rov_vec3_t f_thr_b, f_rest_b, f_drag_b;
    rov_model_thruster_wrench(model, u_applied, &f_thr_b, NULL);
    rov_model_restoring_wrench(model, q_body_to_world, &f_rest_b, NULL);
    rov_vec3_t vel_body = rov_quat_inv_rotate_vec3(q_body_to_world, vel_world);
    rov_model_drag_wrench(model, vel_body, omega_body, &f_drag_b, NULL);

    rov_vec3_t f_model_body = rov_vec3_add(f_thr_b, rov_vec3_add(f_rest_b, f_drag_b));
    rov_vec3_t f_model_world = rov_quat_rotate_vec3(q_body_to_world, f_model_body);

    rov_vec3_t p_scaled = rov_vec3_scale(vel_world, wc * m);

    if (!state->initialized) {
        state->z_state = rov_vec3_scale(p_scaled, -1.0);
        state->f_ext_lpf = rov_vec3_zero();
        state->f_ext_hat = rov_vec3_zero();
        state->initialized = true;
    } else {
        /*
         * Momentum-based DOB without velocity differentiation:
         *   z_dot = -wc * (f_model_world + z + wc * m * v_world)
         *   f_ext_lpf = z + wc * m * v_world
         */
        double alpha = wc * dt;
        if (alpha > 0.5) {
            alpha = 0.5;
        }
        rov_vec3_t total = rov_vec3_add(f_model_world, state->f_ext_lpf);
        state->z_state = rov_vec3_sub(state->z_state, rov_vec3_scale(total, alpha));
        state->f_ext_lpf = rov_vec3_add(state->z_state, p_scaled);
        state->f_ext_lpf = rov_vec3_clamp_norm(state->f_ext_lpf, cfg->max_force_n);
    }

    /* Push into fixed-capacity ring buffer */
    state->ring_buf[state->ring_head] = state->f_ext_lpf;
    state->ring_head = (state->ring_head + 1U) % ROV_DOB_RING_CAP;
    if (state->ring_count < ROV_DOB_RING_CAP) {
        state->ring_count++;
    }

    size_t win = cfg->window_len;
    if (win < 1U) {
        win = 1U;
    } else if (win > ROV_DOB_RING_CAP) {
        win = ROV_DOB_RING_CAP;
    }
    if (win > state->ring_count) {
        win = state->ring_count;
    }

    rov_vec3_t sum = rov_vec3_zero();
    for (size_t k = 0U; k < win; ++k) {
        size_t idx = (state->ring_head + ROV_DOB_RING_CAP - 1U - k) % ROV_DOB_RING_CAP;
        sum = rov_vec3_add(sum, state->ring_buf[idx]);
    }
    state->f_ext_hat = rov_vec3_scale(sum, 1.0 / (double)win);
    return state->f_ext_hat;
}
