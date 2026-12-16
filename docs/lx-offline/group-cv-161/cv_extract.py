"""Extract only original, byte-identical sklearn 1.6.1 CV splitters."""
import ast
from hashlib import sha1,sha256
from pathlib import Path

SOURCE="sklearn/model_selection/_split.py"
BLOB="1efd7c2a3122f002e1e8e0250210556d56bcda23"
SHA="535814f853167607c7017bff41a036d8636ef597c7c61f832f208e5d7dd84fb2"


def select(root):
    raw=(Path(root)/SOURCE).read_bytes()
    if (sha256(raw).hexdigest()!=SHA or
            sha1(b"blob %d\x00"%len(raw)+raw).hexdigest()!=BLOB):
        raise ValueError("wrong upstream splitter")
    lines=raw.splitlines(keepends=True)
    found={n.name:n for n in ast.parse(raw).body if isinstance(n,(ast.ClassDef,ast.FunctionDef))}
    names=("_UnsupportedGroupCVMixin","GroupsConsumerMixin","BaseCrossValidator","_BaseKFold",
           "KFold","GroupKFold","_pprint","_build_repr")
    imports=b"""import numbers
import warnings
from abc import ABCMeta, abstractmethod
from inspect import signature
import numpy as np
from ..utils import check_random_state, metadata_routing
from ..utils.metadata_routing import _MetadataRequester
from ..utils.validation import _num_samples, check_array, indexable

"""
    chunks=[]
    for name in names:
        n=found[name]
        start=min([n.lineno]+[d.lineno for d in n.decorator_list])
        chunks.append(b"".join(lines[start-1:n.end_lineno]))
    out=imports+b"\n\n".join(chunks)+b"\n"
    ast.parse(out)
    return out
