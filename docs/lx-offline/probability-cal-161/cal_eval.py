"""Disjoint-fit 4-bin calibration recipe using genuine sklearn observations."""
import numpy as np


def compare(estimator, curve, brier, data):
    train,calibration,test=(np.asarray(data[k],dtype=np.float64)
                            for k in ("train","calibration","test"))
    patients=[set(s[:,0].tolist()) for s in (train,calibration,test)]
    if any(len(ids)!=len(s) for ids,s in zip(patients,(train,calibration,test))) or any(
            patients[i]&patients[j] for i in range(3) for j in range(i)):
        raise ValueError("observation splits overlap")
    model=estimator(var_smoothing=data["var_smoothing"]).fit(train[:,1:2],train[:,2])
    assert np.array_equal(model.classes_,[0,1])
    p_cal=model.predict_proba(calibration[:,1:2])[:,1]
    raw=model.predict_proba(test[:,1:2])[:,1]
    n=data["n_bins"]
    bounds=np.linspace(0,1,n+1)[1:-1]
    bins=np.searchsorted(bounds,p_cal)
    mass=np.bincount(bins,minlength=n)
    hits=np.bincount(bins,weights=calibration[:,2],minlength=n)
    # Beta(1,1) posterior mean, including a neutral 1/2 for an empty bin.
    estimated=(hits+1)/(mass+2)
    adjusted=estimated[np.searchsorted(bounds,raw)]
    base=np.full(len(test),calibration[:,2].mean())
    def observed(pred):
        y=test[:,2]
        actual,forecast=curve(y,pred,n_bins=n,strategy="uniform")
        return dict(brier=float(brier(y,y_proba=pred)),
                    reliability=[actual.tolist(),forecast.tolist()])
    a,b=curve(data["boundary_y"],data["boundary_p"],n_bins=n,strategy="uniform")
    return dict(calibration_total=mass.tolist(),calibration_positive=hits.astype(int).tolist(),
                bin_rate=estimated.tolist(),test_raw=raw.tolist(),test_adjusted=adjusted.tolist(),
                prevalence=float(base[0]),raw=observed(raw),adjusted=observed(adjusted),
                baseline=observed(base),boundary=[a.tolist(),b.tolist()])
