import json,sys
sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else "/work/project.zip")
import xarray as xr
import xarray_einstats as xe
assert xr.__version__ == "2026.9.0"
assert xe.__version__ == "0.11.0"
a=xr.DataArray([[[2,1],[-1,4]],[[0,3],[5,-2]]],dims=["run","sensor","channel"],
    coords={"run":["r2","r1"],"sensor":["north","south"],"channel":["red","blue"]})
b=xr.DataArray([[3,-2],[1,5]],dims=["channel","parameter"],
    coords={"channel":["red","blue"],"parameter":["offset","slope"]})
def calc(b,dims): return xe.matmul(a,b,dims=dims,join="exact")
dims=["sensor","channel","parameter"]
c=calc(b,dims)
rejected=[]
for label,other,shape in [("wrong_arity",b,["channel"]),
                         ("misaligned_labels",b.isel(channel=[1,0]),dims),
                         ("missing_channel",b.isel(channel=[0]),dims)]:
    try:calc(other,shape)
    except ValueError:rejected.append(label)
    else:raise AssertionError(label)
print(json.dumps({"dims":list(c.dims),"coords":{k:c[k].values.tolist() for k in c.dims},
                  "values":c.values.tolist(),"selected":int(c.sel(run="r1",sensor="south",parameter="slope")),
                  "rejected":rejected},sort_keys=True))
