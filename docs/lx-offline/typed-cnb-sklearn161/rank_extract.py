"""Byte-exact upstream ranking function closures, with real SciPy integration."""
import ast
from hashlib import sha256,sha1
from pathlib import Path
PINS={
  "sklearn/metrics/_ranking.py": [
    "0303eece69573c4a8de83398a17a7f7609aad602",
    "1d27678dfe81a578645ff053ad1c2a1ddcb211555995663725319028eb1a55ef"
  ],
  "sklearn/metrics/_base.py": [
    "ee797e1bc403080585d26997ace743f67af77797",
    "c02145d59c2888adc50261125a2a86249150b4d22913f0b161cdf68050d968c8"
  ],
  "sklearn/preprocessing/_label.py": [
    "345d55556459b91df36bce5834aebb7b9d19e85a",
    "b52594cef9b4f5e5d22529c7179ce8eb9ea19f832de965b179459e2d4e3bf82b"
  ]
}
PARTS={
"sklearn/metrics/_ranking.py":(b"""import warnings
from functools import partial
from numbers import Real
import numpy as np
from scipy.integrate import trapezoid
from ..exceptions import UndefinedMetricWarning
from ..preprocessing import label_binarize
from ..utils import assert_all_finite,check_array,check_consistent_length,column_or_1d
from ..utils._param_validation import Hidden,Interval,StrOptions,validate_params
from ..utils.extmath import stable_cumsum
from ..utils.multiclass import type_of_target
from ..utils.validation import _check_pos_label_consistency,_check_sample_weight
from ._base import _average_binary_score
""",{"auc","average_precision_score","roc_auc_score","_binary_roc_auc_score","_binary_clf_curve","precision_recall_curve","roc_curve"}),
"sklearn/metrics/_base.py":(b"""import numpy as np
from ..utils import check_array
from ..utils.multiclass import type_of_target
""",{"_average_binary_score"}),
"sklearn/preprocessing/_label.py":(b"""from numbers import Integral
import numpy as np
import scipy.sparse as sp
from ..utils import column_or_1d
from ..utils._param_validation import Interval,validate_params
from ..utils.multiclass import type_of_target,unique_labels
from ..utils.validation import _num_samples,check_array
""",{"label_binarize"}),
}
def pack_sources(root):
    d={}
    for file,(git,pin) in PINS.items():
        data=(Path(root)/file).read_bytes()
        if sha256(data).hexdigest()!=pin or sha1(b"blob %d\x00"%len(data)+data).hexdigest()!=git:
            raise ValueError("wrong upstream source")
        header,names=PARTS[file]
        nodes=[t for t in ast.parse(data).body if isinstance(t,ast.FunctionDef) and t.name in names]
        assert {t.name for t in nodes}==names
        lines=data.splitlines(keepends=True)
        d[file]=header+b"\n\n".join(
            b"".join(lines[min([t.lineno]+[x.lineno for x in t.decorator_list])-1:t.end_lineno]) for t in nodes)
        ast.parse(d[file])
    d["sklearn/preprocessing/__init__.py"]=b"from ._label import label_binarize\n"
    d["sklearn/metrics/__init__.py"]=b"from ._ranking import average_precision_score, roc_auc_score, precision_recall_curve, roc_curve\n"
    return d
