"""Evaluate held-out scores in input and reversed row order, plus reversed scores."""
import numpy as np

def observe(fns,m):
    ap,auc,pr,roc=fns
    y,s,w=(m[k] for k in ("truth","scores","weights"))
    out=[]
    for k in ("original","reversed_order","reversed_scores"):
        if k=="original":
            a,b,c=y,s,w
        elif k=="reversed_order":
            a,b,c=y[::-1],s[::-1],w[::-1]
        else:
            a,b,c=y,[-q for q in s],w
        px,rx,thp=pr(a,b,sample_weight=c,drop_intermediate=False)
        fpr,tpr,thr=roc(a,b,sample_weight=c,drop_intermediate=False)
        assert np.isposinf(thr[0])
        out.append(dict(kind=k,ap=float(ap(a,b,sample_weight=c)),
             auc=float(auc(a,b,sample_weight=c)),pauc=float(auc(a,b,sample_weight=c,max_fpr=m["max_fpr"])),
             precision=px.tolist(),recall=rx.tolist(),pr_thresholds=thp.tolist(),
             fpr=fpr.tolist(),tpr=tpr.tolist(),roc_thresholds=[None]+thr[1:].tolist()))
    return out
