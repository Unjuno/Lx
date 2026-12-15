"""Historical labeled table workflow using Pandas' public merge/groupby API."""
import copy
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd


def _dtype(v):
    return f"string[{v.storage}]" if isinstance(v,pd.StringDtype) else str(v)


def _scalar(v):
    if pd.isna(v):
        return None
    return int(v) if isinstance(v,np.integer) else v


def _table_dtypes(frame):
    return [[name,_dtype(frame[name].dtype)] for name in frame.columns]


def table_workflow(fixture):
    obs,reference=fixture["records"],fixture["lookup"]
    left=pd.DataFrame({
        "run":pd.array(obs["run"],dtype="int64"),
        "station":pd.array(obs["station"],dtype="string[python]"),
        "reading":pd.array(obs["reading"],dtype="Int64"),
    })
    right=pd.DataFrame({
        "station":pd.array(reference["station"],dtype="string[python]"),
        "region":pd.array(reference["region"],dtype="string[python]"),
    })
    # Pandas normally lets null keys match. This lookup contract has no
    # null key, so a missing observation key remains unmatched.
    if right["station"].isna().any():
        raise ValueError("lookup station must be nonmissing")
    joined=left.merge(right,how="left",on="station",sort=False,indicator=True,validate="many_to_one")
    if not joined["run"].equals(left["run"]):
        raise RuntimeError("left row order or labels changed")
    by=joined.groupby("region",sort=True,dropna=False,observed=True)["reading"]
    grouped=pd.DataFrame({"rows":by.size(),"observed":by.count(),"sum":by.sum(min_count=1)})
    return {
        "join":[[_scalar(x) for x in row] for row in joined.itertuples(index=False,name=None)],
        "join_dtypes":_table_dtypes(joined),
        "grouped":{
            "rows":[[_scalar(x) for x in row] for row in grouped.itertuples(index=True,name=None)],
            "dtypes":_table_dtypes(grouped),
            "index_name":grouped.index.name,
            "index_dtype":_dtype(grouped.index.dtype),
        },
    }


def main():
    if (sys.platform!="wasi" or pd.__version__!="3.1.0" or np.__version__!="2.5.4"
            or any("/python315.zip/" not in m.__file__ for m in (pd,np))):
        raise RuntimeError("wrong archived WASI pandas closure")
    fixture=json.loads(Path("/work/table-input.json").read_bytes())
    result=table_workflow(fixture)
    negative=copy.deepcopy(fixture)
    negative["lookup"]["station"].append("s1")
    negative["lookup"]["region"].append("duplicate")
    try:
        table_workflow(negative)
    except pd.errors.MergeError:
        pass
    else:
        raise AssertionError("duplicate lookup did not fail many_to_one validation")
    result["duplicate_lookup_refused"]=True
    result["package"]={"pandas":pd.__version__,"numpy":np.__version__}
    print(json.dumps(result,sort_keys=True,separators=(",",":")),end="")


if __name__=="__main__":
    main()
