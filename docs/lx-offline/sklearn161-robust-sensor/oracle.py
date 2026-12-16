"""Independent exact order-statistic and interpolation oracle."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
import sys
FIXTURE=json.loads(Path(__file__).with_name("fixture.json").read_bytes())

def percentile(values,p):
    seq=sorted(map(F,values))
    i,r=divmod(F((len(seq)-1)*p,100),1)
    return seq[i] if r==0 else (1-r)*seq[i]+r*seq[i+1]

def audit(result):
    assert set(result)=={"medians","indicator_columns","imputed_holdout","variants"}
    train,test=FIXTURE["train"],FIXTURE["heldout"]
    tr_cols=list(zip(*train,strict=True))
    medians=[percentile([x for x in c if x is not None],50) for c in tr_cols]
    indicator_columns=[i for i,c in enumerate(tr_cols) if None in c]
    assert indicator_columns==[0,1]==result["indicator_columns"]
    assert medians==[11, F(31,2),7]
    errors=[]
    def compare(a,b):
        if type(b)==list:
            assert type(a)==list
            for x,y in zip(a,b,strict=True):
                compare(x,y)
        else:
            assert type(a) in (int,float) and math.isfinite(a)
            errors.append(abs(a-float(b)))
    def impute(rows):
        return [[m if x is None else F(x) for x,m in zip(r,medians,strict=True)] for r in rows]
    training=impute(train)
    held=impute(test)
    with_indicators=[row+[int(orig[c] is None) for c in indicator_columns] for row,orig in zip(held,test,strict=True)]
    compare(result["medians"],medians)
    compare(result["imputed_holdout"],with_indicators)
    assert set(result["variants"])=={"25","20"}
    for lo,hi in FIXTURE["ranges"]:
        got=result["variants"][str(lo)]
        assert set(got)=={"center","scale","held","recovered"}
        t=list(zip(*training,strict=True))
        center=[percentile(c,50) for c in t]
        scale=[percentile(c,hi)-percentile(c,lo) or 1 for c in t]
        assert scale[-1]==1 and center==medians
        expected=[[F(v-m,s) for v,m,s in zip(r,center,scale,strict=True)] for r in held]
        compare(got["center"],center)
        compare(got["scale"],scale)
        compare(got["held"],expected)
        compare(got["recovered"],held)
    assert max(errors)<=1e-11
    return dict(independent="fraction_linear_percentiles",train_rows=len(train),heldout_rows=len(test),
                indicator_columns=indicator_columns,cells_checked=len(errors),max_abs_error=max(errors))

if __name__=="__main__":
    print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
