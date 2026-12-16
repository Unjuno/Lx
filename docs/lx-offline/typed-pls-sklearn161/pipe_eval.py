import json
from copy import deepcopy
from typed_job import decode,fit_predict

def evaluate(imp,pls,raw):
    d=decode(raw)
    baseline=fit_predict(imp,pls,d)
    perturb=deepcopy(d)
    perturb["hold"]=[[1e6 for x in d["features"]]]
    same=fit_predict(imp,pls,perturb)
    unchanged=all(baseline[k]==same[k] for k in
                  ("medians","completed_train","coefficients","intercept"))
    bad=[b'{"schema":"lx-impute-pls/1","schema":"duplicate"}']
    for kind in ("bool","missing-column","target-null","width","constant"):
        q=deepcopy(d)
        if kind=="bool": q["hold"][0][0]=True
        elif kind=="missing-column":
            for r in q["train"]: r[0]=None
        elif kind=="target-null": q["y"][0][0]=None
        elif kind=="width": q["hold"][0].pop()
        else: q["y"]=[q["y"][0] for _ in q["y"]]
        bad.append(json.dumps(q).encode())
    refused=[]
    for b in bad:
        try: decode(b)
        except ValueError: refused.append(True)
        else: refused.append(False)
    return dict(**baseline,unaffected_training=unchanged,refused=refused)
