/* Bounded data-only stdin bridge for the standalone HiGHS WASI command. */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "interfaces/highs_c_api.h"

enum { MAX_N=64, MAX_M=64, MAX_NZ=512, MAX_MAG=100000 };
struct model {
    uint32_t n,m,nz;
    char digest[65];
    double cost[MAX_N],xl[MAX_N],xu[MAX_N],rl[MAX_M],ru[MAX_M],values[MAX_NZ];
    unsigned char sides[MAX_M];
    HighsInt integrality[MAX_N],starts[MAX_N+1],rows[MAX_NZ];
    int has_integer;
};

static int word(uint32_t *x) {
    unsigned char b[4];
    if(fread(b,1,sizeof b,stdin)!=sizeof b) return 0;
    *x=(uint32_t)b[0]|((uint32_t)b[1]<<8)|((uint32_t)b[2]<<16)|((uint32_t)b[3]<<24);
    return 1;
}

static int coefficient(double *x) {
    uint32_t r;
    if(!word(&r))return 0;
    const int64_t value=(r<=INT32_MAX)?(int64_t)r:(int64_t)r-INT64_C(4294967296);
    if(value < -MAX_MAG || value > MAX_MAG)return 0;
    *x=(double)value;
    return 1;
}

static int read_model(struct model *p) {
    char magic[4]; uint32_t reserved;
    if(fread(magic,1,sizeof magic,stdin)!=sizeof magic || memcmp(magic,"LXH1",4)!=0 ||
       !word(&p->n)||!word(&p->m)||!word(&p->nz)||!word(&reserved)||reserved!=0 ||
       p->n==0||p->n>MAX_N||p->m==0||p->m>MAX_M||p->nz>MAX_NZ ||
       fread(p->digest,1,64,stdin)!=64) return 0;
    for(size_t i=0;i<64;i++) {
        const unsigned char ch=(unsigned char)p->digest[i];
        if(!((ch>='0'&&ch<='9')||(ch>='a'&&ch<='f')))return 0;
    }
    p->digest[64]='\0';
    for(uint32_t i=0;i<p->n;i++) {
        uint32_t kind;
        if(!coefficient(&p->cost[i])||!coefficient(&p->xl[i])||!coefficient(&p->xu[i])||
           p->xl[i]>p->xu[i]||!word(&kind)||kind>1)return 0;
        p->integrality[i]=kind?kHighsVarTypeInteger:kHighsVarTypeContinuous;
        p->has_integer|=(int)kind;
    }
    for(uint32_t i=0;i<p->m;i++) {
        uint32_t flags;
        if(!word(&flags)||flags==0||flags>3||!coefficient(&p->rl[i])||!coefficient(&p->ru[i])||
           (!(flags&1)&&p->rl[i]!=0)||(!(flags&2)&&p->ru[i]!=0)||
           (flags==3&&p->rl[i]>p->ru[i]))return 0;
        p->sides[i]=(unsigned char)flags;
    }
    uint32_t prev_col=0,prev_row=0,col_cursor=0;
    uint64_t touched=0;
    for(uint32_t i=0;i<p->nz;i++) {
        uint32_t col,row;
        if(!word(&col)||!word(&row)||col>=p->n||row>=p->m||
           (i>0&&(col<prev_col||(col==prev_col&&row<=prev_row)))||
           !coefficient(&p->values[i])||p->values[i]==0)return 0;
        while(col_cursor<=col)p->starts[col_cursor++]=(HighsInt)i;
        p->rows[i]=(HighsInt)row; touched|=UINT64_C(1)<<row;
        prev_col=col; prev_row=row;
    }
    while(col_cursor<=p->n)p->starts[col_cursor++]=(HighsInt)p->nz;
    const uint64_t all=p->m==64?UINT64_MAX:(UINT64_C(1)<<p->m)-1;
    return touched==all && fgetc(stdin)==EOF && !ferror(stdin);
}

static int solve(struct model *p) {
    void *h=Highs_create();
    if(!h)return 1;
    HighsInt rc;
    if(Highs_setBoolOptionValue(h,"output_flag",0)!=kHighsStatusOk||
       Highs_setIntOptionValue(h,"threads",1)!=kHighsStatusOk||
       Highs_setIntOptionValue(h,"random_seed",0)!=kHighsStatusOk||
       Highs_setDoubleOptionValue(h,"mip_rel_gap",0.0)!=kHighsStatusOk)goto fail;
    const double inf=Highs_getInfinity(h);
    for(uint32_t i=0;i<p->m;i++) {
        if(!(p->sides[i]&1))p->rl[i]=-inf;
        if(!(p->sides[i]&2))p->ru[i]=inf;
    }
    if(p->has_integer) {
        rc=Highs_passMip(h,p->n,p->m,p->nz,kHighsMatrixFormatColwise,kHighsObjSenseMinimize,
           0,p->cost,p->xl,p->xu,p->rl,p->ru,p->starts,p->rows,p->values,p->integrality);
    } else {
        rc=Highs_passLp(h,p->n,p->m,p->nz,kHighsMatrixFormatColwise,kHighsObjSenseMinimize,
           0,p->cost,p->xl,p->xu,p->rl,p->ru,p->starts,p->rows,p->values);
    }
    if(rc!=kHighsStatusOk||Highs_run(h)!=kHighsStatusOk)goto fail;
    const HighsInt status=Highs_getModelStatus(h);
    double x[MAX_N],value=0;
    if(status==kHighsModelStatusOptimal) {
        if(Highs_getSolution(h,x,NULL,NULL,NULL)!=kHighsStatusOk)goto fail;
        value=Highs_getObjectiveValue(h);
        if(!isfinite(value))goto fail;
        for(uint32_t i=0;i<p->n;i++)if(!isfinite(x[i]))goto fail;
    } else if(status!=kHighsModelStatusInfeasible)goto fail;
    printf("{\"schema\":\"lx.highs.c-api.job.v1\",\"backend\":\"highs.c_api\","
        "\"highs\":\"1.12.0\",\"problem_sha256\":\"%s\",\"shape\":[%u,%u],"
        "\"nnz\":%u,\"model_status\":%d,\"objective\":",p->digest,
        (unsigned)p->m,(unsigned)p->n,(unsigned)p->nz,(int)status);
    if(status==kHighsModelStatusOptimal) {
        printf("%.17g,\"x\":[",value);
        for(uint32_t i=0;i<p->n;i++)printf("%s%.17g",i?",":"",x[i]);
        puts("]}");
    }else puts("null,\"x\":null}");
    Highs_destroy(h);
    return fflush(stdout)==EOF || ferror(stdout);
fail:
    Highs_destroy(h);
    return 1;
}

int main(void) {
    struct model p={0};
    if(!read_model(&p)) {fputs("invalid bounded sparse model\n",stderr);return 2;}
    if(strcmp(Highs_version(),"1.12.0")!=0)return 3;
    if(solve(&p)) {fputs("bounded HiGHS job did not return a supported result\n",stderr);return 4;}
    return 0;
}
