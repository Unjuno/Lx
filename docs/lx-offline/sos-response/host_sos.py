from pathlib import Path
import math, json, scipy, types, sys
from scipy._lib import array_api_extra
from oracle_sos import check

ext=types.ModuleType("scipy._external"); ext.__path__=[]
ext.array_api_extra=array_api_extra
sys.modules["scipy._external"]=ext
sys.modules["scipy._external.array_api_extra"]=array_api_extra
scipy.__path__.insert(0,str(Path("host/scipy").resolve()))
from scipy.signal import freqz_sos

# A repeated near-unit pole with unity DC section gain.
r=255/256
near=[[(1-r)**2,0,0,1,-2*r,r*r]]
# Two stable sections, low-pass plus shaping; reciprocal gains alter only scaling.
sos=[[1/4,1/2,1/4,1,-1/2,1/8],[1,-1/2,1/8,1,-3/4,1/4]]
scaled=[[v*scale for v in row[:3]]+row[3:] for row,scale in zip(sos,[2**20,2**-20])]
hz=[0,0.25,2,7.3,50,251.125,1000,2999.75,4000]
cases=[("near-unit",near,8000,hz),("cascade",sos,8000,hz),("reciprocal-gain",scaled,8000,hz),
       ("reordered",list(reversed(sos)),8000,hz),("sample-rate-scaled",sos,48000,[6*f for f in hz])]
out={}; results={}
for i,s,f,grid in cases:
    out[i]=freqz_sos(s,worN=grid,fs=f)
    results[i]=check(s,grid,f,out[i])
compare={i:max(abs(x-y) for x,y in zip(out[i][1],out["cascade"][1],strict=True))
         for i in ("reciprocal-gain","reordered","sample-rate-scaled")}
assert max(compare.values())<2e-13
rejected=0
for s,f,grid in [([[1,0,0,1,-2,1]],8000,hz),([[1,0,0,2,0,0]],8000,hz),
                 (sos,8000,64),(sos,8000,[math.nan]),(sos,8000,[4001])]:
    try:freqz_sos(s,worN=grid,fs=f)
    except ValueError:rejected+=1
assert rejected==5
print(json.dumps(dict(host=scipy.__version__,function=freqz_sos.__module__,guest_instances=0,
                      cases=results,metamorphic_error=compare,refusals=rejected)))
