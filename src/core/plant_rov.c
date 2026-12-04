#include "plant_rov.h"

#include <math.h>
#include <stddef.h>

typedef struct {
    rov_vec3_t pos_dot;
    rov_vec3_t vel_dot;
    rov_quat_t quat_dot;
    rov_vec3_t omega_dot;
} plant_deriv_t;

void rov_plant_state_init(rov_plant_state_t *state) {
    if (!state) {
        return;
    }
    state->pos_world = rov_vec3_zero();
    state->vel_world = rov_vec3_zero();
    state->quat = rov_quat_identity();
    state->omega_body = rov_vec3_zero();
    state->sim_time_s = 0.0;
}

void rov_plant_env_init(rov_plant_env_t *env) {
    if (!env) {
        return;
    }
    env->enable_drag = true;
    env->enable_restoring = true;
    env->current_vel_world = rov_vec3_zero();
    env->ext_force_world = rov_vec3_zero();
    env->ext_torque_body = rov_vec3_zero();
    env->fault_mask = 0U;
}

static void eval_deriv(const rov_plant_state_t *s,
                       const rov_model_params_t *model,
                       const rov_plant_env_t *env,
                       rov_vec3_t f_thr_body,
                       rov_vec3_t tau_thr_body,
                       plant_deriv_t *out) {
    rov_quat_t qn = rov_quat_normalize(s->quat);
    rov_vec3_t f_body = f_thr_body;
    rov_vec3_t tau_body = rov_vec3_add(tau_thr_body, env->ext_torque_body);

    if (env->enable_drag) {
        rov_vec3_t rel_world = rov_vec3_sub(s->vel_world, env->current_vel_world);
        rov_vec3_t rel_body = rov_quat_inv_rotate_vec3(qn, rel_world);
        rov_vec3_t f_drag_b, tau_drag_b;
        rov_model_drag_wrench(model, rel_body, s->omega_body, &f_drag_b, &tau_drag_b);
        f_body = rov_vec3_add(f_body, f_drag_b);
        tau_body = rov_vec3_add(tau_body, tau_drag_b);
    }

    if (env->enable_restoring) {
        rov_vec3_t f_rest_b, tau_rest_b;
        rov_model_restoring_wrench(model, qn, &f_rest_b, &tau_rest_b);
        f_body = rov_vec3_add(f_body, f_rest_b);
        tau_body = rov_vec3_add(tau_body, tau_rest_b);
    }

    rov_vec3_t f_world = rov_vec3_add(rov_quat_rotate_vec3(qn, f_body), env->ext_force_world);
    double inv_m = 1.0 / model->mass_kg;

    /* Euler rigid-body rotational dynamics: I * omega_dot = tau - omega x (I * omega) */
    rov_vec3_t I_omega = rov_vec3_make(
        model->inertia_diag.x * s->omega_body.x,
        model->inertia_diag.y * s->omega_body.y,
        model->inertia_diag.z * s->omega_body.z
    );
    rov_vec3_t coriolis = rov_vec3_cross(s->omega_body, I_omega);
    rov_vec3_t tau_net = rov_vec3_sub(tau_body, coriolis);

    out->pos_dot = s->vel_world;
    out->vel_dot = rov_vec3_scale(f_world, inv_m);
    out->quat_dot = rov_quat_derivative(qn, s->omega_body);
    out->omega_dot = rov_vec3_make(
        tau_net.x / model->inertia_diag.x,
        tau_net.y / model->inertia_diag.y,
        tau_net.z / model->inertia_diag.z
    );
}

static rov_plant_state_t state_add_scaled(const rov_plant_state_t *s,
                                          const plant_deriv_t *k,
                                          double scale) {
    rov_plant_state_t out;
    out.pos_world = rov_vec3_add(s->pos_world, rov_vec3_scale(k->pos_dot, scale));
    out.vel_world = rov_vec3_add(s->vel_world, rov_vec3_scale(k->vel_dot, scale));
    out.quat = rov_quat_make(
        s->quat.w + k->quat_dot.w * scale,
        s->quat.x + k->quat_dot.x * scale,
        s->quat.y + k->quat_dot.y * scale,
        s->quat.z + k->quat_dot.z * scale
    );
    out.omega_body = rov_vec3_add(s->omega_body, rov_vec3_scale(k->omega_dot, scale));
    out.sim_time_s = s->sim_time_s + scale;
    return out;
}

