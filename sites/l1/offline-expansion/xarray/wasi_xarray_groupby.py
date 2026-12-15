"""One labeled xarray 2026.9.0 grouped reduction on archived LX WASI."""
import json
from pathlib import Path
import sys

import numpy as np
import pandas
import packaging
import xarray as xr


def main():
    if (sys.platform!="wasi" or xr.__version__!="2026.9.0" or pandas.__version__!="3.1.0"
            or np.__version__!="2.5.4" or packaging.__version__!="26.3"
            or any("/python315.zip/" not in m.__file__ for m in (xr,pandas,np,packaging))):
        raise RuntimeError("wrong archived LX pandas/xarray closure")
    f=json.loads(Path("/work/labeled-input.json").read_bytes())
    a=xr.DataArray(
        np.asarray(f["values"],dtype=np.int32), dims=("sample","feature"),
        coords={"sample":f["sample"],"feature":f["feature"],"cohort":("sample",f["cohort"])},
        name="reading", attrs={"units":"score"},
    )
    with xr.set_options(use_flox=False,use_bottleneck=False,use_numbagg=False):
        grouped=a.groupby("cohort").sum(dim="sample",keep_attrs=True)
    picked=grouped.sel(cohort=["beta","alpha"],feature=["cost","gain"])
    out={
        "sample_original":a.coords["sample"].values.tolist(),
        "dims":list(grouped.dims), "cohort":grouped.coords["cohort"].values.tolist(),
        "feature":grouped.coords["feature"].values.tolist(),
        "group_sum":grouped.values.tolist(),
        "reordered":picked.values.tolist(),
        "selected_beta_cost":int(grouped.sel(cohort="beta",feature="cost").item()),
        "name":grouped.name, "units":grouped.attrs["units"],
        "package":{"xarray":xr.__version__,"pandas":pandas.__version__,"numpy":np.__version__,
                   "packaging":packaging.__version__},
    }
    print(json.dumps(out,sort_keys=True,separators=(",",":")),end="")


if __name__=="__main__":
    main()
