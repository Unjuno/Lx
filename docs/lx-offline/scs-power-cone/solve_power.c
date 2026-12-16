/* Fixed genuine 3.2.7 SCS power-cone weighted capacity, no guest input. */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "scs.h"
_Static_assert(sizeof(void *)==4 && sizeof(scs_int)==4 && sizeof(scs_float)==8,
               "wasm32, 32-bit index and double precision");
int main(void) {
    scs_int ap[]={0,1,3,5}, ai[]={4,0,2,1,3};
    scs_float ax[]={-1,1,-1,1,-1}, b[]={1,16,0,0,0}, c[]={-1,0,0}, alpha[]={0.25};
    ScsMatrix a={.x=ax,.i=ai,.p=ap,.m=5,.n=3};
    ScsData data={.m=5,.n=3,.A=&a,.P=NULL,.b=b,.c=c};
    ScsCone cone={.z=2,.p=alpha,.psize=1};
    ScsSettings stgs;
    ScsInfo info={0};
    scs_float x[3]={0}, y[5]={0}, s[5]={0};
    ScsSolution out={.x=x,.y=y,.s=s};
    if(strcmp(scs_version(),"3.2.7")!=0)return 2;
    scs_set_default_settings(&stgs);
    stgs.verbose=0;stgs.warm_start=0;stgs.acceleration_lookback=0;
    stgs.max_iters=2000;stgs.eps_abs=1e-9;stgs.eps_rel=1e-9;
    if(scs(&data,&cone,&stgs,&out,&info)!=SCS_SOLVED||info.status_val!=SCS_SOLVED)return 3;
    for(int k=0;k<3;k++)if(!isfinite(x[k]))return 4;
    for(int k=0;k<5;k++)if(!isfinite(y[k])||!isfinite(s[k]))return 4;
    if(!isfinite(info.pobj)||!isfinite(info.dobj))return 4;
    printf("{\"schema\":\"lx.scs.power.capacity.v1\",\"solver\":\"%s\",\"status\":%d,\"iter\":%d",
           scs_version(),(int)info.status_val,(int)info.iter);
    printf(",\"x\":[%.17g,%.17g,%.17g],\"s\":[",x[0],x[1],x[2]);
    for(int k=0;k<5;k++)printf("%s%.17g",k?",":"",s[k]);
    printf("],\"y\":[");
    for(int k=0;k<5;k++)printf("%s%.17g",k?",":"",y[k]);
    printf("],\"pobj\":%.17g,\"dobj\":%.17g}\n",info.pobj,info.dobj);
    return fflush(stdout)==EOF||ferror(stdout)?5:0;
}
