"""Isolated upstream CSR norms; no top-level scikit-learn startup."""
from importlib.machinery import BuiltinImporter
from importlib.util import module_from_spec
import json
import sys
import numpy as np
from scipy.sparse import csr_array

def exercise(fn):
    rows=[[3,-4,0,0],[0,0,0,0],[0,2,0,0],[-1,0,2,-3]]
    expected=[sum(v*v for v in row) for row in rows]
    assert expected==[25,0,4,14]
    columns=[j for row in rows for j,num in enumerate(row) if num]
    values=[num for row in rows for num in row if num]
    ioff=[0]
    for row in rows:
        ioff.append(ioff[-1]+sum(v!=0 for v in row))
    result=[]
    for d in (np.float32,np.float64,np.int32):
        for index in (np.int32,np.int64):
            X=csr_array((np.array(values,dtype=d),np.array(columns,dtype=index),
                         np.array(ioff,dtype=index)),shape=(len(rows),len(rows[0])))
            assert X.indptr.dtype == index and X.indices.dtype == index and X.has_canonical_format
            y=fn(X)
            assert y.tolist()==expected
            assert y.dtype==(np.float32 if d is np.float32 else np.float64)
            result.append([np.dtype(d).name,np.dtype(index).name,y.tolist()])
    return result

if __name__=="__main__":
    name="sklearn.utils.sparsefuncs_fast"
    assert name in sys.builtin_module_names and "sklearn" not in sys.modules
    spec=BuiltinImporter.find_spec(name)
    assert spec and spec.loader is BuiltinImporter and spec.origin=="built-in"
    m=module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    assert sys.modules[name] is m and m.__name__==name
    fn=m.csr_row_norms
    assert fn.__module__==name and type(fn).__name__=="cython_function_or_method"
    result=exercise(fn)
    assert "sklearn" not in sys.modules and "sklearn.utils" not in sys.modules
    print(json.dumps(result,separators=(",",":")))
