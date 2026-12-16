/* Genuine SCS 3.2.7: one coupled sparse SOC + EXP allocation. */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "scs.h"
#define SCHEMA "lx.scs.mixed.risk-cost.v1"
_Static_assert(sizeof(void*)==4 && sizeof(scs_int)==4 && sizeof(scs_float)==8,
               "wasm32 indices and double precision");
int main(void) {
    scs_int ap[]={0,1,2,6,8}, ai[]={7,2,0,1,3,5,0,4}, qdim[]={3};
    scs_float ax[]={-1,-1,1,1,-3,-1,1,-4};
    scs_float b[]={2,1,0,0,0,-1,1,0}, c[]={1,1,0,0};
    ScsMatrix a={.x=ax,.i=ai,.p=ap,.m=8,.n=4};
    ScsData data={.m=8,.n=4,.A=&a,.P=NULL,.b=b,.c=c};
    ScsCone cone={.z=1,.l=1,.q=qdim,.qsize=1,.ep=1};
    ScsSettings stgs;ScsInfo info={0};
    scs_float x[4]={0},y[8]={0},s[8]={0};
    ScsSolution out={.x=x,.y=y,.s=s};
    if(strcmp(scs_version(),"3.2.7")!=0)return 2;
    scs_set_default_settings(&stgs);
    stgs.verbose=0;stgs.warm_start=0;stgs.acceleration_lookback=0;
    stgs.max_iters=2000;stgs.eps_abs=1e-9;stgs.eps_rel=1e-9;
    if(scs(&data,&cone,&stgs,&out,&info)!=SCS_SOLVED||info.status_val!=SCS_SOLVED)return 3;
    for(int k=0;k<4;k++)if(!isfinite(x[k]))return 4;
    for(int k=0;k<8;k++)if(!isfinite(y[k])||!isfinite(s[k]))return 4;
    if(!isfinite(info.pobj)||!isfinite(info.dobj))return 4;
    printf("{\"schema\":\"" SCHEMA "\",\"solver\":\"%s\",\"status\":%d,\"iter\":%d,\"x\":[",
           scs_version(),(int)info.status_val,(int)info.iter);
    for(int k=0;k<4;k++)printf("%s%.17g",k?",":"",x[k]);
    printf("],\"s\":[");
    for(int k=0;k<8;k++)printf("%s%.17g",k?",":"",s[k]);
    printf("],\"y\":[");
    for(int k=0;k<8;k++)printf("%s%.17g",k?",":"",y[k]);
    printf("],\"pobj\":%.17g,\"dobj\":%.17g}\n",info.pobj,info.dobj);
    return fflush(stdout)==EOF||ferror(stdout)?5:0;
}
