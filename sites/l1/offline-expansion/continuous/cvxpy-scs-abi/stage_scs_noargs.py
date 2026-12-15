"""Stage exactly three callback signature corrections in a separate SCS intake."""
import hashlib,json,re,shutil,sys
from pathlib import Path

PREVIOUS="d3e832103b7650e972b237d069d8d7b913c0902692e41c2fe8d37521d23f482d"
NAMES=("version","sizeof_int","sizeof_float")
MEMBER="wrapper/scs/scsmodule.h"
def sha(x):return hashlib.sha256(x).hexdigest()
def patch(old):
    if sha(old)!=PREVIOUS:raise ValueError("wrong signal-only input")
    new=old
    for n in NAMES:
        start=("static PyObject *"+n+"(PyObject *self").encode()
        a,b=start+b") {",start+b", PyObject *unused) {"
        if new.count(a)!=1 or new.count(b):raise ValueError(n)
        new=new.replace(a,b,1)
        if not re.search(rb'\(PyCFunction\)'+n.encode()+rb', METH_NOARGS',new):raise ValueError(n)
    restored=new
    for n in NAMES:
        start=("static PyObject *"+n+"(PyObject *self").encode()
        restored=restored.replace(start+b", PyObject *unused) {",start+b") {",1)
    assert restored==old
    return new
if __name__=="__main__":
    src,fresh=map(Path,sys.argv[1:])
    original=(src/MEMBER).read_bytes()
    modified=patch(original)
    shutil.copytree(src,fresh)
    dst=fresh/MEMBER
    dst.write_bytes(modified)
    proof=dict(profile="three callback declarations only; no numeric or signal policy changes",
               callbacks=list(NAMES),before=sha(original),after=sha(modified))
    (fresh/"scs-noargs-stage.json").write_text(json.dumps(proof,indent=2)+"\n")
    print(json.dumps(proof))
