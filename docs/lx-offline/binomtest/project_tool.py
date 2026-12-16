"""Run the normal LX project preparer/certifier with the exact binomial inference."""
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
             MODEL_SHA="8d58d9cf3ab6fec62bdf04e11cacc5f60e619d01f860fb27a7bda1bfb4047539",
             ORACLE_SHA="5b8441d793a89e34df3bad89fdf8e2d43d1391554ffdeee91f9e9da6dabde897")
if __name__ == "__main__":
    scope["main"]()
