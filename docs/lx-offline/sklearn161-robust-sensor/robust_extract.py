"""Select real 1.6.1 median imputing and robust scaling code."""
import ast
from hashlib import sha1,sha256
from pathlib import Path

PINS={
  "sklearn/impute/_base.py": [
    "7a8f2cc4483e2d5e7ff1988250619c2b989b1b02",
    "afec49cdd59ddcf84474dff335bf7793a951139f6ebea04d73483507a5f2bfa3"
  ],
  "sklearn/preprocessing/_data.py": [
    "f0d1defe61ca9c498a9c40c0465473e46ece05ab",
    "7a9372b16841e98b63db143bf89dcc83cb548f849ba314c841ab2602ef874cae"
  ]
}

def pack_sources(root):
    data={}
    for n,(git,pin) in PINS.items():
        b=(Path(root)/n).read_bytes()
        if sha1(b"blob %d\x00"%len(b)+b).hexdigest()!=git or sha256(b).hexdigest()!=pin:
            raise ValueError("wrong upstream source")
        if n=="sklearn/preprocessing/_data.py":
            names={"_handle_zeros_in_scale","RobustScaler"}
            lines=b.splitlines(keepends=True)
            defs=[x for x in ast.parse(b).body if isinstance(x,(ast.ClassDef,ast.FunctionDef)) and x.name in names]
            assert {x.name for x in defs}==names
            b=b"""import warnings
from numbers import Real
import numpy as np
from scipy import sparse
from ..base import BaseEstimator, OneToOneFeatureMixin, TransformerMixin, _fit_context
from ..utils._array_api import get_namespace
from ..utils._param_validation import Interval
from ..utils.sparsefuncs import inplace_column_scale
from ..utils.validation import FLOAT_DTYPES, check_array, check_is_fitted, validate_data
"""+b"\n\n".join(b"".join(lines[x.lineno-1:x.end_lineno]) for x in defs)
            old=b"            if self.unit_variance:\n"
            assert b.count(old)==1
            b=b.replace(old,old+b"                from scipy import stats\n")
        ast.parse(b)
        data[n]=b
    data["sklearn/preprocessing/__init__.py"]=b"from ._data import RobustScaler\n"
    data["sklearn/impute/__init__.py"]=b"from ._base import SimpleImputer\n"
    return data
