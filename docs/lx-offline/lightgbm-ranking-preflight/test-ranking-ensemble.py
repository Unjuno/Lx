"""No native calls: test independent parser using one real saved tree and synthetic copies."""
from pathlib import Path
import sys, math, json
import ranking_table as t
from ranking_ensemble_oracle import parse,score
from ranking_ensemble_fixture import fit_table,assess
p=Path(sys.argv[1]); s=p.read_bytes(); m=parse(s)
h,tail=s.split(b"\n\n",1); tree=tail.removesuffix(b"end of trees\n")
assert len(tree)==359 and len(m[1])==1
# Test additive traversal with synthetic copies, not evidence that LightGBM learned them.
bs=[tree.replace(b"Tree=0",f"Tree={j}".encode(),1) for j in range(4)]
syn=h.replace(b"tree_sizes=359",b"tree_sizes=359 359 359 359")+b"\n\n"+b"".join(bs)+b"end of trees\n"
m4=parse(syn); x=[[0.0],[1.0]]
one,l1=score(m,x);four,l4=score(m4,x)
assert l1==[[0],[1]] and l4==[[0]*4,[1]*4]
assert four==[v*4 for v in one]
for bad in (syn[:-1], syn.replace(b"left_child=-1",b"left_child=0 ",1), syn.replace(b"right_child=-2",b"right_child=-1",1),
            syn.replace(b"decision_type=2",b"decision_type=8",1), syn.replace(b"tree_sizes=359",b"tree_sizes=358",1)):
    try:parse(bad)
    except ValueError:pass
    else:raise AssertionError("bad independent tree format accepted")
b=fit_table();cols,train,held=t.work(b)
assert cols==["x_factor","y_factor"] and train[2]==[4]*8 and held[2]==[4]*3
order=[float(grade) for grade in held[1]]
assert assess(held,order,[[i%4] for i in range(len(order))],1)["mean_ndcg"]==1
print(json.dumps(dict(host_only=True,models_trained=0,malformed_rejects=5,table_sha256=t.sha(b),table_bytes=len(b),train_rows=len(train[0]),held_rows=len(held[0]),synthetic_additive_leaf_traversal=True),sort_keys=True))
