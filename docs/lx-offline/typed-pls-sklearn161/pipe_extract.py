import hashlib
from pathlib import Path
P="sklearn/cross_decomposition/_pls.py"
def closure(root):
    b=(Path(root)/P).read_bytes()
    if hashlib.sha1(b"blob %d\0"%len(b)+b).hexdigest()!="affc9f8f96c02867c867cc254dd2d5360af21ac6":
        raise ValueError("wrong sklearn 1.6.1 _pls.py")
    imp="sklearn/impute/_base.py"
    ib=(Path(root)/imp).read_bytes()
    assert hashlib.sha1(b"blob %d\0"%len(ib)+ib).hexdigest()=="7a8f2cc4483e2d5e7ff1988250619c2b989b1b02"
    return {imp:ib,"sklearn/impute/__init__.py":b"from ._base import SimpleImputer\n",P:b,"sklearn/cross_decomposition/__init__.py":b"from ._pls import PLSRegression\n"}
