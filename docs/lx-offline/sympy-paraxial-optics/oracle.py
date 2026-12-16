"""Independent Fraction ray and complex Möbius ABCD oracle."""
from fractions import Fraction as R
import hashlib,json,sys
from pathlib import Path
raw=Path("model.json").read_bytes();m=json.loads(raw)
ray=[R(v,1000) for v in m["ray_milli"]];q=[R(v,1000) for v in m["q_milli_m"]]
def mobius(A,B,C,D,q):
    x,y=q
    nr,ni=A*x+B,A*y
    dr,di=C*x+D,C*y
    scale=dr**2+di**2
    return [(nr*dr+ni*di)/scale,(ni*dr-nr*di)/scale],scale
def multiply(A,B,C,D,v):return [A*v[0]+B*v[1],C*v[0]+D*v[1]]
rows=[]
for entry in m["layouts_milli_m"]:
    a,f,b=[R(v,1000) for v in entry]
    A,B,C,D=1-b/f,a+b-a*b/f,-1/f,1-a/f
    assert A*D-B*C==1
    r=multiply(A,B,C,D,ray);p,scale=mobius(A,B,C,D,q)
    assert p[1]==q[1]/scale
    back_r=multiply(D,-B,-C,A,r);back_q,_=mobius(D,-B,-C,A,p)
    assert back_r==ray and back_q==q
    rows.append(dict(layout_milli_m=entry,ABCD=[[str(A),str(B)],[str(C),str(D)]],determinant="1",ray=list(map(str,r)),
                    beam_q=list(map(str,p)),reconstructed_ray=list(map(str,back_r)),reconstructed_q=list(map(str,back_q))))
assert rows[0]["ABCD"]==[["-1/5","13/50"],["-4","1/5"]]
assert rows[0]["beam_q"]==["27/40","5/8"] and rows[0]["ray"]==["11/1000","-3/100"]
assert rows[1]["ABCD"]==[["-1","0"],["-10","-1"]]
assert rows[1]["beam_q"]==["1/50","1/25"]
if len(sys.argv)>1:
    out=json.loads(Path(sys.argv[1]).read_bytes())
    assert out["schema"]=="lx-sympy-paraxial-optics-result-v1" and out["sympy"]=="1.14.0" and out["mpmath"]=="1.3.0"
    assert out["model_sha256"]==hashlib.sha256(raw).hexdigest()
    assert out["rows"]==rows
print(json.dumps(rows))
