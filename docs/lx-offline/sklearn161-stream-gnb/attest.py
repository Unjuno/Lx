"""Confirm exact upstream GaussianNB class (including partial_fit)."""
from pathlib import Path
from hashlib import sha256,sha1
import ast
SRC_SHA="02f86c5df52b5908f20580f64b3862eb5d2915392cb0ddd542a155c255581648"
SRC_BLOB="0bb2daab25d0b43f584527e6a588cb567fa92bbd"
BASE_SHA="2af04af8d69c91d488212aa69179fc2a55950fcf1510fe4ea25c866d9b64cb1c"
def audit_bytes(root,prior):
    raw=(Path(root)/"sklearn/naive_bayes.py").read_bytes()
    assert sha1(b"blob %d\x00"%len(raw)+raw).hexdigest()==SRC_BLOB and sha256(raw).hexdigest()==SRC_SHA
    assert sha256(prior).hexdigest()==BASE_SHA
    def class_bytes(data,name):
        c=next(x for x in ast.parse(data).body if isinstance(x,ast.ClassDef) and x.name==name)
        return b"".join(data.splitlines(keepends=True)[c.lineno-1:c.end_lineno])
    for name in ("_BaseNB","GaussianNB"):
        assert class_bytes(raw,name)==class_bytes(prior,name)
