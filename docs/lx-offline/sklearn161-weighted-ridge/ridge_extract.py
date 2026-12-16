"""Extract only original sklearn 1.6.1 dense SVD Ridge closure."""
from hashlib import sha1,sha256
from pathlib import Path
import ast
PINS={
  "sklearn/linear_model/_ridge.py": [
    "9a94ba1caec1cc84814f94d6b84546d538db001b",
    "49cd5b5818f983d177ba0893428aaea9274ba720f017db3c43c99886b53f9dbb"
  ],
  "sklearn/linear_model/_base.py": [
    "bb71cbe9ed55059fa78bd21022d6b1f907553d59",
    "f3729484955da08ed16eff5e6a4c59da11ae23c774dc9f770db9ffb79667f5e1"
  ]
}
HEADERS={
"_ridge.py":b"""import numbers
import warnings
from abc import ABCMeta, abstractmethod
from numbers import Integral, Real
import numpy as np
from scipy import linalg, sparse
from ..base import MultiOutputMixin, RegressorMixin, _fit_context
from ..utils import check_array, check_consistent_length, check_scalar
from ..utils._array_api import _is_numpy_namespace, _ravel, device, get_namespace, get_namespace_and_device
from ..utils._param_validation import Interval, StrOptions
from ..utils.validation import _check_sample_weight, validate_data
from ._base import LinearModel, _preprocess_data, _rescale_data
""",
"_base.py":b"""import numbers
from abc import ABCMeta, abstractmethod
import numpy as np
import scipy.sparse as sp
from scipy import sparse
from ..base import BaseEstimator
from ..utils import check_array
from ..utils._array_api import _asarray_with_order, _average, get_namespace, get_namespace_and_device, supported_float_dtypes
from ..utils.extmath import safe_sparse_dot
from ..utils.sparsefuncs import mean_variance_axis
from ..utils.validation import check_is_fitted, validate_data
""",
}
NAMES={
"_ridge.py": {"_solve_svd","_get_valid_accept_sparse","_ridge_regression","resolve_solver","resolve_solver_for_numpy","_BaseRidge","Ridge"},
"_base.py": {"_preprocess_data","_rescale_data","LinearModel"},
}
def pack_sources(root):
    out={}
    for n,(git,pin) in PINS.items():
        raw=(Path(root)/n).read_bytes()
        if sha256(raw).hexdigest()!=pin or sha1(b"blob %d\x00"%len(raw)+raw).hexdigest()!=git:
            raise ValueError("wrong upstream source")
        name=Path(n).name
        selected=[x for x in ast.parse(raw).body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in NAMES[name]]
        if {x.name for x in selected}!=NAMES[name] or any(x.decorator_list for x in selected):
            raise ValueError("ridge closure")
        raw_lines=raw.splitlines(keepends=True)
        out[n]=HEADERS[name]+b"\n\n".join(b"".join(raw_lines[x.lineno-1:x.end_lineno]) for x in selected)
        ast.parse(out[n])
    out["sklearn/linear_model/__init__.py"]=b"from ._ridge import Ridge\n"
    return out
