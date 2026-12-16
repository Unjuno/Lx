#include <math.h>
#include <stdio.h>
#include <string.h>
#include "interfaces/highs_c_api.h"
#include "freight-fixture.h"

static int solve(const struct model *p) {
    void *h = Highs_create();
    double x[64], lo[64], hi[64], objective;
    HighsInt i, code;
    if (!h) return 1;
    if (Highs_setBoolOptionValue(h, "output_flag", 0) != kHighsStatusOk ||
        Highs_setIntOptionValue(h, "threads", 1) != kHighsStatusOk ||
        Highs_setIntOptionValue(h, "random_seed", 0) != kHighsStatusOk ||
        Highs_setDoubleOptionValue(h, "mip_rel_gap", 0.0) != kHighsStatusOk) goto fail;
    const double inf = Highs_getInfinity(h);
    for (i = 0; i < p->m; ++i) {
        lo[i] = p->has_lower[i] ? p->rl[i] : -inf;
        hi[i] = p->has_upper[i] ? p->ru[i] : inf;
    }
    if (p->milp) {
        code = Highs_passMip(h,p->n,p->m,p->nz,kHighsMatrixFormatColwise,
                             kHighsObjSenseMinimize,0,p->cost,p->xl,p->xu,lo,hi,
                             p->start,p->index,p->value,p->integrality);
    } else {
        code = Highs_passLp(h,p->n,p->m,p->nz,kHighsMatrixFormatColwise,
                            kHighsObjSenseMinimize,0,p->cost,p->xl,p->xu,lo,hi,
                            p->start,p->index,p->value);
    }
    if (code != kHighsStatusOk || Highs_run(h) != kHighsStatusOk ||
        Highs_getModelStatus(h) != kHighsModelStatusOptimal ||
        Highs_getSolution(h,x,NULL,NULL,NULL) != kHighsStatusOk) goto fail;
    objective = Highs_getObjectiveValue(h);
    if (!isfinite(objective)) goto fail;
    for (i = 0; i < p->n; ++i) if (!isfinite(x[i])) goto fail;
    printf("{\"schema\":\"lx.highs.c-api.fixture.v1\",\"backend\":\"highs.c_api\","
           "\"highs\":\"1.12.0\",\"problem_sha256\":\"%s\","
           "\"shape\":[%d,%d],\"nnz\":%d,\"model_status\":%d,"
           "\"objective\":%.17g,\"x\":[",
           p->hash,(int)p->m,(int)p->n,(int)p->nz,(int)kHighsModelStatusOptimal,objective);
    for (i = 0; i < p->n; ++i) printf("%s%.17g", i ? "," : "", x[i]);
    puts("]}");
    Highs_destroy(h);
    return 0;
fail:
    Highs_destroy(h);
    return 1;
}

int main(void) {
    if (strcmp(Highs_version(), "1.12.0") != 0) return 2;
    if (solve(&lp) || solve(&milp) || fflush(stdout) == EOF || ferror(stdout)) {
        fputs("HiGHS fixed fixture failed\n",stderr);
        return 1;
    }
    return 0;
}
