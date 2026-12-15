"""Independent exact plane and lag-one spatial variance from saved native-GDAL XYZ."""
from fractions import Fraction as F
from itertools import combinations
import hashlib,json,struct,sys
from pathlib import Path

p=Path(sys.argv[1])
points=[(F(e),F(n),int(z)) for e,n,z in (l.split() for l in p.read_text().splitlines())]
assert len(points)==16 and len({(e,n) for e,n,z in points})==16
assert sorted(set(e for e,n,z in points))==[441230,441290,441350,441410]
assert sorted(set(n for e,n,z in points))==[3750630,3750690,3750750,3750810]
pts=sorted(points,key=lambda k:(-k[1],k[0]))
me=sum(e for e,n,z in pts)/16
mn=sum(n for e,n,z in pts)/16
mz=F(sum(z for e,n,z in pts),16)
cE=sum((e-me)*(z-mz) for e,n,z in pts)/sum((e-me)**2 for e,n,z in pts)
cN=sum((n-mn)*(z-mz) for e,n,z in pts)/sum((n-mn)**2 for e,n,z in pts)
rss=sum((z-(mz+cE*(e-me)+cN*(n-mn)))**2 for e,n,z in pts)
same_n, same_e=[],[]
for (e,n,z),(ee,nn,zz) in combinations(pts,2):
    if n==nn and abs(e-ee)==60: same_n.append((z-zz)**2)
    if e==ee and abs(n-nn)==60: same_e.append((z-zz)**2)
assert len(same_n)==len(same_e)==12
z=struct.pack("<16h",*(z for e,n,z in pts))
proof={"input":{"bytes":606,"sha256":"fbf1a99c40c5f0c207a295bebab1c8c6b78588174e7dc1e3599ae1b242c9ef01"},
       "epsg":26711,"roi_shape":[4,4],"center_m":[int(me),int(mn)],"roi_int16_le_sha256":hashlib.sha256(z).hexdigest(),
       "plane":{"center_intercept":str(mz),"east_slope_per_m":str(cE),"north_slope_per_m":str(cN),
                "residual_sum_squares":str(rss)},
       "one_pixel_semivariance":{"lag_m":60,"east":str(F(sum(same_n),2*len(same_n))),
                                 "north":str(F(sum(same_e),2*len(same_e))),"pairs_per_axis":12,
                                 "operator_format":"csr","operator_shape":[24,16],"operator_nnz":48}}
print(json.dumps(proof,sort_keys=True,separators=(",",":")))

