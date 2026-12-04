#ifndef ROV_MATH_6DOF_H
#define ROV_MATH_6DOF_H

#include <stdbool.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/** 3D vector in Cartesian coordinates. */
typedef struct {
    double x;
    double y;
    double z;
} rov_vec3_t;

/** Unit quaternion representing body-to-world orientation (w + xi + yj + zk). */
typedef struct {
    double w;
    double x;
    double y;
    double z;
} rov_quat_t;

/** 3x3 row-major matrix. */
typedef struct {
    double m[3][3];
} rov_mat3_t;

/* Vector operations */
rov_vec3_t rov_vec3_make(double x, double y, double z);
rov_vec3_t rov_vec3_zero(void);
rov_vec3_t rov_vec3_add(rov_vec3_t a, rov_vec3_t b);
rov_vec3_t rov_vec3_sub(rov_vec3_t a, rov_vec3_t b);
rov_vec3_t rov_vec3_scale(rov_vec3_t v, double s);
double     rov_vec3_dot(rov_vec3_t a, rov_vec3_t b);
rov_vec3_t rov_vec3_cross(rov_vec3_t a, rov_vec3_t b);
double     rov_vec3_norm_sq(rov_vec3_t v);
double     rov_vec3_norm(rov_vec3_t v);
rov_vec3_t rov_vec3_clamp_norm(rov_vec3_t v, double max_norm);
bool       rov_vec3_is_finite(rov_vec3_t v);

/* 3x3 matrix operations */
rov_mat3_t rov_mat3_identity(void);
rov_vec3_t rov_mat3_mul_vec3(const rov_mat3_t *mat, rov_vec3_t v);
rov_vec3_t rov_mat3_transpose_mul_vec3(const rov_mat3_t *mat, rov_vec3_t v);
rov_mat3_t rov_mat3_mul(const rov_mat3_t *a, const rov_mat3_t *b);
rov_mat3_t rov_mat3_transpose(const rov_mat3_t *mat);

/* Quaternion operations */
rov_quat_t rov_quat_identity(void);
rov_quat_t rov_quat_make(double w, double x, double y, double z);
double     rov_quat_norm(rov_quat_t q);
rov_quat_t rov_quat_normalize(rov_quat_t q);
rov_quat_t rov_quat_conj(rov_quat_t q);
rov_quat_t rov_quat_inv(rov_quat_t q);
rov_quat_t rov_quat_mul(rov_quat_t a, rov_quat_t b);
rov_quat_t rov_quat_from_axis_angle(rov_vec3_t axis, double angle_rad);
rov_quat_t rov_quat_from_euler_zyx(double roll_rad, double pitch_rad, double yaw_rad);
rov_vec3_t rov_quat_rotate_vec3(rov_quat_t q, rov_vec3_t v_body);
rov_vec3_t rov_quat_inv_rotate_vec3(rov_quat_t q, rov_vec3_t v_world);
rov_mat3_t rov_quat_to_mat3(rov_quat_t q);
rov_quat_t rov_quat_derivative(rov_quat_t q, rov_vec3_t omega_body);
rov_quat_t rov_quat_integrate(rov_quat_t q, rov_vec3_t omega_body, double dt);
rov_vec3_t rov_quat_error_body(rov_quat_t q_des, rov_quat_t q_curr);
bool       rov_quat_is_finite(rov_quat_t q);

/* Fixed-size linear algebra helpers (max dimension 8) */
#define ROV_LA_MAX_DIM 8

typedef struct {
    double m[ROV_LA_MAX_DIM][ROV_LA_MAX_DIM];
} rov_la_mat_t;

/**
 * Solve symmetric positive-definite linear system A * x = b using Cholesky
 * decomposition (L * L^T = A) on fixed-size stack storage.
 * Returns true on success, false if n == 0, n > ROV_LA_MAX_DIM, or not SPD.
 */
bool rov_cholesky_solve(size_t n,
                        const rov_la_mat_t *A,
                        const double b[ROV_LA_MAX_DIM],
                        double x[ROV_LA_MAX_DIM]);

#ifdef __cplusplus
}
#endif

#endif /* ROV_MATH_6DOF_H */
