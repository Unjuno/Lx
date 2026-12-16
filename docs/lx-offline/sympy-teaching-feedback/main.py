"""Fixed teaching plant, closed-loop transfer and causal step response."""
import hashlib,json,sys
from zipfile import ZipFile
import sympy as S
import mpmath
from sympy.physics.control import Feedback,TransferFunction
with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
dg=hashlib.sha256(raw).hexdigest()
def need(ok):
    if not ok:raise ValueError("invalid fixed feedback teaching input")
need(len(sys.argv)==2 and dg==sys.argv[1] and len(raw)<=512 and S.__version__=="1.14.0" and mpmath.__version__=="1.3.0")
m=json.loads(raw)
need(type(m) is dict and set(m)=={"schema","feedback_gains_rational"} and m["schema"]=="lx-sympy-feedback-v1")
g=m["feedback_gains_rational"]
need(type(g) is list and g==[[1,2],[1,1]] and all(type(z) is int for p in g for z in p))
s=S.Symbol("s");t=S.Symbol("t",positive=True)
plant=TransferFunction(2,(s+1)*(s+3),s)
rows=[]
for n,d in g:
    sensor=TransferFunction(S.Rational(n,d),1,s)
    closed=Feedback(plant,sensor,sign=-1).doit(cancel=True)
    h=S.cancel(closed.to_expr())
    N,D=map(lambda e:S.Poly(e,s),S.fraction(h))
    scale=D.LC(); D=S.Poly(D.as_expr()/scale,s); N=S.Poly(N.as_expr()/scale,s)
    poles=S.roots(D,s)
    roots=sorted([[str(S.re(p)),str(S.im(p)),int(mult)] for p,mult in poles.items()])
    response=S.inverse_laplace_transform(h/s,s,t,noconds=True)
    dc=S.cancel(h).subs(s,0)
    deriv=[str(S.simplify(response.diff(t,k).subs(t,0))) for k in range(5)]
    a,b,c=D.all_coeffs()
    residual=S.simplify(a*response.diff(t,2)+b*response.diff(t)+c*response-2)
    # Stable repeated or conjugate poles; extract the exact reduced transient.
    trans=S.simplify((response-dc)*S.exp(2*t))
    k=c-4
    transient_residual=S.simplify(trans.diff(t,2)+k*trans)
    rows.append(dict(feedback=[n,d],numerator=list(map(str,N.all_coeffs())),denominator=list(map(str,D.all_coeffs())),
          poles=roots,dc=str(dc),initial_derivatives=deriv,
          transient_coefficients=[str(S.simplify(trans.subs(t,0))),str(S.simplify(trans.diff(t).subs(t,0)))],
          ode_residual=str(residual),transient_ode_residual=str(transient_residual)))
print(json.dumps(dict(schema="lx-sympy-feedback-result-v1",sympy=S.__version__,mpmath=mpmath.__version__,model_sha256=dg,rows=rows),
                 separators=(",",":"),allow_nan=False))
