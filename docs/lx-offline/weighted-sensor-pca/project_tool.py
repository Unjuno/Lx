"""Use the same strict LX project compiler for weighted sensor PCA."""
from hashlib import sha256
from pathlib import Path
root = Path(__file__).resolve().parent
compiler = root.parent / "integration-project" / "project_tool.py"
code = compiler.read_bytes()
if len(code) > 16384 or sha256(code).hexdigest() != "e5fa6323eef760255a956870216c882297d9f7292011a24cbd6c94ffbdc7b23b":
    raise ValueError("unexpected LX project tool")
scope = {"__name__": "lx_shared_project_tool", "__file__": str(compiler)}
exec(compile(code, str(compiler), "exec"), scope)
scope.update(PARAM=root, MODEL_SHA="733820729f1f9c969433c2b4384a749f24af15ac7020070c53f2eb38f3a9da1e",
             ORACLE_SHA="be50b1d44911d69ee218d5faf994bfa117c5406eb93815b973fbfa4d2e0135d7")
if __name__ == "__main__":
    scope["main"]()
