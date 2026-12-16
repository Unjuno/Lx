/* Bounded tridiag-budget QP on the existing genuine OSQP/QDLDL C API. */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "osqp.h"
#include "qdldl.h"
#define MAXN 8
#define LIMIT 256
#define SCHEMA "lx.osqp.tridiag-budget.v1"
_Static_assert(sizeof(void *) == 4 && sizeof(OSQPInt) == 4 && sizeof(QDLDL_int) == 4, "wasm32 indices");
_Static_assert(sizeof(OSQPFloat)==8 && sizeof(QDLDL_float)==8, "double precision");

static int word(int *value) {
    unsigned char b[4];
    if(fread(b,1,4,stdin)!=4)return 0;
    uint32_t u=(uint32_t)b[0]|((uint32_t)b[1]<<8)|((uint32_t)b[2]<<16)|((uint32_t)b[3]<<24);
    if(u<=LIMIT)*value=(int)u;
    else if(u>=UINT32_MAX-LIMIT+1)*value=-(int)(UINT32_MAX-u+1);
    else return 0;
    return 1;
}

int main(void) {
    unsigned char magic[8];
    int n,b,v[4][MAXN],off[MAXN+1]={0},lo_sum=0,hi_sum=0;
    if(fread(magic,1,8,stdin)!=8||memcmp(magic,"LXOSQPT1",8)!=0||
       !word(&n)||n<1||n>MAXN||!word(&b))return 2;
    for(int i=0;i<n;i++)if(!word(&v[0][i]))return 2;
    for(int i=1;i<n;i++)if(!word(&off[i]))return 2;
    for(int row=1;row<4;row++)for(int i=0;i<n;i++)if(!word(&v[row][i]))return 2;
    if(fgetc(stdin)!=EOF||ferror(stdin))return 2;
    OSQPInt pp[MAXN+1],pi[2*MAXN],ap[MAXN+1],ai[2*MAXN];
    OSQPFloat px[2*MAXN],q[MAXN],ax[2*MAXN],lo[MAXN+1],hi[MAXN+1];
    lo[0]=hi[0]=b;
    int nnz=0;
    for(int i=0;i<n;i++){
        if(v[0][i]<=abs(off[i])+abs(off[i+1])||v[2][i]>=v[3][i])return 2;
        lo_sum+=v[2][i];hi_sum+=v[3][i];
        q[i]=v[1][i];pp[i]=nnz;
        if(off[i]!=0){pi[nnz]=i-1;px[nnz++]=off[i];}
        pi[nnz]=i;px[nnz++]=v[0][i];
        lo[i+1]=v[2][i];hi[i+1]=v[3][i];
        ap[i]=2*i;ai[2*i]=0;ai[2*i+1]=i+1;ax[2*i]=ax[2*i+1]=1;
    }
    pp[n]=nnz;ap[n]=2*n;
    if(lo_sum>=b||b>=hi_sum||strcmp(osqp_version(),"1.0.0")!=0)return 2;
    OSQPCscMatrix p,a;
    OSQPSettings settings;
    OSQPSolver *solver=NULL;
    OSQPCscMatrix_set_data(&p,n,n,nnz,px,pi,pp);
    OSQPCscMatrix_set_data(&a,n+1,n,2*n,ax,ai,ap);
    osqp_set_default_settings(&settings);
    settings.verbose=0;settings.max_iter=1000;settings.eps_abs=1e-9;settings.eps_rel=1e-9;
    if(osqp_setup(&solver,&p,q,&a,lo,hi,n+1,n,&settings)||!solver)return 3;
    int rc=4;
    if(!osqp_solve(solver)&&solver->info&&solver->info->status_val==OSQP_SOLVED&&
       solver->solution&&solver->solution->x&&solver->solution->y){
        const OSQPFloat *x=solver->solution->x,*y=solver->solution->y;
        double objective=solver->info->obj_val;
        int finite=isfinite(objective);
        for(int i=0;i<n;i++)finite=finite&&isfinite(x[i]);
        for(int i=0;i<=n;i++)finite=finite&&isfinite(y[i]);
        if(finite){
            printf("{\"schema\":\"" SCHEMA "\",\"osqp\":\"%s\",\"status\":%d,\"iter\":%d,\"x\":[",
                   osqp_version(),(int)solver->info->status_val,(int)solver->info->iter);
            for(int i=0;i<n;i++)printf("%s%.17g",i?",":"",x[i]);
            printf("],\"dual\":[");
            for(int i=0;i<=n;i++)printf("%s%.17g",i?",":"",y[i]);
            printf("],\"value\":%.17g}\n",objective);
            rc=(fflush(stdout)==EOF||ferror(stdout))?5:0;
        }
    }
    return osqp_cleanup(solver)?6:rc;
}
