"""Independent symbolic spectral and exhaustive rational distance oracle."""
from decimal import Context, Decimal
from fractions import Fraction as F
from hashlib import sha256
import json
from math import cos, fsum, isfinite, pi, sin
from pathlib import Path
from struct import unpack
import sys

WASM="57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7"
ZIP="17e4ab661d118734e07537a1113f74bebb1fdeaa1f06d87e392cfe861e48a79e"
SRC="57fb760fe0dc83ffa62e3f8aa45395ac5c186d6aadb09345a2dc73d1d98db264"
INPUT="2d0e7cf0df47a6a17b51b581d9c871c4db6da45b158e046a2cb6c66b0b699226"
TOL=2e-12
N, FS=64,128
if len(sys.argv) not in (2,3):
    raise SystemExit("usage: oracle DATASET [EXACT_RECEIPT]")
data=Path(sys.argv[1]).read_bytes()
assert len(data)==512 and sha256(data).hexdigest()==INPUT
samples=unpack("<64d",data)
assert len(samples)==64 and all(map(isfinite,samples))
# Harmonic orthogonality and cosine/sine signs fix all 33 bins independently.
coeff={0:(128,0),4:(48,0),10:(0,-96),17:(16,0)}
ref=[coeff.get(k,(0,0)) for k in range(33)]
direct=[]
for k in range(33):
    ang=[2*pi*k*j/N for j in range(N)]
    direct.append((fsum(x*cos(a) for x,a in zip(samples,ang)),
                   -fsum(x*sin(a) for x,a in zip(samples,ang))))
direct_max=max(abs(a-b) for row,expected in zip(direct,ref) for a,b in zip(row,expected))
assert direct_max<TOL
mean=F(2)
p=(F(9,8),F(9,2),F(1,8))
ac=sum(p)
assert abs(fsum(samples)/N-mean)<=TOL
assert abs(fsum((x-float(mean))**2 for x in samples)/N-ac)<=TOL
features=tuple(i/ac for i in p)
assert features==(F(9,46),F(18,23),F(1,46))
references=((F(11,16),F(4,16),F(1,16)),(F(3,16),F(12,16),F(1,16)),(F(1,3),)*3)
squared=sorted((sum((a-b)**2 for a,b in zip(features,reference)),i)
    for i,reference in enumerate(references))
assert [i for d,i in squared]==[1,2,0]
ctx=Context(prec=70)
distance=[ctx.sqrt(ctx.divide(Decimal(d.numerator),Decimal(d.denominator))) for d,i in squared]
def emit(record):
    print(json.dumps(record,allow_nan=False,sort_keys=True,separators=(",",":")))
if len(sys.argv)==2:
    emit({"input_bytes":len(data),"input_sha256":INPUT,"samples":N,"sample_rate_hz":FS,
    "spectrum_nonzero":coeff,"peak_hz":[20,8,34],"dc_mean":float(mean),"ac_power":float(ac),
    "band_power":list(map(float,p)),"features_exact":list(map(str,features)),
    "nearest_ids":[i for d,i in squared],"nearest_distances2_exact":[str(d) for d,i in squared],
    "nearest_distances":list(map(float,distance)),"winner":"mid-band",
    "direct_dft_vs_symbolic_max_abs_error":direct_max,"absolute_tolerance":TOL})
    sys.exit(0)
def within(actual,expected):
    if isinstance(expected,(tuple,list)):
        assert type(actual) is list and len(actual)==len(expected),(actual,expected)
        return max(within(a,e) for a,e in zip(actual,expected))
    assert type(actual) in (int,float) and isfinite(actual),(actual,expected)
    err=abs(actual-float(expected))
    assert err<=TOL,(actual,expected,err)
    return err

receipt=Path(sys.argv[2]).read_bytes()
r=json.loads(receipt)
assert r["scope"]=="offline_restored_LX_WASI_SciPy_spectral_signature_workflow"
assert r["guest_starts"]==1 and r["interrupted_fixture_replayed"] is False
assert r["source_sha256"]==SRC and r["dataset_sha256"]==INPUT and r["dataset_bytes"]==512
assert r["candidate_wasm_sha256"]==WASM and r["candidate_zip_sha256"]==ZIP and r["candidate_zip_bytes"]==17168097
assert r["wasm_limits"]=={"memory":{"min":640,"max":1536},"autostart":False}
assert r["exit_code"]==0 and r["termination"] is None and r["stderr_bytes"]==0 and r["stderr"]==""
assert r["fuel_cap"]==650000000 and 0<r["fuel_used"]<=r["fuel_cap"]
std=r["stdout"].encode("utf-8")
assert r["stdout_sha256"]==sha256(std).hexdigest() and r["stdout_bytes"]==len(std)<4000
out=json.loads(std)
assert out["native_tree"]==out["native_fft"]=="built-in"
assert out["numpy"]=="2.5.4" and out["scipy"]=="1.18.1"
assert (out["norm"],out["workers"],out["input_sha256"],out["input_bytes"])==("backward",1,INPUT,512)
assert (out["samples"],out["sample_rate_hz"])==(N,FS)
assert out["band_edges_hz"]==[[0,12],[12,26],[26,64]]
assert out["nearest_ids"]==[i for d,i in squared] and out["winner"]=="mid-band"
assert out["distance"][1]-out["distance"][0]>.2
errors={}
for name,expected in (("dc_mean",mean),("time_domain_ac_power",ac),
   ("spectral_ac_power",ac),("spectrum_pairs",ref),("band_power",p),("features",features),
   ("peak_hz",(20,8,34)),("distance",distance)):
    errors[name]=within(out[name],expected)
assert abs(out["time_domain_ac_power"]-out["spectral_ac_power"])<=TOL
emit({"status":"PASS","input_bytes":512,"samples":N,"sample_rate_hz":FS,"spectrum_nonzero":{k:out["spectrum_pairs"][k] for k in coeff},
    "peak_hz":out["peak_hz"],"time_domain_ac_power":out["time_domain_ac_power"],
    "spectral_ac_power":out["spectral_ac_power"],"band_power":out["band_power"],"features":out["features"],
    "nearest_ids":out["nearest_ids"],"nearest_distances":out["distance"],"winner":out["winner"],
    "absolute_tolerance":TOL,"max_abs_error_by_phase":errors,
    "fuel_used":r["fuel_used"],"fuel_cap":r["fuel_cap"],"guest_wall_ms":r["guest_wall_ms"],
    "receipt_sha256":sha256(receipt).hexdigest()})
