#include "math_6dof.h"

#include <math.h>
#include <stddef.h>

rov_vec3_t rov_vec3_make(double x, double y, double z) {
    rov_vec3_t v = {x, y, z};
    return v;
}

rov_vec3_t rov_vec3_zero(void) {
    rov_vec3_t v = {0.0, 0.0, 0.0};
    return v;
}

rov_vec3_t rov_vec3_add(rov_vec3_t a, rov_vec3_t b) {
    return rov_vec3_make(a.x + b.x, a.y + b.y, a.z + b.z);
}

rov_vec3_t rov_vec3_sub(rov_vec3_t a, rov_vec3_t b) {
    return rov_vec3_make(a.x - b.x, a.y - b.y, a.z - b.z);
}

rov_vec3_t rov_vec3_scale(rov_vec3_t v, double s) {
    return rov_vec3_make(v.x * s, v.y * s, v.z * s);
}

double rov_vec3_dot(rov_vec3_t a, rov_vec3_t b) {
    return a.x * b.x + a.y * b.y + a.z * b.z;
}

rov_vec3_t rov_vec3_cross(rov_vec3_t a, rov_vec3_t b) {
    return rov_vec3_make(
        a.y * b.z - a.z * b.y,
        a.z * b.x - a.x * b.z,
        a.x * b.y - a.y * b.x
    );
}

double rov_vec3_norm_sq(rov_vec3_t v) {
    return rov_vec3_dot(v, v);
}

double rov_vec3_norm(rov_vec3_t v) {
    return sqrt(rov_vec3_norm_sq(v));
}

rov_vec3_t rov_vec3_clamp_norm(rov_vec3_t v, double max_norm) {
    if (max_norm <= 0.0) {
        return rov_vec3_zero();
    }
    double n = rov_vec3_norm(v);
    if (n > max_norm && n > 1e-15) {
        return rov_vec3_scale(v, max_norm / n);
    }
    return v;
}

bool rov_vec3_is_finite(rov_vec3_t v) {
    return isfinite(v.x) && isfinite(v.y) && isfinite(v.z);
}

rov_mat3_t rov_mat3_identity(void) {
    rov_mat3_t m = {{{1.0, 0.0, 0.0},
                     {0.0, 1.0, 0.0},
                     {0.0, 0.0, 1.0}}};
    return m;
}

rov_vec3_t rov_mat3_mul_vec3(const rov_mat3_t *mat, rov_vec3_t v) {
    return rov_vec3_make(
        mat->m[0][0] * v.x + mat->m[0][1] * v.y + mat->m[0][2] * v.z,
        mat->m[1][0] * v.x + mat->m[1][1] * v.y + mat->m[1][2] * v.z,
        mat->m[2][0] * v.x + mat->m[2][1] * v.y + mat->m[2][2] * v.z
    );
}

rov_vec3_t rov_mat3_transpose_mul_vec3(const rov_mat3_t *mat, rov_vec3_t v) {
    return rov_vec3_make(
        mat->m[0][0] * v.x + mat->m[1][0] * v.y + mat->m[2][0] * v.z,
        mat->m[0][1] * v.x + mat->m[1][1] * v.y + mat->m[2][1] * v.z,
        mat->m[0][2] * v.x + mat->m[1][2] * v.y + mat->m[2][2] * v.z
    );
}

rov_mat3_t rov_mat3_mul(const rov_mat3_t *a, const rov_mat3_t *b) {
    rov_mat3_t out = {{{0.0}}};
    for (size_t i = 0; i < 3; ++i) {
        for (size_t j = 0; j < 3; ++j) {
            out.m[i][j] = a->m[i][0] * b->m[0][j]
                        + a->m[i][1] * b->m[1][j]
                        + a->m[i][2] * b->m[2][j];
        }
    }
    return out;
}

rov_mat3_t rov_mat3_transpose(const rov_mat3_t *mat) {
    rov_mat3_t out;
    for (size_t i = 0; i < 3; ++i) {
        for (size_t j = 0; j < 3; ++j) {
            out.m[i][j] = mat->m[j][i];
        }
    }
    return out;
}

