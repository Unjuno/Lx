#include <xgboost/json.h>
#include <xgboost/tree_model.h>
#include "predictor/predict_fn.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <string>
#include <vector>
using namespace xgboost;
int main() {
  char buf[8193];
  FILE* f=std::fopen("/work/heldout.json","rb");
  if (!f) return 2;
  size_t n=std::fread(buf,1,sizeof buf,f);
  bool ok=!std::ferror(f) && std::feof(f); std::fclose(f);
  if (!ok || !n || n>8192) return 3;
  auto input=Json::Load(StringView{buf,n});
  auto const& learner=input["model"]["learner"];
  auto const& trees=get<Array const>(learner["gradient_booster"]["model"]["trees"]);
  auto const& base=get<String const>(learner["learner_model_param"]["base_score"]);
  auto const& rows=get<Array const>(input["rows"]);
  if(trees.size()!=5 || rows.size()!=5) return 4;
  std::vector<RegTree> model(trees.size());
  for(size_t i=0;i<model.size();++i) model[i].LoadModel(trees[i]);
  for(auto const& row:rows) {
    auto const& values=get<Array const>(row);
    if(values.size()!=1) return 5;
    auto const& x=values[0];
    float v=IsA<Null>(x)?std::numeric_limits<float>::quiet_NaN():get<Number const>(x);
    float sum=std::strtof(base.c_str(),nullptr);
    for(auto const& tree:model) {
      int k=0;
      size_t steps=0;
      while(!tree[k].IsLeaf()){
        if (++steps>255 || tree[k].SplitIndex()!=0) return 6;
        k=predictor::GetNextNode<true,false>(tree[k],k,v,std::isnan(v),{});
        if(k<0 || k>=tree.NumNodes()) return 7;
      }
      sum+=tree[k].LeafValue();
    }
    if(!std::isfinite(sum)) return 8;
    std::printf("%.9g\n",sum);
  }
}

