import numpy as np
from scipy.sparse import csr_matrix
def evaluate(cls,d):
    x,h,w=[np.asarray(d[k],dtype=float) for k in ("x","hold","w")]
    y=np.array(d["y"])
    runs=[]
    for as_csr in (False,True):
        for norm in (False,True):
            a,b=(csr_matrix(x),csr_matrix(h)) if as_csr else (x,h)
            m=cls(alpha=np.array(d["alpha"],dtype=float),norm=norm).fit(a,y,sample_weight=w)
            runs.append(dict(counts=m.feature_count_.tolist(),class_mass=m.class_count_.tolist(),
                             coef=m.feature_log_prob_.tolist(),p=m.predict_proba(b).tolist(),label=m.predict(b).tolist()))
    bad=x.copy();bad[0,0]=-1
    refused=[]
    for operation in (lambda: cls().fit(csr_matrix(bad),y),lambda: m.predict(h[:,:3])):
        try: operation()
        except ValueError: refused.append(True)
        else: refused.append(False)
    return dict(runs=runs,refused=refused)
