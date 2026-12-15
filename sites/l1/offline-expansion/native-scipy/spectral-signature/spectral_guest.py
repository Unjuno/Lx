"""Fixed mounted 0.5 s synthetic vibration -> spectrum -> reference matching."""
import hashlib
import json
import struct
import numpy as np
import scipy
from scipy.fft import rfft, rfftfreq
import scipy.fft._duccfft.pyduccfft as ducc
from scipy.spatial import _ckdtree, cKDTree

N,FS = 64,128
INPUT_SHA="2d0e7cf0df47a6a17b51b581d9c871c4db6da45b158e046a2cb6c66b0b699226"
with open("/work/dataset.bin","rb") as input_file:
    raw=input_file.read(8*N+1)
assert len(raw)==8*N and hashlib.sha256(raw).hexdigest()==INPUT_SHA
assert scipy.__version__=="1.18.1" and np.__version__=="2.5.4"
assert ducc.__spec__.origin=="built-in"
assert _ckdtree.__spec__.origin=="built-in" and cKDTree is _ckdtree.cKDTree
samples=np.array(struct.unpack("<64d",raw),dtype=np.float64)
assert np.isfinite(samples).all()
f=rfftfreq(N,1./FS)
z=rfft(samples,norm="backward",workers=1)
weight=np.full(z.shape,2.,dtype=np.float64)
weight[0]=weight[-1]=1.
power=(z.real*z.real+z.imag*z.imag)*weight/(N*N)
bands=((0.,12.),(12.,26.),(26.,64.))
p=np.asarray([power[(f>lo)&(f<=hi)].sum() for lo,hi in bands],dtype=np.float64)
ac=float(power[1:].sum())
assert 0<ac and abs(float(p.sum())-ac) < 1e-12
features=p/ac
peak_ids=np.argsort(power[1:])[-3:][::-1]+1
refs=((11/16,4/16,1/16),(3/16,12/16,1/16),(1/3,1/3,1/3))
labels=("low-band","mid-band","broad-power")
tree=cKDTree(refs,leafsize=1)
distance,ids=tree.query(features,k=3,eps=0.,p=2.,workers=1)
print(json.dumps({"numpy":np.__version__,"scipy":scipy.__version__,"native_fft":ducc.__spec__.origin,
    "native_tree":_ckdtree.__spec__.origin,"input_sha256":INPUT_SHA,"input_bytes":len(raw),"samples":N,
    "sample_rate_hz":FS,"norm":"backward","workers":1,"dc_mean":float(np.mean(samples)),
    "time_domain_ac_power":float(np.mean((samples-np.mean(samples))**2)),"spectral_ac_power":ac,
    "spectrum_pairs":[[float(x.real),float(x.imag)] for x in z],
    "band_edges_hz":bands,"band_power":p.tolist(),"features":features.tolist(),
    "peak_hz":f[peak_ids].tolist(),"nearest_ids":[int(i) for i in ids],
    "distance":distance.tolist(),"winner":labels[int(ids[0])]},
    allow_nan=False,sort_keys=True,separators=(",",":")),flush=True)
