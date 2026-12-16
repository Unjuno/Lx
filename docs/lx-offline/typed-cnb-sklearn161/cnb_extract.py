import ast,hashlib
from pathlib import Path
PINS={"sklearn/naive_bayes.py":"0bb2daab25d0b43f584527e6a588cb567fa92bbd","sklearn/preprocessing/_label.py":"345d55556459b91df36bce5834aebb7b9d19e85a"}
def closure(root):
    nb,lb=PINS
    checked={}
    for n,pin in PINS.items():
        raw=(Path(root)/n).read_bytes()
        assert hashlib.sha1(b"blob %d\0"%len(raw)+raw).hexdigest()==pin
        checked[n]=raw
    def extract(n,names):
        raw=checked[n]
        nodes=[t for t in ast.parse(raw).body if getattr(t,"name",None) in names]
        assert len(nodes)==len(names)
        ls=raw.splitlines(keepends=True)
        return b"\n\n".join(b"".join(ls[min([t.lineno]+[x.lineno for x in t.decorator_list])-1:t.end_lineno]) for t in nodes)
    first=checked[nb].split(b"__all__ =")[0].replace(b"LabelBinarizer, binarize, label_binarize",b"LabelBinarizer, label_binarize")
    return {
        nb:first+extract(nb,{"_BaseNB","_BaseDiscreteNB","ComplementNB"}),
        lb:b"""from numbers import Integral
import numpy as np
import scipy.sparse as sp
from ..base import BaseEstimator, TransformerMixin, _fit_context
from ..utils import column_or_1d
from ..utils._param_validation import Interval, validate_params
from ..utils.multiclass import type_of_target, unique_labels
from ..utils.sparsefuncs import min_max_axis
from ..utils.validation import _num_samples, check_array, check_is_fitted
"""+extract(lb,{"LabelBinarizer","label_binarize","_inverse_binarize_multiclass","_inverse_binarize_thresholding"}),
        "sklearn/preprocessing/__init__.py":b"from ._label import LabelBinarizer, label_binarize\n",
    }