rov_quat_t rov_quat_identity(void) {
    rov_quat_t q = {1.0, 0.0, 0.0, 0.0};
    return q;
}

rov_quat_t rov_quat_make(double w, double x, double y, double z) {
    rov_quat_t q = {w, x, y, z};
    return q;
}

double rov_quat_norm(rov_quat_t q) {
    return sqrt(q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z);
}

rov_quat_t rov_quat_normalize(rov_quat_t q) {
    double n = rov_quat_norm(q);
    if (!isfinite(n) || n < 1e-15) {
        return rov_quat_identity();
    }
    double inv_n = 1.0 / n;
    return rov_quat_make(q.w * inv_n, q.x * inv_n, q.y * inv_n, q.z * inv_n);
}

rov_quat_t rov_quat_conj(rov_quat_t q) {
    return rov_quat_make(q.w, -q.x, -q.y, -q.z);
}

rov_quat_t rov_quat_inv(rov_quat_t q) {
    double n2 = q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z;
    if (!isfinite(n2) || n2 < 1e-15) {
        return rov_quat_identity();
    }
    double inv_n2 = 1.0 / n2;
    return rov_quat_make(q.w * inv_n2, -q.x * inv_n2, -q.y * inv_n2, -q.z * inv_n2);
}

rov_quat_t rov_quat_mul(rov_quat_t a, rov_quat_t b) {
    return rov_quat_make(
        a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z,
        a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
        a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
        a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w
    );
}

rov_quat_t rov_quat_from_axis_angle(rov_vec3_t axis, double angle_rad) {
    double n = rov_vec3_norm(axis);
    if (n < 1e-15 || fabs(angle_rad) < 1e-15) {
        return rov_quat_identity();
    }
    double half = 0.5 * angle_rad;
    double s = sin(half) / n;
    return rov_quat_normalize(rov_quat_make(cos(half), axis.x * s, axis.y * s, axis.z * s));
}

rov_quat_t rov_quat_from_euler_zyx(double roll_rad, double pitch_rad, double yaw_rad) {
    double cr = cos(0.5 * roll_rad);
    double sr = sin(0.5 * roll_rad);
    double cp = cos(0.5 * pitch_rad);
    double sp = sin(0.5 * pitch_rad);
    double cy = cos(0.5 * yaw_rad);
    double sy = sin(0.5 * yaw_rad);

    return rov_quat_normalize(rov_quat_make(
        cr * cp * cy + sr * sp * sy,
        sr * cp * cy - cr * sp * sy,
        cr * sp * cy + sr * cp * sy,
        cr * cp * sy - sr * sp * cy
    ));
}

rov_vec3_t rov_quat_rotate_vec3(rov_quat_t q, rov_vec3_t v_body) {
    rov_quat_t qn = rov_quat_normalize(q);
    rov_vec3_t qv = rov_vec3_make(qn.x, qn.y, qn.z);
    rov_vec3_t t = rov_vec3_scale(rov_vec3_cross(qv, v_body), 2.0);
    rov_vec3_t qv_cross_t = rov_vec3_cross(qv, t);
    return rov_vec3_add(v_body, rov_vec3_add(rov_vec3_scale(t, qn.w), qv_cross_t));
}

rov_vec3_t rov_quat_inv_rotate_vec3(rov_quat_t q, rov_vec3_t v_world) {
    return rov_quat_rotate_vec3(rov_quat_conj(rov_quat_normalize(q)), v_world);
}

rov_mat3_t rov_quat_to_mat3(rov_quat_t q) {
    rov_quat_t qn = rov_quat_normalize(q);
    double w = qn.w, x = qn.x, y = qn.y, z = qn.z;
    double xx = x * x, yy = y * y, zz = z * z;
    double xy = x * y, xz = x * z, yz = y * z;
    double wx = w * x, wy = w * y, wz = w * z;

    rov_mat3_t r;
    r.m[0][0] = 1.0 - 2.0 * (yy + zz);
    r.m[0][1] = 2.0 * (xy - wz);
    r.m[0][2] = 2.0 * (xz + wy);

    r.m[1][0] = 2.0 * (xy + wz);
    r.m[1][1] = 1.0 - 2.0 * (xx + zz);
    r.m[1][2] = 2.0 * (yz - wx);

    r.m[2][0] = 2.0 * (xz - wy);
    r.m[2][1] = 2.0 * (yz + wx);
    r.m[2][2] = 1.0 - 2.0 * (xx + yy);
    return r;
}

