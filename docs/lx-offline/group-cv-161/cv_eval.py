"""Fit upstream GaussianNB independently within every training fold."""
import numpy as np


def compare(Splits, GaussianNB, data):
    x=np.asarray(data["rows"],dtype=np.float64)
    y=np.asarray(data["labels"],dtype=np.int64)
    g=np.asarray(data["groups"],dtype=np.int64)
    n=data["folds"]
    out={}
    for name,splits in (("row",Splits.KFold(n_splits=n).split(x,y)),
                        ("group",Splits.GroupKFold(n_splits=n).split(x,y,g))):
        folds=[]
        for tr,te in splits:
            clf=GaussianNB(var_smoothing=data["var_smoothing"]).fit(x[tr],y[tr])
            assert np.array_equal(clf.classes_,[0,1])
            folds.append(dict(test=te.tolist(),label=clf.predict(x[te]).tolist(),
                              probability=clf.predict_proba(x[te])[:,1].tolist()))
        out[name]=folds
    return out
