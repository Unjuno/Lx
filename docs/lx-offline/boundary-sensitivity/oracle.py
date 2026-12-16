from decimal import Decimal as D, localcontext
import json

# k>0, t >=0: conductance of a bounded saturating response.
# d[A(1-exp(-kt))]/dt = Ak exp(-kt). Evaluate independently of finite differences.
CASES=[
 ("lower-bound-right","exp-response","8","0.5","0",1),
 ("interior-centered","exp-response","8","0.5","2",0),
 ("upper-bound-left","exp-response","8","0.5","4",-1),
 ("stiff-decay-centered","exp-response","2","7","0.25",0),
 ("zero-response-right","exp-response","0","0.5","0",1),
 ("lower-bound-positive","log-response","3","2","0",1),
 ("interior-log-centered","log-response","3","2","1.25",0),
]
def expected():
 with localcontext() as c:
  c.prec=80
  return {i:str(D(a)*D(k)*(-D(k)*D(t)).exp() if kind=="exp-response" else D(a)*D(k)/(1+D(k)*D(t))) for i,kind,a,k,t,_ in CASES}
if __name__=="__main__":
 print(json.dumps(expected(),sort_keys=True,separators=(",",":")))
