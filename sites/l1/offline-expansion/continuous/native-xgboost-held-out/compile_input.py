import json,sys
from pathlib import Path
import math,struct
def pairs(xs):
 d=dict(xs)
 if len(d)!=len(xs): raise ValueError("duplicate JSON key")
 return d
def require(ok):
 if not ok: raise ValueError("outside restricted numeric-tree schema")
def number(v):
 require(type(v) in (int,float) and math.isfinite(v))
 f=struct.unpack("<f",struct.pack("<f",v))[0]
 require(math.isfinite(f))
 return f
def validate(b):
 require(len(b)<=262144)
 d=json.loads(b,object_pairs_hook=pairs)
 require(set(d) in ({"kind","model","rows"},{"kind","model","rows","reference"}) and d["kind"]=="xgb")
 model=d["model"]
 require(model["version"]==[3,0,2])
 m=model["learner"]; p=m["learner_model_param"]; g=m["gradient_booster"]
 f=int(p["num_feature"])
 require(1<=f<=16 and p["num_target"]=="1" and p["num_class"]=="0")
 require(m["objective"]["name"]=="reg:squarederror" and g["name"]=="gbtree")
 g=g["model"]; t=g["trees"]; n=len(t)
 require(1<=n<=32 and g["gbtree_model_param"]["num_parallel_tree"]=="1" and g["gbtree_model_param"]["num_trees"]==str(n))
 require(g["iteration_indptr"]==list(range(n+1)) and g["tree_info"]==[0]*n)
 base=number(float(p["base_score"]))
 # Bound accumulated absolute values, even on adversarial valid models.
 bound=abs(base)
 for j,a in enumerate(t):
  l,r,s,k,q=(a[x] for x in ("left_children","right_children","split_conditions","split_indices","default_left"))
  u=len(l); require(1<=u<=255 and all(type(x) is list and len(x)==u for x in (r,s,k,q,a["split_type"])))
  require(a["id"]==j and a["tree_param"]["num_deleted"]=="0" and a["tree_param"]["num_nodes"]==str(u))
  require(all(not a[x] for x in ("categories","categories_nodes","categories_segments","categories_sizes")) and a["split_type"]==[0]*u)
  seen=set(); stack=[0]; maxleaf=0
  while stack:
   i=stack.pop()
   require(i not in seen); seen.add(i)
   require(type(l[i]) is int and type(r[i]) is int)
   val=number(s[i])
   if l[i]==-1:
    require(r[i]==-1); maxleaf=max(maxleaf,abs(val))
   else:
    require(i<l[i]<r[i]<u and r[i]==l[i]+1 and type(k[i]) is int and 0<=k[i]<f)
    require(type(q[i]) is int and q[i] in (0,1)); stack.extend((l[i],r[i]))
  require(len(seen)==u)
  bound+=maxleaf
 require(bound<3e38)
 rows=d["rows"]; require(type(rows) is list and 1<=len(rows)<=64)
 for row in rows:
  require(type(row) is list and len(row)==f)
  for x in row:
   if x is not None: number(x)
 return d,m,t,f
d,m,trees,f=validate(Path(sys.argv[1]).read_bytes())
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
print(f"float q[][{f}]="+"{"+",".join("{"+",".join("NAN" if v is None else float(v).hex()+"f" for v in row)+"}" for row in d["rows"])+"};")
print("for(auto &row:q){ float sum="+float(m["learner_model_param"]["base_score"]).hex()+"f;")
for k in range(len(trees)):
 print(f'{{int j=0; while(!t{k}[j].IsLeaf()){{auto v=row[t{k}[j].SplitIndex()]; j=xgboost::predictor::GetNextNode<true,false>(t{k}[j],j,v,std::isnan(v),{{}});}} sum+=t{k}[j].LeafValue(); std::printf("%d ",j);}}')
print('std::printf("%.9g\\n",sum);}}')

