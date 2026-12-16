"""Run the normal LX project preparer/certifier with the original graph Laplacian."""
from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parent
compiler = root.parent / "integration-project" / "project_tool.py"
code = compiler.read_bytes()
if len(code) > 16384 or sha256(code).hexdigest() != "e5fa6323eef760255a956870216c882297d9f7292011a24cbd6c94ffbdc7b23b":
    raise ValueError("unexpected shared LX project tool bytes")
scope = {"__name__": "lx_shared_project_tool", "__file__": str(compiler)}
exec(compile(code, str(compiler), "exec"), scope)
scope.update(PARAM=root,
             MODEL_SHA="d4d280dad75ac44bb510dc8f35c8202ad50c1901cac67a268ed6e3005eacc248",
             ORACLE_SHA="3d102bb5789c885730d95ea69a6d2596630ef138d5a859dc94c25a9fa8b4f4a0")
if __name__ == "__main__":
    scope["main"]()
