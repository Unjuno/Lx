/* Public OSQP C API: projection of (4,5) onto x,y >= 0, 2x+y <= 8. */
#include <math.h>
#include <stdio.h>
#include "osqp.h"
#include "qdldl.h"

_Static_assert(sizeof(void *) == 4, "wasm32 only");
_Static_assert(sizeof(OSQPInt) == 4 && sizeof(QDLDL_int) == 4, "index width");
_Static_assert(sizeof(OSQPFloat) == 8 && sizeof(QDLDL_float) == 8, "scalar width");

int main(void) {
    OSQPInt pi[] = {0, 1}, pp[] = {0, 1, 2};
    OSQPFloat px[] = {2, 2}, q[] = {-8, -10};
    OSQPInt ai[] = {0, 2, 1, 2}, ap[] = {0, 2, 4};
    OSQPFloat ax[] = {1, 2, 1, 1};
    OSQPFloat lo[] = {0, 0, -OSQP_INFTY}, hi[] = {OSQP_INFTY, OSQP_INFTY, 8};
    OSQPCscMatrix P, A;
    OSQPSettings settings;
    OSQPSolver *solver = NULL;
    OSQPCscMatrix_set_data(&P, 2, 2, 2, px, pi, pp);
    OSQPCscMatrix_set_data(&A, 3, 2, 4, ax, ai, ap);
    osqp_set_default_settings(&settings);
    settings.verbose = 0;
    settings.max_iter = 1000;
    settings.eps_abs = 1e-9;
    settings.eps_rel = 1e-9;
    if (osqp_setup(&solver, &P, q, &A, lo, hi, 3, 2, &settings) || !solver)
        return 2;
    int rc = 3;
    if (!osqp_solve(solver) && solver->info && solver->info->status_val == OSQP_SOLVED &&
        solver->solution && solver->solution->x && solver->solution->y) {
        const double *x = solver->solution->x, *y = solver->solution->y;
        double value = solver->info->obj_val + 41;
        if (isfinite(value) && isfinite(x[0]) && isfinite(x[1]) &&
            isfinite(y[0]) && isfinite(y[1]) && isfinite(y[2])) {
            printf("{\"osqp\":\"%s\",\"status\":%d,\"iter\":%d,"
                   "\"x\":[%.17g,%.17g],\"value\":%.17g,\"dual\":[%.17g,%.17g,%.17g]}\n",
                   osqp_version(), solver->info->status_val, solver->info->iter,
                   x[0], x[1], value, y[0], y[1], y[2]);
            rc = 0;
        }
    }
    return osqp_cleanup(solver) ? 4 : rc;
}
