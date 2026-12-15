#include <Python.h>
#include <cstdio>
#include "tree_shap.h"
int main() {
    int le[]={1,-1,3,-1,-1},ri[]={2,-1,4,-1,-1},de[]={1,-1,3,-1,-1},fe[]={0,-1,1,-1,-1};
    tfloat th[]={.5,0,.5,0,0},va[]={3,1,5,3,7},w[]={4,2,2,1,1},offset[]={0};
    tfloat x[]={0,0,0,1,1,0,1,1},out[12]={};
    bool missing[8]={};
    TreeEnsemble t(le,ri,de,fe,th,va,w,2,1,offset,5,1);
    ExplanationDataset d(x,missing,nullptr,nullptr,nullptr,4,2,0);
    dense_tree_path_dependent(t,d,out,nullptr);
    std::puts("[");
    for (int i=0;i<4;i++) {
        auto q=out+3*i;
        std::printf("%s{\"base\":%.17g,\"phi\":[%.17g,%.17g],\"prediction\":%.17g}",i?",":"",q[2],q[0],q[1],q[0]+q[1]+q[2]);
    }
    std::puts("]");
}
