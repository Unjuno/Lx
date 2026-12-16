"""Validate the exact guarded import and sequential-handle path without running Wasm."""
import ast
from builtins import __import__ as normal_import
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile
import sys

MODULES=("pandas/io/common.py","pandas/io/parsers/readers.py","pandas/io/excel/_openpyxl.py")


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def guarded_import(missing):
    def fake(name,*args,**kwargs):
        if name=="mmap" and missing:
            raise ModuleNotFoundError("mmap not present",name="mmap")
        return normal_import(name,*args,**kwargs)
    return fake


def test(original,repaired):
    changed=set()
    with ZipFile(original) as old, ZipFile(repaired) as new:
        base={p for p in old.namelist()}
        result={p for p in new.namelist()}
        check(base-result=={m+"c" for m in MODULES} and result-base==set(MODULES),"scope")
        for n in base&result:
            check(old.read(n)==new.read(n),"unchanged member differs")
        for n in MODULES:
            code=ast.parse(new.read(n),filename=n)
            found=[t for t in code.body if isinstance(t,ast.Try) and
                   isinstance(t.body[0],ast.Import) and any(x.name=="mmap" for x in t.body[0].names)]
            check(len(found)==1,"bounded lazy guard")
            for absent in (True,False):
                bi=dict(vars(sys.modules["builtins"]),__import__=guarded_import(absent))
                ns={"__builtins__":bi}
                exec(compile(ast.Module(found,[]),n,"exec"),ns)
                check((ns["mmap"] is None)==absent,"mmap availability")
            changed.add(n)
        common=ast.parse(new.read(MODULES[0]),filename=MODULES[0])
        defs=[n for n in common.body if isinstance(n,ast.FunctionDef) and n.name=="_maybe_memory_map"]
        check(len(defs)==1,"guarded reader")
        nodes=[ast.ImportFrom("__future__",[ast.alias("annotations")],0),*defs]
        namespace={"mmap":None}
        exec(compile(ast.fix_missing_locations(ast.Module(nodes,[])),MODULES[0],"exec"),namespace)
        reader=namespace["_maybe_memory_map"]
        handle=io.BytesIO(b"ordinary bytes")
        check(reader(handle,False)==(handle,False,[]),"default handle semantics")
        try:
            reader(handle,True)
        except NotImplementedError as e:
            check(str(e)=="memory_map=True requires mmap","explicit refusal")
        else:
            raise AssertionError("missing mmap not refused")
    return dict(original_members=len(base),retained_bytes=len(base&result),changed_modules=len(changed),
                regular_byte_reader=True,mmap_explicitly_refused=True,instances=0)


if __name__=="__main__":
    print(json.dumps(test(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True))
