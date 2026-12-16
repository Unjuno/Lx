"""Read-only independent first-stump scores from bounded LightGBM text."""
import math

def stump(text, x):
    if len(text)>65536 or not text.startswith("tree\nversion=v4\n") or text.count("\nTree=")!=1:
        raise ValueError("not the bounded fixture model")
    first,tree=text.split("\nTree=0\n")
    if "\nobjective=lambdarank\n" not in first+"\n":
        raise ValueError("wrong expected objective")
    tree=tree.split("\n\n",1)[0]
    fields={}
    for line in tree.splitlines():
        k,v=line.split("=",1)
        if k in fields:
            raise ValueError("duplicated model field")
        fields[k]=v
    if [fields[k] for k in ("num_leaves","split_feature","left_child","right_child")]!=["2","0","-1","-2"]:
        raise ValueError("expected one numeric stump")
    if fields["decision_type"] not in ("0","2"):
        raise ValueError("unexpected split kind")
    threshold=float(fields["threshold"]); left,right=map(float,fields["leaf_value"].split())
    if not (math.isfinite(threshold) and 0<=threshold<1 and math.isfinite(left) and math.isfinite(right)):
        raise ValueError("invalid stump")
    return left if x<=threshold else right
