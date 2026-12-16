"""Independent exact labeled-array reference; no xarray, pandas or numpy."""
from fractions import Fraction
from itertools import product
import json
import sys

DEPTHS=[5,20,40,70]
HOURS=[0,6,12,18,24]
CELLS=[
    [11,12,13,14,15],
    [6,7,8,10,None],
    [2,3,4,None,None],
    [-2,-1,0,4,None],
]
SHA="0f8d5ca8f0478f4eb2b78261f95d70b3fadadcb32114905678f072c69b423a85"


def require(ok,label):
    if not ok:
        raise ValueError(label)


def expected(depths=(70,20,40), hours=(24,6,18)):
    by_label = {(d,h):v for d,row in zip(DEPTHS,CELLS,strict=True)
                for h,v in zip(HOURS,row,strict=True)}
    matrix=[[None if by_label[d,h] is None else float(by_label[d,h]) for h in hours] for d in depths]
    groups=[[by_label[d,h] for d in depths if by_label[d,h] is not None] for h in hours]
    return {"depths":list(depths),"hours":list(hours),"selected":matrix,
            "count":[len(g) for g in groups],
            "mean":[float(Fraction(sum(g),len(g))) if g else None for g in groups],
            "total":[float(sum(g)) if g else None for g in groups],
            "dtypes":["int64","float64","float64"], "raw_sha256":SHA,
            "encoding":"NetCDF4 + shuffle + DEFLATE","unit":"degC","backend":"h5netcdf/Pyfive"}


def check_result(result, depths=(70,20,40), hours=(24,6,18)):
    require(json.dumps(result,sort_keys=True,allow_nan=False)==
            json.dumps(expected(depths,hours),sort_keys=True,allow_nan=False),"coordinate/type/value mismatch")


def verify(data):
    require(set(data)=={"result","xarray","pandas","numpy","pyfive","h5netcdf"},"outer keys")
    require(data["xarray"]=="2026.9.0" and data["pandas"]=="3.1.0" and data["numpy"]=="2.5.4"
            and data["pyfive"]=="1.2.0" and data["h5netcdf"]=="1.8.3","guest versions")
    result=data["result"]
    check_result(result)
    return {"shape":[len(result["depths"]),len(result["hours"])],
            "depths_m":result["depths"],"hours":result["hours"],
            "valid_counts":result["count"],"mean_degC":result["mean"],"totals_degC":result["total"],
            "missing":sum(v is None for row in result["selected"] for v in row),
            "typed":result["dtypes"],"raw_sha256":SHA}


if __name__=="__main__":
    print(json.dumps(verify(json.load(sys.stdin)),sort_keys=True))
