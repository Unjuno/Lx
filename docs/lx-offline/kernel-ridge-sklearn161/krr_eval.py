import numpy as np

def evaluate(estimator, kernel, d):
    x,y,w,h=(np.asarray(d[k],dtype=float) for k in ("train","y","w","hold"))
    k=kernel(x,degree=2,gamma=1.0,coef0=1.0)
    z=kernel(h,x,degree=2,gamma=1.0,coef0=1.0)
    fits=[]
    for alphas in d["alphas"]:
        model=estimator(alpha=np.asarray(alphas,dtype=float),kernel="precomputed").fit(k,y,sample_weight=w)
        fits.append({"coef":model.dual_coef_.tolist(),"hold":model.predict(z).tolist(),
                     "train":model.predict(k).tolist()})
    return {"gram":k.tolist(),"cross":z.tolist(),"fits":fits}
