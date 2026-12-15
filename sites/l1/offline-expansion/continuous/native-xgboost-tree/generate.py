import hashlib,json,sys
from pathlib import Path
b=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(b).hexdigest()=="bbc99e55e7508e4e50a668f96e8e0b5e73ed20cfe4fde822cd3d4e0a6c18d18c"
d=json.loads(b); m=d["model"]["learner"]; trees=m["gradient_booster"]["model"]["trees"]
assert m["objective"]["name"]=="reg:squarederror"
assert m["gradient_booster"]["model"]["tree_info"]==[0]*len(trees)
print('#include "predictor/predict_fn.h"\n#include <cmath>\n#include <cstdio>')
print("using Node=xgboost::RegTree::Node;")
print("int main(){")
for k,t in enumerate(trees):
 n=len(t["left_children"]); assert not any(t["split_type"])
 print(f"Node t{k}[{n}];")
 for i in range(n):
  l,r=t["left_children"][i],t["right_children"][i]
  c=float(t["split_conditions"][i]).hex()+"f"
  if l==-1:
   assert r==-1
   print(f"t{k}[{i}].SetLeaf({c});")
  else:
   assert i<l<n and r==l+1 and r<n and t["split_indices"][i] in (0,1)
   print(f't{k}[{i}].SetSplit({t["split_indices"][i]}, {c}, {int(t["default_left"][i])}); t{k}[{i}].SetLeftChild({l}); t{k}[{i}].SetRightChild({r});')
print("float q[][2]={"+",".join("{"+",".join("NAN" if v is None else float(v).hex()+"f" for v in row)+"}" for row in d["rows"])+"};")
print("for(auto &row:q){ float sum="+float(m["learner_model_param"]["base_score"]).hex()+"f;")
for k in range(len(trees)):
 print(f'{{int j=0; while(!t{k}[j].IsLeaf()){{auto v=row[t{k}[j].SplitIndex()]; j=xgboost::predictor::GetNextNode<true,false>(t{k}[j],j,v,std::isnan(v),{{}});}} sum+=t{k}[j].LeafValue(); std::printf("%d ",j);}}')
print('std::printf("%.9g\\n",sum);}}')

