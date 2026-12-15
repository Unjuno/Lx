#include "predictor/predict_fn.h"
#include <cmath>
#include <cstdio>
using Node=xgboost::RegTree::Node;
int main(){
Node t0[5];
t0[0].SetSplit(0, 0x1.0000000000000p+1f, 1); t0[0].SetLeftChild(1); t0[0].SetRightChild(2);
t0[1].SetLeaf(-0x1.eaaaa98c55e44p+0f);
t0[2].SetSplit(0, 0x1.8000000000000p+1f, 0); t0[2].SetLeftChild(3); t0[2].SetRightChild(4);
t0[3].SetLeaf(0x1.dddde01a876acp-2f);
t0[4].SetLeaf(0x1.4333333333333p+1f);
Node t1[5];
t1[0].SetSplit(0, 0x1.0000000000000p+0f, 1); t1[0].SetLeftChild(1); t1[0].SetRightChild(2);
t1[1].SetLeaf(-0x1.1333333333333p-1f);
t1[2].SetSplit(1, 0x1.0000000000000p+0f, 0); t1[2].SetLeftChild(3); t1[2].SetRightChild(4);
t1[3].SetLeaf(0x1.99997fd487bd6p-8f);
t1[4].SetLeaf(0x1.47ae147ae147bp-1f);
float q[][2]={{0x0.0p+0f,0x0.0p+0f},{0x1.0000000000000p+1f,0x1.0000000000000p+0f},{0x1.8000000000000p+1f,0x0.0p+0f},{0x1.0000000000000p+0f,0x1.0000000000000p+0f},{NAN,0x0.0p+0f},{0x1.8000000000000p+1f,NAN},{NAN,NAN},{0x1.8000000000000p+0f,0x1.0000000000000p-1f},{0x1.0000000000000p+1f,0x0.0p+0f}};
for(auto &row:q){ float sum=0x1.4cccccccccccdp+0f;
{int j=0; while(!t0[j].IsLeaf()){auto v=row[t0[j].SplitIndex()]; j=xgboost::predictor::GetNextNode<true,false>(t0[j],j,v,std::isnan(v),{});} sum+=t0[j].LeafValue(); std::printf("%d ",j);}
{int j=0; while(!t1[j].IsLeaf()){auto v=row[t1[j].SplitIndex()]; j=xgboost::predictor::GetNextNode<true,false>(t1[j],j,v,std::isnan(v),{});} sum+=t1[j].LeafValue(); std::printf("%d ",j);}
std::printf("%.9g\n",sum);}}