bool rov_plant_step_rk4(rov_plant_state_t *state,
                        const rov_model_params_t *model,
                        const rov_plant_env_t *env,
                        const double u_cmd[ROV_NUM_THRUSTERS],
                        double dt) {
    if (!state || !model || !env || !u_cmd || dt <= 0.0 || !isfinite(dt)) {
        return false;
    }

    double u_applied[ROV_NUM_THRUSTERS];
    for (size_t i = 0; i < ROV_NUM_THRUSTERS; ++i) {
        u_applied[i] = u_cmd[i];
    }
    rov_model_apply_limits_and_faults(model, env->fault_mask, u_applied);

    rov_vec3_t f_thr_b, tau_thr_b;
    rov_model_thruster_wrench(model, u_applied, &f_thr_b, &tau_thr_b);

    plant_deriv_t k1, k2, k3, k4;
    eval_deriv(state, model, env, f_thr_b, tau_thr_b, &k1);

    rov_plant_state_t s2 = state_add_scaled(state, &k1, 0.5 * dt);
    eval_deriv(&s2, model, env, f_thr_b, tau_thr_b, &k2);

    rov_plant_state_t s3 = state_add_scaled(state, &k2, 0.5 * dt);
    eval_deriv(&s3, model, env, f_thr_b, tau_thr_b, &k3);

    rov_plant_state_t s4 = state_add_scaled(state, &k3, dt);
    eval_deriv(&s4, model, env, f_thr_b, tau_thr_b, &k4);

    const double h6 = dt / 6.0;
    state->pos_world = rov_vec3_make(
        state->pos_world.x + h6 * (k1.pos_dot.x + 2.0 * k2.pos_dot.x + 2.0 * k3.pos_dot.x + k4.pos_dot.x),
        state->pos_world.y + h6 * (k1.pos_dot.y + 2.0 * k2.pos_dot.y + 2.0 * k3.pos_dot.y + k4.pos_dot.y),
        state->pos_world.z + h6 * (k1.pos_dot.z + 2.0 * k2.pos_dot.z + 2.0 * k3.pos_dot.z + k4.pos_dot.z)
    );
    state->vel_world = rov_vec3_make(
        state->vel_world.x + h6 * (k1.vel_dot.x + 2.0 * k2.vel_dot.x + 2.0 * k3.vel_dot.x + k4.vel_dot.x),
        state->vel_world.y + h6 * (k1.vel_dot.y + 2.0 * k2.vel_dot.y + 2.0 * k3.vel_dot.y + k4.vel_dot.y),
        state->vel_world.z + h6 * (k1.vel_dot.z + 2.0 * k2.vel_dot.z + 2.0 * k3.vel_dot.z + k4.vel_dot.z)
    );
    state->quat = rov_quat_normalize(rov_quat_make(
        state->quat.w + h6 * (k1.quat_dot.w + 2.0 * k2.quat_dot.w + 2.0 * k3.quat_dot.w + k4.quat_dot.w),
        state->quat.x + h6 * (k1.quat_dot.x + 2.0 * k2.quat_dot.x + 2.0 * k3.quat_dot.x + k4.quat_dot.x),
        state->quat.y + h6 * (k1.quat_dot.y + 2.0 * k2.quat_dot.y + 2.0 * k3.quat_dot.y + k4.quat_dot.y),
        state->quat.z + h6 * (k1.quat_dot.z + 2.0 * k2.quat_dot.z + 2.0 * k3.quat_dot.z + k4.quat_dot.z)
    ));
    state->omega_body = rov_vec3_make(
        state->omega_body.x + h6 * (k1.omega_dot.x + 2.0 * k2.omega_dot.x + 2.0 * k3.omega_dot.x + k4.omega_dot.x),
        state->omega_body.y + h6 * (k1.omega_dot.y + 2.0 * k2.omega_dot.y + 2.0 * k3.omega_dot.y + k4.omega_dot.y),
        state->omega_body.z + h6 * (k1.omega_dot.z + 2.0 * k2.omega_dot.z + 2.0 * k3.omega_dot.z + k4.omega_dot.z)
    );
    state->sim_time_s += dt;

    return rov_vec3_is_finite(state->pos_world)
        && rov_vec3_is_finite(state->vel_world)
        && rov_quat_is_finite(state->quat)
        && rov_vec3_is_finite(state->omega_body);
}

rov_vec3_t rov_plant_linear_momentum(const rov_plant_state_t *state,
                                     const rov_model_params_t *model) {
    return rov_vec3_scale(state->vel_world, model->mass_kg);
}

rov_vec3_t rov_plant_angular_momentum_world(const rov_plant_state_t *state,
                                            const rov_model_params_t *model) {
    rov_vec3_t L_body = rov_vec3_make(
        model->inertia_diag.x * state->omega_body.x,
        model->inertia_diag.y * state->omega_body.y,
        model->inertia_diag.z * state->omega_body.z
    );
    return rov_quat_rotate_vec3(state->quat, L_body);
}
