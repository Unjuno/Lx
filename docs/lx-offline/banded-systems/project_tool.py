"""Use the same strict LX project compiler for banded linear systems."""
from hashlib import sha256
from pathlib import Path
root = Path(__file__).resolve().parent
compiler = root.parent / "integration-project" / "project_tool.py"
code = compiler.read_bytes()
if len(code) > 16384 or sha256(code).hexdigest() != "e5fa6323eef760255a956870216c882297d9f7292011a24cbd6c94ffbdc7b23b":
    raise ValueError("unexpected LX project tool")
scope = {"__name__": "lx_shared_project_tool", "__file__": str(compiler)}
exec(compile(code, str(compiler), "exec"), scope)
scope.update(PARAM=root, MODEL_SHA="4f0be23eae8c982c7abe3a8d0753bf90fbc47c670f7c0137832d26302db6ce75",
             ORACLE_SHA="29dd3a7a756a0a93bc570469229461a6d8a27f13e5751a3c93bbe660bee62e55")
if __name__ == "__main__":
    scope["main"]()
