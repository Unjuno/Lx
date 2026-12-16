// Host regression for the upstream binary missing-only split text format.
// The envelope below is a grammar fixture, not a new training receipt.
#include <fstream>
#include <iostream>
#include <iterator>
#include <string>
#include "serial_model_gate.hpp"

std::string model(std::string threshold, int flag, std::string objective="binary sigmoid:1",
                  std::string values="-2 2") {
  const std::string tree="Tree=0\nnum_leaves=2\nnum_cat=0\nsplit_feature=0\nsplit_gain=8.88889\n"
      "threshold="+threshold+"\ndecision_type="+std::to_string(flag)+
      "\nleft_child=-1\nright_child=-2\nleaf_value="+values+
      "\nleaf_weight=1.25 1\nleaf_count=5 4\ninternal_value=0\ninternal_weight=2.25\n"
      "internal_count=9\nis_linear=0\nshrinkage=1\n\n\n";
  return "tree\nversion=v4\nnum_class=1\nnum_tree_per_iteration=1\nlabel_index=0\n"
      "max_feature_idx=0\nobjective="+objective+"\nfeature_names=Column_0\nfeature_infos=[-1:1]\n"
      "tree_sizes="+std::to_string(tree.size())+"\n\n"+tree+"end of trees\n";
}

int main(int argc,char** argv) {
  if (argc!=2) return 99;
  std::ifstream f(argv[1],std::ios::binary);
  const std::string legacy((std::istreambuf_iterator<char>(f)),{});
  lx_model_gate::Envelope e;
  if (!lx_model_gate::admit(legacy,&e) ||
      !lx_model_gate::admit(model("0.25",8),&e)) {
    std::cerr<<"legacy or ordinary binary grammar rejected\n"; return 1;
  }
  if (!lx_model_gate::admit(model("inf",8),&e)) {
    std::cerr<<"native missing-only +inf threshold rejected\n"; return 2;
  }
  for (const auto& denied : {
      model("inf",10),model("inf",0),model("inf",4),model("inf",9),
      model("-inf",8),model("INF",8),model("infinity",8),model("nan",8),
      model("1e999",8),model("inf",8,"regression"),model("inf",8,"binary sigmoid:2"),
      model("inf",8,"binary sigmoid:1","-2 inf"),model("inf",8)+"parser:\nrefused\n"}) {
    if (lx_model_gate::admit(denied,&e)) {
      std::cerr<<"unsupported positive infinity context or spelling accepted\n"; return 3;
    }
  }
  std::cout<<"legacy, finite binary and native binary missing-only grammar PASS; 13 refusals PASS\n";
}
