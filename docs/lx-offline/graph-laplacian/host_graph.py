from pathlib import Path
import json,scipy
from oracle_graph import verify
scipy.__path__.insert(0,str(Path("ghost/scipy").resolve()))
from scipy.sparse.csgraph import compare_forms
from scipy.sparse.csgraph._laplacian import laplacian

D=[[7,2,0,0],[0,6,3,0],[1,0,8,0],[0,0,0,11]]
P=[[1,0],[3,2],[0,4],[5,-1]]
def run(a,x,n,o,s):
    return compare_forms(a,x,normalize=n,out_degree=o,symmetrize=s)
cases={"directed-in":(D,P,False,False,False),"directed-out":(D,P,False,True,False),
       "symmetrized":(D,P,False,False,True),"normalized":(D,P,True,True,True),
       "directed-normalized":([[8,2,0],[0,9,0],[0,1,4]],P[:3],True,True,False),
       "loops-only":([[5,0],[0,8]],P[:2],True,False,False),
       "one-vertex":([[5]],P[:1],False,False,False)}
out={k:verify(*v,run(*v)) for k,v in cases.items()}
stripped=[[w if i!=j else 0 for j,w in enumerate(row)] for i,row in enumerate(D)]
assert all((a==b).all() for a,b in zip(run(D,P,False,False,True),run(stripped,P,False,False,True),strict=True))
rejected=0
for args in [([[0,1]],P,False,False,False),([[0,-1],[1,0]],P[:2],False,False,False),
             ([[0,float('nan')],[1,0]],P[:2],False,False,False),
             (D,P[:2],False,False,False),(D,P,1,False,False)]:
    try:run(*args)
    except ValueError:rejected+=1
assert rejected==5
print(json.dumps(dict(host=scipy.__version__,function=laplacian.__module__,cases=out,refusals=rejected,
                      loop_invariant=True,guest_instances=0)))
