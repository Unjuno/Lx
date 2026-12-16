from pathlib import Path
import sys,types,json,scipy
from scipy._lib import array_api_extra
from oracle_fir import reference,compare,dtft

ext=types.ModuleType("scipy._external");ext.__path__=[]
ext.array_api_extra=array_api_extra
sys.modules["scipy._external"]=ext
sys.modules["scipy._external.array_api_extra"]=array_api_extra
scipy.__path__.insert(0,str(Path("fhost/scipy").resolve()))
from scipy.signal import lfilter,freqz_sos
cases={"impulse":[[1,2,1],4,[1,0,0,0,0],[0,0],[1,1,3]],
       "prime-and-chunk":[[3,-2,1,4],2,[1,-2,4,0,3,-1],[.5,-.25,.75],[1,2,1,2]],
       "one-tap":[[3],2,[1,-4,2],[],[1,2]],
       "zero-input-tail":[[2,1,3],2,[0,0,0,0],[3,-2],[1,1,2]]}
receipt={}
for key,(b,a,x,z,chunks) in cases.items():
    y,tail=lfilter(b,[a],x,zi=z)
    expected,expected_tail=reference(b,a,x,z)
    err=max(compare(expected,y),compare(expected_tail,tail))
    k=0; state=z; concat=[]
    for c in chunks:
        v,state=lfilter(b,[a],x[k:k+c],zi=state)
        concat.extend(v);k+=c
        prefix,prefix_tail=reference(b,a,x[:k],z)
        err=max(err,compare(prefix,concat),compare(prefix_tail,state))
    assert k==len(x)
    if not any(z):err=max(err,compare(expected,lfilter(b,[a],x)))
    receipt[key]=dict(max_abs_error=err,output=[str(v) for v in expected],tail=[str(v) for v in expected_tail])
b,a,_,_,_=cases["impulse"]; fs=8000
grid=[0,17.5,125,1000,2787.25,4000]
impulse=lfilter(b,[a],[1,0,0])
sos=[[b0/a for b0 in b]+[1,0,0]]
w,response=freqz_sos(sos,grid,fs=fs)
err=max(abs(got-dtft(impulse,f,fs)) for f,got in zip(grid,response,strict=True))
assert err<2e-14 and max(abs(x-y) for x,y in zip(w,grid,strict=True))<1e-11
rejected=0
for b,a,x,z in [([1,2],[1,-.5],[1,2],[0]),([1,2],[0],[1,2],[0]),
                ([1,2],[1],[],[0]),([1,2],[1],[1,2],[0,0])]:
    try:lfilter(b,a,x,zi=z)
    except ValueError:rejected+=1
assert rejected==4
print(json.dumps(dict(host=scipy.__version__,fir=lfilter.__module__,sos=freqz_sos.__module__,
   cases=receipt,dtft_max_abs=err,dtft_points=len(grid),refusals=rejected,guest_instances=0)))
