/* Standalone original sparse QP from the archived OSQP Python API regression. */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "osqp.h"
#include "qdldl.h"

_Static_assert(sizeof(void *) == 4, "wasm32 only");
_Static_assert(sizeof(OSQPInt) == 4 && sizeof(QDLDL_int) == 4, "32-bit indices");
_Static_assert(sizeof(OSQPFloat) == 8 && sizeof(QDLDL_float) == 8, "double precision");

int main(void) {
    OSQPInt pp[]={0,1,2,3}, pi[]={0,1,2};
    OSQPFloat px[]={2,4,6}, q[]={4,-8,-18};
    OSQPInt ap[]={0,2,4,6}, ai[]={0,1,0,2,0,3};
    OSQPFloat ax[]={1,1,1,1,1,1};
    OSQPFloat lo[]={4,0,0,0}, hi[]={4,10,10,10};
    OSQPCscMatrix p,a;
    OSQPSettings settings;
    OSQPSolver *solver=NULL;
    if(strcmp(osqp_version(),"1.0.0")!=0)return 2;
    OSQPCscMatrix_set_data(&p,3,3,3,px,pi,pp);
    OSQPCscMatrix_set_data(&a,4,3,6,ax,ai,ap);
    osqp_set_default_settings(&settings);
    settings.verbose=0;
    settings.max_iter=1000;
    settings.eps_abs=1e-9;
    settings.eps_rel=1e-9;
    if(osqp_setup(&solver,&p,q,&a,lo,hi,4,3,&settings)||!solver)return 3;
    int rc=4;
    if(!osqp_solve(solver)&&solver->info&&solver->info->status_val==OSQP_SOLVED&&solver->solution&&
       solver->solution->x&&solver->solution->y) {
        const OSQPFloat *x=solver->solution->x,*y=solver->solution->y;
        const double objective=solver->info->obj_val+39.0;
        if(isfinite(objective)&&isfinite(x[0])&&isfinite(x[1])&&isfinite(x[2])&&
           isfinite(y[0])&&isfinite(y[1])&&isfinite(y[2])&&isfinite(y[3])){
            printf("{\"schema\":\"lx.osqp.standalone.sparse.v1\",\"osqp\":\"%s\","
                   "\"status\":%d,\"iter\":%d,\"x\":[%.17g,%.17g,%.17g],"
                   "\"dual\":[%.17g,%.17g,%.17g,%.17g],\"value\":%.17g}\n",
                   osqp_version(),(int)solver->info->status_val,(int)solver->info->iter,
                   x[0],x[1],x[2],y[0],y[1],y[2],y[3],objective);
            rc=(fflush(stdout)==EOF||ferror(stdout))?5:0;
        }
    }
    return osqp_cleanup(solver)?6:rc;
}
