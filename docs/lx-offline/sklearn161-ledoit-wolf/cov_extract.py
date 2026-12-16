"""Select authentic sklearn 1.6.1 shrinkage covariance for dense numeric jobs."""
from pathlib import Path
from hashlib import sha256,sha1
import ast
PINS={
  "sklearn/covariance/_shrunk_covariance.py": [
    "ab875d83b30ec3b3a23ac7a89d01194518ccd957",
    "bfc3c33aef581f2641ad9a60c4589c168a5c22b35fb9f3ddc78bc6865240e93d"
  ],
  "sklearn/covariance/_empirical_covariance.py": [
    "955046fa37d4b9bb0813394b97c7a1879fac62dd",
    "62b0a2983c6518d8a4c74f0ee439985d28d4a10e4e68583582d843ee436c47aa"
  ]
}
HEADERS={
"sklearn/covariance/_shrunk_covariance.py":b"""import warnings
from numbers import Integral, Real
import numpy as np
from ..base import _fit_context
from ..utils import check_array
from ..utils._param_validation import Interval, validate_params
from ..utils.validation import validate_data
from ._empirical_covariance import EmpiricalCovariance, empirical_covariance
""",
"sklearn/covariance/_empirical_covariance.py":b"""import warnings
import numpy as np
from scipy import linalg
from sklearn.utils import metadata_routing
from .. import config_context
from ..base import BaseEstimator, _fit_context
from ..utils import check_array
from ..utils._param_validation import validate_params
from ..utils.extmath import fast_logdet
from ..utils.validation import validate_data
""",
}
NAMES={
"sklearn/covariance/_shrunk_covariance.py":{"_ledoit_wolf","ledoit_wolf_shrinkage","LedoitWolf"},
"sklearn/covariance/_empirical_covariance.py":{"log_likelihood","empirical_covariance","EmpiricalCovariance"},
}
def closure(root):
    out={}
    for n,(git,pin) in PINS.items():
        raw=(Path(root)/n).read_bytes()
        if sha256(raw).hexdigest()!=pin or sha1(b"blob %d\x00"%len(raw)+raw).hexdigest()!=git:
            raise ValueError("wrong original sparse covariance closure")
        lines=raw.splitlines(keepends=True)
        nodes=[t for t in ast.parse(raw).body if isinstance(t,(ast.ClassDef,ast.FunctionDef)) and t.name in NAMES[n]]
        assert {t.name for t in nodes}==NAMES[n]
        body=HEADERS[n]+b"\n\n".join(
            b"".join(lines[min([t.lineno]+[x.lineno for x in t.decorator_list])-1:t.end_lineno]) for t in nodes)
        if n.endswith("_empirical_covariance.py"):
            # The fixture deliberately calls only fit/get_precision, then evaluates
            # the quadratic form. Preserve original optional convenience method.
            a=b"        with config_context(assume_finite=True):\n"
            assert body.count(a)==1
            body=body.replace(a,b"        from ..metrics.pairwise import pairwise_distances\n"+a)
        ast.parse(body)
        out[n]=body
    out["sklearn/covariance/__init__.py"]=b"from ._shrunk_covariance import LedoitWolf\n"
    return out
