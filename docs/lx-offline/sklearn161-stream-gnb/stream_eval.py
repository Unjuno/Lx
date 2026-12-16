"""One-pass weighted partial_fit; retain only bounded batches per fresh estimator."""
import json
import numpy as np

def evaluate(GaussianNB, data, open_rows):
    output=[]
    for plan in data["splits"]:
        model=GaussianNB(var_smoothing=0.0)
        counts=[]
        with open_rows() as source:
            for block in plan:
                assert 1<=block<=5
                rows=[]
                for i in range(block):
                    line=source.readline(128)
                    if not line.endswith(b"\n"):
                        raise ValueError("short or oversized stream")
                    rows.append(json.loads(line))
                y,x0,x1,w=zip(*rows,strict=True)
                kw={"classes":data["classes"]} if not counts else {}
                model.partial_fit(np.column_stack((x0,x1)),y,sample_weight=w,**kw)
                counts.append(model.class_count_.tolist())
                del rows,y,x0,x1,w
            if source.read(1):
                raise ValueError("excess stream")
        test=np.asarray(data["heldout"],dtype=np.float64)
        output.append(dict(classes=model.classes_.tolist(),updates=counts,prior=model.class_prior_.tolist(),
            mean=model.theta_.tolist(),variance=model.var_.tolist(),
            labels=model.predict(test).tolist(),posteriors=model.predict_proba(test).tolist()))
    return output
