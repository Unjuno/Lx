"""Extract the pinned, unmodified sklearn 1.6.1 QDA and prediction mixin."""
import ast
from hashlib import sha1, sha256
from pathlib import Path

SHA="dedfa885d7d47c3e2f60aecd898b3f3818b67a983c5d397bdb3860ec47e0ce20"
BLOB="6a851c07dc896eaf785974bb025981adec43a8b3"
SOURCE="sklearn/discriminant_analysis.py"


def select(root):
    raw=(Path(root)/SOURCE).read_bytes()
    if (sha256(raw).hexdigest()!=SHA or
            sha1(b"blob %d\x00" % len(raw)+raw).hexdigest()!=BLOB):
        raise ValueError("incorrect scikit-learn 1.6.1 QDA source")
    src=raw.decode()
    lines=raw.splitlines(keepends=True)
    base=b"""import warnings
from numbers import Real
import numpy as np
from scipy import linalg
from .base import BaseEstimator, ClassifierMixin, _fit_context
from .utils._param_validation import Interval
from .utils.multiclass import check_classification_targets
from .utils.validation import check_is_fitted, validate_data

"""
    want={"DiscriminantAnalysisPredictionMixin","QuadraticDiscriminantAnalysis"}
    selected=[n for n in ast.parse(src).body if isinstance(n,ast.ClassDef) and n.name in want]
    if {n.name for n in selected}!=want:
        raise ValueError("missing pinned class")
    assert all(not n.decorator_list for n in selected)
    classes=b"\n\n".join(b"".join(lines[n.lineno-1:n.end_lineno]) for n in selected)
    body=base+classes
    ast.parse(body)
    return body
