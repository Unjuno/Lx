#include <math.h>
#include <stdio.h>
#include "cint.h"
#include "cint_funcs.h"

static int evaluate(double bond) {
 FINT atm[ATM_SLOTS*2]={0},bas[BAS_SLOTS*2]={0}, sh[4];
 double env[PTR_ENV_START+12]={0}, a[]={3.42525091,.62391373,.16885540},
 c[]={.15432897,.53532814,.44463454};
 const int x=PTR_ENV_START, ex=x+6, co=ex+3;
 for(int i=0;i<2;i++){
  atm[i*ATM_SLOTS+CHARGE_OF]=1;atm[i*ATM_SLOTS+PTR_COORD]=x+3*i;
  bas[i*BAS_SLOTS+ATOM_OF]=i;bas[i*BAS_SLOTS+NPRIM_OF]=3;bas[i*BAS_SLOTS+NCTR_OF]=1;
  bas[i*BAS_SLOTS+PTR_EXP]=ex;bas[i*BAS_SLOTS+PTR_COEFF]=co;
 }
 env[x+5]=bond;
 double norm=0;
 for(int i=0;i<3;i++)for(int j=0;j<3;j++)norm+=c[i]*c[j]*pow(2*sqrt(a[i]*a[j])/(a[i]+a[j]),1.5);
 for(int i=0;i<3;i++){env[ex+i]=a[i];env[co+i]=c[i]*CINTgto_norm(0,a[i])/sqrt(norm);}
 CINTIntegralFunction *fs[]={int1e_ovlp_sph,int1e_kin_sph,int1e_nuc_sph};
 printf("{\"bond_bohr\":%.17g,\"terms\":[",bond);
 for(int i=0;i<2;i++)for(int j=0;j<2;j++)for(int k=0;k<3;k++){
  sh[0]=i;sh[1]=j;double value=0;
  if(!fs[k](&value,NULL,sh,atm,2,bas,2,env,NULL,NULL)||!isfinite(value))return 2;
  printf("%s%.17g",(i||j||k)?",":"",value);
 }
 for(int n=0;n<16;n++){
  for(int k=0;k<4;k++)sh[k]=(n>>(3-k))&1;
  double value=0;
  if(!int2e_sph(&value,NULL,sh,atm,2,bas,2,env,NULL,NULL)||!isfinite(value))return 3;
  printf(",%.17g",value);
 }
 puts("]}");return 0;
}
int main(void) {
 const double a[]={.68,.74,.85};
 for(int i=0;i<3;i++){int rc=evaluate(a[i]/.52917721092);if(rc)return rc;}
 return 0;
}
