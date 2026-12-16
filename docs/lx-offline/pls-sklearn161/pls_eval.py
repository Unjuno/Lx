import numpy as np
def evaluate(cls,d):
    x,y,h=(np.asarray(d[k],dtype=float) for k in ("train","y","hold"))
    m=cls(n_components=1,scale=False).fit(x,y)
    w=m.x_weights_[:,0]
    p=m.x_rotations_[:,0]
    refused=[]
    for v in (h[:,:2],np.array([[10,np.nan,5]])):
        try: m.predict(v)
        except ValueError: refused.append(True)
        else: refused.append(False)
    return dict(pred=m.predict(h).tolist(),coef=m.coef_.tolist(),intercept=m.intercept_.tolist(),
                direction=np.outer(w,w).tolist(),rotation=np.outer(p,p).tolist(),
                projected_distances=np.square(m.transform(h)).ravel().tolist(),refused=refused)
