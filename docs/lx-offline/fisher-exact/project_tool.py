"""Run the normal LX project preparer/certifier with the bounded Fisher exact inference."""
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
             MODEL_SHA="c4f458d0924bc4a26383207c7cabe097e032dc93b67fbf5d36c526ba4f38d394",
             ORACLE_SHA="31739f3c316cd092a0ec7c300fc0e4aa633d681c3b5564be97a202093abaa7bc")
if __name__ == "__main__":
    scope["main"]()
