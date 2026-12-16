/* Bounded mixed-rows QP on the existing genuine OSQP/QDLDL C API. */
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
    int n,m,nz,v[4][MAXN],off[MAXN+1]={0},rl[MAXN],ru[MAXN],ptr[MAXN+1],col[24],val[24];
    if(fread(magic,1,8,stdin)!=8||memcmp(magic,"LXOSQPM1",8)!=0||
       !word(&n)||n<1||n>MAXN||!word(&m)||m<1||m>MAXN||!word(&nz)||nz<m||nz>24)return 2;
    for(int k=0;k<n;k++)if(!word(&v[0][k]))return 2;
    for(int k=1;k<n;k++)if(!word(&off[k]))return 2;
    for(int row=1;row<4;row++)for(int k=0;k<n;k++)if(!word(&v[row][k]))return 2;
    for(int k=0;k<m;k++)if(!word(&rl[k]))return 2;
    for(int k=0;k<m;k++)if(!word(&ru[k])||ru[k]<rl[k])return 2;
    for(int k=0;k<=m;k++)if(!word(&ptr[k])||ptr[k]<0||ptr[k]>nz||
       (k&&ptr[k]<=ptr[k-1]))return 2;
    if(ptr[0]!=0||ptr[m]!=nz)return 2;
    for(int k=0;k<nz;k++)if(!word(&col[k])||col[k]<0||col[k]>=n)return 2;
    for(int r=0;r<m;r++)for(int k=ptr[r]+1;k<ptr[r+1];k++)if(col[k]<=col[k-1])return 2;
    for(int k=0;k<nz;k++)if(!word(&val[k])||val[k]==0)return 2;
    if(fgetc(stdin)!=EOF||ferror(stdin))return 2;
    OSQPInt pp[MAXN+1],pi[2*MAXN],ap[MAXN+1],ai[24+MAXN];
    OSQPFloat px[2*MAXN],q[MAXN],ax[24+MAXN],lo[2*MAXN],hi[2*MAXN];
    for(int k=0;k<m;k++){lo[k]=rl[k];hi[k]=ru[k];}
    int nnz=0,anz=0;
    for(int k=0;k<n;k++){
        if(v[0][k]<=abs(off[k])+abs(off[k+1])||v[2][k]>=v[3][k])return 2;
        q[k]=v[1][k];pp[k]=nnz;
        if(off[k]!=0){pi[nnz]=k-1;px[nnz++]=off[k];}
        pi[nnz]=k;px[nnz++]=v[0][k];
        lo[m+k]=v[2][k];hi[m+k]=v[3][k];
        ap[k]=anz;
        for(int r=0;r<m;r++)for(int idx=ptr[r];idx<ptr[r+1];idx++){
            if(col[idx]==k){ai[anz]=r;ax[anz++]=val[idx];break;}
        }
        ai[anz]=m+k;ax[anz++]=1;
    }
    pp[n]=nnz;ap[n]=anz;
    if(anz!=nz+n||strcmp(osqp_version(),"1.0.0")!=0)return 2;
    OSQPCscMatrix p,a;
    OSQPSettings settings;
    OSQPSolver *solver=NULL;
    OSQPCscMatrix_set_data(&p,n,n,nnz,px,pi,pp);
    OSQPCscMatrix_set_data(&a,m+n,n,anz,ax,ai,ap);
    osqp_set_default_settings(&settings);
    settings.verbose=0;settings.max_iter=1000;settings.eps_abs=1e-9;settings.eps_rel=1e-9;
    if(osqp_setup(&solver,&p,q,&a,lo,hi,m+n,n,&settings)||!solver)return 3;
    int rc=4;
    if(!osqp_solve(solver)&&solver->info&&solver->info->status_val==OSQP_SOLVED&&
       solver->solution&&solver->solution->x&&solver->solution->y){
        const OSQPFloat *x=solver->solution->x,*y=solver->solution->y;
        double objective=solver->info->obj_val;
        int finite=isfinite(objective);
        for(int i=0;i<n;i++)finite=finite&&isfinite(x[i]);
        for(int i=0;i<m+n;i++)finite=finite&&isfinite(y[i]);
        if(finite){
            printf("{\"schema\":\"" SCHEMA "\",\"osqp\":\"%s\",\"status\":%d,\"iter\":%d,\"x\":[",
                   osqp_version(),(int)solver->info->status_val,(int)solver->info->iter);
            for(int i=0;i<n;i++)printf("%s%.17g",i?",":"",x[i]);
            printf("],\"dual\":[");
            for(int i=0;i<m+n;i++)printf("%s%.17g",i?",":"",y[i]);
            printf("],\"value\":%.17g}\n",objective);
            rc=(fflush(stdout)==EOF||ferror(stdout))?5:0;
        }
    }
    return osqp_cleanup(solver)?6:rc;
}
