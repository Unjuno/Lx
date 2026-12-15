import ast, hashlib, sys
from pathlib import Path

def fetch(file, sha):
    data=Path(file).read_bytes()
    assert hashlib.sha1(b"blob %d\0"%len(data)+data).hexdigest()==sha
    return data.decode()

def block(s, name):
    return ast.get_source_segment(s,next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name==name))

layout=fetch("layouts.upstream.py","1bf0feeed362b56b94ca0c997aa13890cf05068c")
utils=fetch("utils.upstream.py","5d1f633dcd363d2885689c18ecf0d906880dc8fc")
source="import numpy as np\n"
source+="\ndef tqdm(it, **kwargs): return it\n"
for name in ("clip","rdist","_optimize_layout_euclidean_single_epoch","optimize_layout_euclidean"):
    s=block(layout,name).replace("numba.prange(","range(")
    s=s.replace("_get_optimize_layout_euclidean_single_epoch_fn(parallel)","_optimize_layout_euclidean_single_epoch")
    source+=s+"\n\n"
s=block(utils,"tau_rand_int").replace("return state[0] ^ state[1] ^ state[2]","val = int(state[0] ^ state[1] ^ state[2]) & 0xffffffff\n    return (val ^ 0x80000000) - 0x80000000")
source+=s+"\n"
Path("layout_port.py").write_text(source)
