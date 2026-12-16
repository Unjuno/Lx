"""Independent rational feedback algebra and step-response identities."""
from fractions import Fraction as R
from pathlib import Path
import hashlib,json,sys
raw=Path("model.json").read_bytes();m=json.loads(raw)
refs=[]
for n,d in m["feedback_gains_rational"]:
    # G(s)=2/(s²+4s+3), H constant: closed G/(1+GH).
    k=2*R(n,d)-1
    a=4;b=4+k
    dc=2/b
    # y=dc+exp(-2t)z. Then y''+4y'+by-2=exp(-2t)(z''+kz).
    # z(0)=-dc and z'(0)=-2dc force (0,0) right initial conditions.
    transient=[-dc,-2*dc]
    assert dc*b==2 and dc+transient[0]==0 and transient[1]-2*transient[0]==0
    poles=[["-2","0",2]] if k==0 else [["-2","-1",1],["-2","1",1]]
    assert k in (0,1)
    y=[0,0,2]
    for _ in range(2):y.append(-a*y[-1]-b*y[-2])
    ref=dict(feedback=[n,d],numerator=["2"],denominator=["1","4",str(b)],poles=poles,dc=str(dc),
             initial_derivatives=list(map(str,y)),transient_coefficients=list(map(str,transient)),ode_residual="0",transient_ode_residual="0")
    refs.append(ref)
assert [x["denominator"] for x in refs]==[["1","4","4"],["1","4","5"]]
assert [x["transient_coefficients"] for x in refs]==[["-1/2","-1"],["-2/5","-4/5"]]
if len(sys.argv)>1:
    q=json.loads(Path(sys.argv[1]).read_bytes())
    assert q["schema"]=="lx-sympy-feedback-result-v1" and q["sympy"]=="1.14.0" and q["mpmath"]=="1.3.0"
    assert q["model_sha256"]==hashlib.sha256(raw).hexdigest()
    assert q["rows"]==refs,(q["rows"],refs)
print(json.dumps(refs))
