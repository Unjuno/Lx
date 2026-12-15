"""Fixed Gaussian demonstration, not an scipy.ndimage/numdifftools replacement."""
import json, sys
import numpy as np

def gaussian_sigma1_reflect_f64(x):
    x=np.asarray(x,dtype=np.float64)
    if x.ndim!=1 or not 1<=x.size<=4096 or not np.isfinite(x).all():
        raise ValueError("expected one bounded finite vector")
    # For sigma=1, order=0, truncate=4, the radius is 4. SciPy ndimage 'reflect'
    # duplicates the first/last pixel, i.e. NumPy 'symmetric', not NumPy 'reflect'.
    offsets=np.arange(-4,5,dtype=np.float64)
    weights=np.exp(-0.5*offsets**2)
    weights/=weights.sum()
    return np.convolve(np.pad(x,4,mode='symmetric'),weights,mode='valid')

def main():
    x=2.0
    half_step=0.5
    derivative=((x+half_step)**2-(x-half_step)**2)/(2*half_step)
    constant=gaussian_sigma1_reflect_f64(np.ones(5))
    edge=gaussian_sigma1_reflect_f64([1.0,0.0,0.0,0.0,0.0])
    assert abs(derivative-4.0)<1e-6 and np.allclose(constant,1.0)
    assert abs(float(edge.sum())-1.0)<1e-14 and edge[0]>0.6 and edge[-1]>0
    answer={"derivative":derivative,"constant":[round(float(v),12) for v in constant],
            "edge":[round(float(v),12) for v in edge]}
    sys.stdout.write(json.dumps(answer,sort_keys=True,separators=(',',':')))

if __name__=='__main__':
    main()
