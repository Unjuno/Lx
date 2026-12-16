"""Verify immutable canary receipt via midrank Mann-Whitney AUC; no live run."""
from fractions import Fraction as F
from itertools import groupby
from pathlib import Path
import hashlib,json,sys
from shift_auc_oracle import COHORTS,reference
def auc_rank_sum(scores,labels):
    data=sorted(zip(scores,labels,strict=True)); npos=sum(labels); p=0; rs=F(0)
    assert 0<npos<len(labels)
    for _,group in groupby(data,key=lambda row:row[0]):
        rows=list(group); k=len(rows)
        rs+=sum(y for _,y in rows)*F(2*p+k+1,2); p+=k
    return (rs-F(npos*(npos+1),2))/(npos*(len(labels)-npos))
raw=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest()=="62767fe55b60b6d1683bd8ad012a5233f9715d2b8ee64241ad5c253ae8654356"
t=json.loads(raw)
assert t["exit_code"]==0 and t["stderr"]=="" and t["termination"] is None and 0<t["fuel_used"]<=100_000_000
z=json.loads(t["stdout"]); n=z["n_stable"]; m=z["n_shifted"]
assert (n,m,len(z["scores"]))==(12,4,16)
assert auc_rank_sum([0,0],[0,1])==F(1,2)
a,b=[[y for _,y in rows] for rows in COHORTS.values()]; scores=z["scores"]
assert all(0<=p<=1 for p in scores)
result=dict(stable=auc_rank_sum(scores[:n],a),shifted=auc_rank_sum(scores[n:],b),pooled=auc_rank_sum(scores,a+b))
assert result==reference()=={k:F(v) for k,v in z["auc"].items()}
assert z["pooled_gate"] is (result["pooled"]>=F(7,10))
assert z["cohort_gate"] is (min(result["stable"],result["shifted"])>=F(13,20))
assert z["model_sha256"]=="62ee56720adba31195de4c71cb8d157a557d636935f6d9430757bfd006bdd2aa"
print({k:str(v) for k,v in result.items()})
