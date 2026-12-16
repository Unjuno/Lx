"""Run the normal LX project preparer/certifier with the Kruskal–Wallis rank inference."""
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
             MODEL_SHA="4a74d54bea578d7da04dfa39afa4326c2552b8eec71c4c035eae0093dd673339",
             ORACLE_SHA="660c85ce30609355becbffb17fa5b84898ab2bd8a4950bdfab941f644aa7fa57")
if __name__ == "__main__":
    scope["main"]()
