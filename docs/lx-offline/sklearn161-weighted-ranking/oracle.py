"""Independent exact tie-aware weighted rank evaluation."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
import sys
FIXTURE=json.loads(Path(__file__).with_name("fixture.json").read_bytes())

def audit(output):
    f=FIXTURE
    rows=[(y,F(str(s)),w) for y,s,w in zip(f["truth"],f["scores"],f["weights"],strict=True) if w]
    pos=sum(w for y,s,w in rows if y)
    neg=sum(w for y,s,w in rows if not y)
    assert (pos,neg)==(6,12) and len(rows)==11
    err=[]
    results={}
    def same(a,b):
        if type(b)==list:
            assert type(a)==list
            for x,y in zip(a,b,strict=True):
                same(x,y)
        elif b is None:
            assert a is None
        else:
            assert type(a) in (int,float) and math.isfinite(a)
            err.append(abs(a-float(b)))
    for got,k in zip(output,("original","reversed_order","reversed_scores"),strict=True):
        assert got["kind"]==k
        assert set(got)=={"kind","ap","auc","pauc","precision","recall","pr_thresholds",
                          "fpr","tpr","roc_thresholds"}
        data=rows if k!="reversed_scores" else [(y,-s,w) for y,s,w in rows]
        thresholds=sorted({s for _,s,_ in data},reverse=True)
        assert len(thresholds)<len(data)
        direct=F(sum(a*b*(2 if s>t else (1 if s==t else 0))
                 for yp,s,a in data if yp for yn,t,b in data if not yn),2*pos*neg)
        fpr,tpr=[F(0)],[F(0)]
        prec,rec=[],[]
        ap=F(0)
        for q in thresholds:
            p=sum(w for y,s,w in data if y and s>=q)
            n=sum(w for y,s,w in data if not y and s>=q)
            r=F(p,pos)
            z=F(p,p+n)
            ap+=(r-tpr[-1])*z
            prec.append(z);rec.append(r)
            fpr.append(F(n,neg));tpr.append(r)
        cap=F(str(f["max_fpr"]))
        area=F(0)
        for x,u,y,v in zip(fpr[:-1],tpr[:-1],fpr[1:],tpr[1:],strict=True):
            if y==x or x>=cap:
                continue
            bound=min(y,cap)
            rend=u+(v-u)*(bound-x)/(y-x)
            area+=(bound-x)*(u+rend)/2
        min_area=cap**2/2
        standardized=(1+(area-min_area)/(cap-min_area))/2
        expected=dict(ap=ap,auc=direct,pauc=standardized,precision=prec[::-1]+[1],recall=rec[::-1]+[0],
                      pr_thresholds=thresholds[::-1],fpr=fpr,tpr=tpr,roc_thresholds=[None]+thresholds)
        for name,value in expected.items():
            same(got[name],value)
        results[k]=dict(auc=str(direct),ap=str(ap),pauc=str(standardized))
    assert output[0]["ap"]==output[1]["ap"] and output[0]["auc"]==output[1]["auc"]
    assert abs(output[0]["auc"]+output[2]["auc"]-1.0)<=1e-15
    assert max(err)<=1e-12
    return dict(independent="pairwise_tie_auc_and_exact_threshold_blocks",active_records=len(rows),
                positive_weight=pos,negative_weight=neg,scalar_checks=len(err),max_abs_error=max(err),scores=results)
if __name__=="__main__":
    print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
