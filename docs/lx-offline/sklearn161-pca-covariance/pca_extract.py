"""Extract original PCA 1.6.1; defer imports of unused optional solvers."""
import ast
from hashlib import sha1,sha256
from pathlib import Path
PINS = {
  "sklearn/decomposition/_pca.py": [
    "f8882a7a6b5d6013140938392653c6b3130d328c",
    "ed32a64c4d551016e7b029338a10c2b9f7e4e585b93f8495f0422c2d55eb5828"
  ],
  "sklearn/decomposition/_base.py": [
    "13202d56c50f41a27c9e76ea5af7ea94c2be613b",
    "9ef7cf7c2e2eadb70d23447d7cc7c404cf4517a9fdb3f48e5b0c7334d41c5b24"
  ]
}

def patch(root):
    data={}
    for n,(git,pin) in PINS.items():
        raw=(Path(root)/n).read_bytes()
        if sha256(raw).hexdigest()!=pin or sha1(b"blob %d\x00"%len(raw)+raw).hexdigest()!=git:
            raise ValueError("wrong upstream path: "+n)
        if n.endswith("/_pca.py"):
            moves={
                "_assess_dimension":[b"from scipy.special import gammaln"],
                "_fit_truncated":[b"from scipy.sparse.linalg import svds",
                                  b"from ..utils._arpack import _init_arpack_v0",
                                  b"from ..utils.sparsefuncs import _implicit_column_offset, mean_variance_axis"]
            }
            lines=raw.splitlines(keepends=True)
            edits=[]
            for node in ast.walk(ast.parse(raw)):
                if isinstance(node,ast.FunctionDef) and node.name in moves:
                    first=node.body[0]
                    assert isinstance(first,ast.Expr) and isinstance(first.value,ast.Constant)
                    indent=b" "*(node.col_offset+4)
                    edits.append((first.end_lineno, [indent+x+b"\n" for x in moves[node.name]]))
            assert len(edits)==2
            for pos,added in sorted(edits,reverse=True):
                lines[pos:pos]=added
            for imports in moves.values():
                for stmt in imports:
                    lines.remove(stmt+b"\n")
            raw=b"".join(lines)
            ast.parse(raw)
        data[n]=raw
    data["sklearn/decomposition/__init__.py"]=b"from ._pca import PCA\n"
    return data
