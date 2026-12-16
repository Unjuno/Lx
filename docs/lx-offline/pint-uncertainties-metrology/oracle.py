"""Exact rational model for mixed-unit covariance. No Pint/uncertainties."""
from fractions import Fraction as F
from hashlib import sha256
import json,sys
from pathlib import Path

UM={"um":1,"mm":1000,"cm":10000,"in":25400}

def verify(raw,actual):
    q=json.loads(raw); rows=q['observations']; groups=q["systematics_um"];n=len(rows)
    nom=[F(r["value"]*UM[r["unit"]]) for r in rows]
    independent=[F(r["sigma"]*UM[r["unit"]]) for r in rows]
    # Error columns are one independent term per observation, followed by named shared terms.
    all_errors=[]
    for j,r in enumerate(rows):
        all_errors.append([*[(independent[i] if j==i else F(0)) for i in range(n)],
                           *[(F(amplitude) if key==r["group"] else F(0)) for key,amplitude in groups.items()]])
    contrast=[x-y for x,y in zip(all_errors[0],all_errors[1])]
    mean=[sum(p,F(0))/n for p in zip(*all_errors)]
    v=all_errors+[contrast,mean]
    x=nom+[nom[0]-nom[1],sum(nom,F(0))/n]
    C=[[sum((a*b for a,b in zip(i,j)),F(0)) for j in v] for i in v]
    def exact(q):
        assert q.denominator==1
        return q.numerator
    expected=dict(input_sha256=sha256(raw).hexdigest(),unit="micrometer",
                  labels=[r["id"] for r in rows]+["contrast_first_minus_second","mean"],observation_count=n,
                  nominal_scale=n,covariance_scale=n*n,nominal=[exact(m*n) for m in x],
                  covariance=[[exact(t*n*n) for t in row] for row in C],independent_sigma_um=list(map(exact,independent)))
    assert actual==expected
    assert all(type(t)is int for row in actual["covariance"] for t in row) and all(type(v)is int for v in actual["nominal"])
    return dict(exact_nominal=len(x),exact_covariance_entries=len(x)**2,
                nominal_um=[str(v) for v in x],contrast_variance_um2=str(C[n][n]),mean_variance_um2=str(C[-1][-1]),
                first_two_cross_covariance_um2=str(C[0][1]),scale=n*n)

if __name__=="__main__":
    print(json.dumps(verify(Path("metrology.json").read_bytes(),json.load(sys.stdin)),sort_keys=True))
