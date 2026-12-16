import hashlib
from pathlib import Path
P="sklearn/cross_decomposition/_pls.py"
def closure(root):
    b=(Path(root)/P).read_bytes()
    if hashlib.sha1(b"blob %d\0"%len(b)+b).hexdigest()!="affc9f8f96c02867c867cc254dd2d5360af21ac6":
        raise ValueError("wrong sklearn 1.6.1 _pls.py")
    return {P:b,"sklearn/cross_decomposition/__init__.py":b"from ._pls import PLSRegression\n"}
