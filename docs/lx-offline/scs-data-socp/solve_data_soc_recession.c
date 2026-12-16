/* Bounded canonical stdin subset; verified upstream SCS 3.2.7 direct C. */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "scs.h"
#define SCHEMA "lx.scs.user-soc.v1"
#define NMAX 6
#define MMAX 13
#define NZMAX 36
#define LIM 64
_Static_assert(sizeof(void*)==4 && sizeof(scs_int)==4 && sizeof(scs_float)==8,
               "wasm32 indices and double precision");
static int word(int *v) {
    unsigned char b[4];
    if(fread(b,1,4,stdin)!=4)return 0;
    uint32_t w=(uint32_t)b[0]|((uint32_t)b[1]<<8)|((uint32_t)b[2]<<16)|((uint32_t)b[3]<<24);
    if(w<=LIM)*v=(int)w;
    else if(w>=UINT32_MAX-LIM+1)*v=-(int)(UINT32_MAX-w+1);
    else return 0;
    return 1;
}
int main(void) {
    unsigned char magic[8];
    int n,z,l,q,nz,v,ptr[MMAX+1],col[NZMAX],val[NZMAX];
    if(fread(magic,1,8,stdin)!=8||memcmp(magic,"LXSCSU01",8)!=0||
       !word(&n)||n<1||n>NMAX||!word(&z)||z<0||!word(&l)||l<0||z+l>8||
       !word(&q)||q<3||q>5||!word(&nz)||nz<1||nz>NZMAX)return 2;
    int m=z+l+q;
    scs_float b[MMAX], c[NMAX];
    for(int i=0;i<m;i++){if(!word(&v))return 2;b[i]=v;}
    for(int i=0;i<n;i++){if(!word(&v))return 2;c[i]=v;}
    for(int i=0;i<=m;i++)if(!word(&ptr[i])||ptr[i]<0||ptr[i]>nz||
        (i&&ptr[i]<=ptr[i-1]))return 2;
    if(ptr[0]!=0||ptr[m]!=nz)return 2;
    for(int i=0;i<nz;i++)if(!word(&col[i])||col[i]<0||col[i]>=n)return 2;
    for(int r=0;r<m;r++)for(int i=ptr[r]+1;i<ptr[r+1];i++)if(col[i]<=col[i-1])return 2;
    for(int i=0;i<nz;i++)if(!word(&val[i])||val[i]==0)return 2;
    if(fgetc(stdin)!=EOF||ferror(stdin)||strcmp(scs_version(),"3.2.7")!=0)return 2;
    scs_int ap[NMAX+1],ai[NZMAX],qdim[]={q};
    scs_float ax[NZMAX];
    int cnt=0;
    for(int j=0;j<n;j++){
        ap[j]=cnt;
        for(int r=0;r<m;r++)for(int i=ptr[r];i<ptr[r+1];i++)
            if(col[i]==j){ai[cnt]=r;ax[cnt++]=val[i];break;}
    }
    ap[n]=cnt;if(cnt!=nz)return 2;
    ScsMatrix a={.x=ax,.i=ai,.p=ap,.m=m,.n=n};
    ScsData data={.m=m,.n=n,.A=&a,.P=NULL,.b=b,.c=c};
    ScsCone cone={.z=z,.l=l,.q=qdim,.qsize=1};
    ScsSettings stgs;ScsInfo info={0};
    scs_float x[NMAX]={0},y[MMAX]={0},s[MMAX]={0};
    ScsSolution out={.x=x,.y=y,.s=s};
    scs_set_default_settings(&stgs);
    stgs.verbose=0;stgs.warm_start=0;stgs.acceleration_lookback=0;
    stgs.max_iters=2000;stgs.eps_abs=1e-9;stgs.eps_rel=1e-9;
    scs_int status=scs(&data,&cone,&stgs,&out,&info);
    if(status==SCS_INFEASIBLE&&info.status_val==SCS_INFEASIBLE){
        for(int k=0;k<m;k++)if(!isfinite(y[k]))return 4;
        printf("{\"schema\":\"" SCHEMA "\",\"solver\":\"%s\",\"status\":%d,\"result\":\"primal_infeasible\",\"certificate_y\":[",
               scs_version(),(int)status);
        for(int k=0;k<m;k++)printf("%s%.17g",k?",":"",y[k]);
        printf("]}\n");
        return fflush(stdout)==EOF||ferror(stdout)?5:0;
    }
    if(status==SCS_UNBOUNDED&&info.status_val==SCS_UNBOUNDED){
        for(int k=0;k<n;k++)if(!isfinite(x[k]))return 4;
        for(int k=0;k<m;k++)if(!isfinite(s[k]))return 4;
        printf("{\"schema\":\"" SCHEMA "\",\"solver\":\"%s\",\"status\":%d,\"result\":\"primal_unbounded\",\"ray_x\":[",
               scs_version(),(int)status);
        for(int k=0;k<n;k++)printf("%s%.17g",k?",":"",x[k]);
        printf("],\"ray_s\":[");
        for(int k=0;k<m;k++)printf("%s%.17g",k?",":"",s[k]);
        printf("]}\n");
        return fflush(stdout)==EOF||ferror(stdout)?5:0;
    }
    if(status!=SCS_SOLVED||info.status_val!=SCS_SOLVED)return 3;
    for(int k=0;k<n;k++)if(!isfinite(x[k]))return 4;
    for(int k=0;k<m;k++)if(!isfinite(y[k])||!isfinite(s[k]))return 4;
    if(!isfinite(info.pobj)||!isfinite(info.dobj))return 4;
    printf("{\"schema\":\"" SCHEMA "\",\"solver\":\"%s\",\"status\":%d,\"iter\":%d,\"x\":[",
           scs_version(),(int)info.status_val,(int)info.iter);
    for(int k=0;k<n;k++)printf("%s%.17g",k?",":"",x[k]);
    printf("],\"s\":[");
    for(int k=0;k<m;k++)printf("%s%.17g",k?",":"",s[k]);
    printf("],\"y\":[");
    for(int k=0;k<m;k++)printf("%s%.17g",k?",":"",y[k]);
    printf("],\"pobj\":%.17g,\"dobj\":%.17g}\n",info.pobj,info.dobj);
    return fflush(stdout)==EOF||ferror(stdout)?5:0;
}
