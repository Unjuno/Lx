"""Pin and extract genuine upstream sklearn 1.6.1 fixed GPR/RBF code."""
import ast
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def sources(root):
    pins=json.loads((HERE/"gpr-pins.json").read_bytes())
    data={}
    for n,h in pins.items():
        raw=(root/n).read_bytes()
        if (hashlib.sha256(raw).hexdigest()!=h["sha256"] or
                hashlib.sha1(b"blob %d\x00"%len(raw)+raw).hexdigest()!=h["git_blob"]):
            raise ValueError("wrong upstream sklearn file: "+n)
        data[n]=raw
    return data


def patch(root):
    data=sources(root)
    raw=data["sklearn/gaussian_process/_gpr.py"]
    # The moved imports are not executed in the fixed-no-optimizer,
    # normalize_y=False path. Leave every fit/predict algebra statement alone.
    changes=[
        (b"import scipy.optimize\n",b""),
        (b"from ..preprocessing._data import _handle_zeros_in_scale\n",b""),
        (b"from ..utils.optimize import _check_optimize_result\n",b""),
        (b"        if self.normalize_y:\n",b"        if self.normalize_y:\n            from ..preprocessing._data import _handle_zeros_in_scale\n"),
        (b'        if self.optimizer == "fmin_l_bfgs_b":\n',
         b'        if self.optimizer == "fmin_l_bfgs_b":\n            import scipy.optimize\n            from ..utils.optimize import _check_optimize_result\n')]
    for before,after in changes:
        if raw.count(before)!=1:
            raise ValueError("different GPR import site")
        raw=raw.replace(before,after)
    kr=data["sklearn/gaussian_process/kernels.py"].decode()
    lines=kr.splitlines(keepends=True)
    names=(" _check_length_scale Hyperparameter Kernel NormalizedKernelMixin StationaryKernelMixin "
           "GenericKernelMixin KernelOperator Sum Product Exponentiation ConstantKernel RBF ").split()
    tree=ast.parse(kr)
    parts=[]
    for node in tree.body:
        if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in names:
            start=min([node.lineno]+[d.lineno for d in node.decorator_list])
            parts.append(("".join(lines[start-1:node.end_lineno])+"\n\n").encode())
    if len(parts)!=len(names):
        raise ValueError("missing upstream kernel definitions")
    prefix = b"""import math
import warnings
from abc import ABCMeta, abstractmethod
from collections import namedtuple
from inspect import signature
import numpy as np
from ..base import clone
from ..exceptions import ConvergenceWarning
from ..utils.validation import _num_samples
from ._lx_sqeuclidean import cdist, pdist, squareform

"""
    kernel=prefix+b"".join(parts)
    ast.parse(raw)
    ast.parse(kernel)
    return {
        "sklearn/gaussian_process/__init__.py":b"from ._gpr import GaussianProcessRegressor\n",
        "sklearn/gaussian_process/_gpr.py":raw,
        "sklearn/gaussian_process/kernels.py":kernel,
        "sklearn/gaussian_process/_lx_sqeuclidean.py":(HERE/"gpr_distance.py").read_bytes(),
    }