rov_quat_t rov_quat_derivative(rov_quat_t q, rov_vec3_t omega_body) {
    rov_quat_t omega_q = rov_quat_make(0.0, omega_body.x, omega_body.y, omega_body.z);
    rov_quat_t prod = rov_quat_mul(q, omega_q);
    return rov_quat_make(0.5 * prod.w, 0.5 * prod.x, 0.5 * prod.y, 0.5 * prod.z);
}

rov_quat_t rov_quat_integrate(rov_quat_t q, rov_vec3_t omega_body, double dt) {
    double theta = rov_vec3_norm(omega_body) * dt;
    rov_quat_t dq;
    if (theta < 1e-8) {
        double half_dt = 0.5 * dt;
        double theta2 = theta * theta;
        double w_part = 1.0 - theta2 / 8.0;
        double v_scale = half_dt * (1.0 - theta2 / 24.0);
        dq = rov_quat_make(w_part,
                           omega_body.x * v_scale,
                           omega_body.y * v_scale,
                           omega_body.z * v_scale);
    } else {
        double half_theta = 0.5 * theta;
        double s = sin(half_theta) / rov_vec3_norm(omega_body);
        dq = rov_quat_make(cos(half_theta),
                           omega_body.x * s,
                           omega_body.y * s,
                           omega_body.z * s);
    }
    return rov_quat_normalize(rov_quat_mul(q, dq));
}

rov_vec3_t rov_quat_error_body(rov_quat_t q_des, rov_quat_t q_curr) {
    rov_quat_t qd = rov_quat_normalize(q_des);
    rov_quat_t qc = rov_quat_normalize(q_curr);
    rov_quat_t qe = rov_quat_mul(rov_quat_conj(qc), qd);
    double sign = (qe.w < 0.0) ? -1.0 : 1.0;
    return rov_vec3_make(2.0 * sign * qe.x,
                         2.0 * sign * qe.y,
                         2.0 * sign * qe.z);
}

bool rov_quat_is_finite(rov_quat_t q) {
    return isfinite(q.w) && isfinite(q.x) && isfinite(q.y) && isfinite(q.z);
}

bool rov_cholesky_solve(size_t n,
                        const rov_la_mat_t *A,
                        const double b[ROV_LA_MAX_DIM],
                        double x[ROV_LA_MAX_DIM]) {
    if (!A || n == 0 || n > ROV_LA_MAX_DIM) {
        return false;
    }

    double L[ROV_LA_MAX_DIM][ROV_LA_MAX_DIM] = {{0.0}};
    double y[ROV_LA_MAX_DIM] = {0.0};

    for (size_t i = 0; i < n; ++i) {
        for (size_t j = 0; j <= i; ++j) {
            double sum = A->m[i][j];
            for (size_t k = 0; k < j; ++k) {
                sum -= L[i][k] * L[j][k];
            }
            if (i == j) {
                if (!isfinite(sum) || sum <= 1e-15) {
                    return false;
                }
                L[i][j] = sqrt(sum);
            } else {
                L[i][j] = sum / L[j][j];
            }
        }
    }

    for (size_t i = 0; i < n; ++i) {
        double sum = b[i];
        for (size_t k = 0; k < i; ++k) {
            sum -= L[i][k] * y[k];
        }
        y[i] = sum / L[i][i];
    }

    for (size_t idx = n; idx > 0; --idx) {
        size_t i = idx - 1;
        double sum = y[i];
        for (size_t k = i + 1; k < n; ++k) {
            sum -= L[k][i] * x[k];
        }
        x[i] = sum / L[i][i];
        if (!isfinite(x[i])) {
            return false;
        }
    }

    return true;
}
