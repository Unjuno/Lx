"""Extract the byte-identical sklearn 1.6.1 calibration curve and Brier functions."""
import ast
from hashlib import sha1,sha256
from pathlib import Path

PINS={
"sklearn/calibration.py":("1a39315ba65574ec056ff4d94063e59d530c187f","7a5be70f1ba2c4a3b5ae6a7fc2693a1afc0c41e0fbac1a9e5f1b8610ab27d0ab","calibration_curve"),
"sklearn/metrics/_classification.py":("dc9252c2c9fda56cc612ea69b2423daadf049688","38a5f69f139fb7094df2c98d7270e5ae24b96c27a98ede671e1356d6e8c5bdcb","brier_score_loss"),
}
HEADER=b"""import warnings
from numbers import Integral, Real
import numpy as np
from .utils._param_validation import Hidden, Interval, StrOptions, validate_params
from .utils.multiclass import type_of_target
from .utils.validation import (_check_pos_label_consistency, assert_all_finite,
                               check_consistent_length, column_or_1d)

"""


def select(root):
    parts=[HEADER]
    for file,(git,h,name) in PINS.items():
        raw=(Path(root)/file).read_bytes()
        if sha256(raw).hexdigest()!=h or sha1(b"blob %d\x00"%len(raw)+raw).hexdigest()!=git:
            raise ValueError("wrong upstream calibration source: "+file)
        f=next(t for t in ast.parse(raw).body if isinstance(t,ast.FunctionDef) and t.name==name)
        start=min([f.lineno]+[d.lineno for d in f.decorator_list])
        parts.append(b"".join(raw.splitlines(keepends=True)[start-1:f.end_lineno])+b"\n")
    out=b"".join(parts)
    ast.parse(out)
    return out
