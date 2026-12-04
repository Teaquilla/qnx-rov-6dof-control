#ifndef ROV_ALLOCATOR_QP_H
#define ROV_ALLOCATOR_QP_H

#include "rov_model.h"
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define ROV_QP_DEFAULT_MAX_ITER 64U

/** Configuration for the bounded active-set QP thruster allocator. */
typedef struct {
    double axis_weights[ROV_NUM_AXES];  /* Diagonal weights W for wrench error */
    double reg_lambda;                  /* Tikhonov regularization on ||u||^2 */
    uint32_t max_iterations;            /* Bounded iteration cap */
    double tol;                         /* KKT / step tolerance */
} rov_allocator_qp_config_t;

/** Diagnostic telemetry from one QP allocation call. */
typedef struct {
    bool converged;                     /* True if KKT conditions satisfied */
    uint32_t iterations;                /* Active-set iterations executed */
    double objective;                   /* 0.5 * ||W(B*u - w)||^2 + 0.5*lambda*||u||^2 */
    double wrench_residual_norm;        /* ||B*u - w_des||_2 */
} rov_allocator_qp_info_t;

/** Initialize default allocator configuration. */
void rov_allocator_qp_config_default(rov_allocator_qp_config_t *cfg);

/**
 * Solve the box-constrained weighted least-squares thruster allocation QP:
 *   min_u  0.5 * ||W (B u - w_des)||_2^2 + 0.5 * reg_lambda * ||u||_2^2
 *   s.t.   u_min[i] <= u[i] <= u_max[i],  and u[i] = 0 if (fault_mask & (1u << i)).
 *
 * Uses strictly fixed-size stack arrays (zero dynamic allocation).
 */
bool rov_allocator_qp_solve(const rov_model_params_t *model,
                            const rov_allocator_qp_config_t *cfg,
                            const double w_des[ROV_NUM_AXES],
                            uint8_t fault_mask,
                            double u_out[ROV_NUM_THRUSTERS],
                            rov_allocator_qp_info_t *info_out);

/**
 * Baseline unconstrained Moore-Penrose pseudoinverse + naive elementwise clipping
 * (used strictly as A/B comparison baseline against QP allocation).
 */
bool rov_allocator_naive_clip(const rov_model_params_t *model,
                              const double w_des[ROV_NUM_AXES],
                              uint8_t fault_mask,
                              bool apply_fault_mask,
                              double u_out[ROV_NUM_THRUSTERS]);

#ifdef __cplusplus
}
#endif

#endif /* ROV_ALLOCATOR_QP_H */
