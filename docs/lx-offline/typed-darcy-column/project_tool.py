"""Use the same strict LX project compiler for typed Darcy column."""
from hashlib import sha256
from pathlib import Path
root = Path(__file__).resolve().parent
compiler = root.parent / "integration-project" / "project_tool.py"
code = compiler.read_bytes()
if len(code) > 16384 or sha256(code).hexdigest() != "e5fa6323eef760255a956870216c882297d9f7292011a24cbd6c94ffbdc7b23b":
    raise ValueError("unexpected LX project tool")
scope = {"__name__": "lx_shared_project_tool", "__file__": str(compiler)}
exec(compile(code, str(compiler), "exec"), scope)
scope.update(PARAM=root, MODEL_SHA="07bb6ffe96e79250b53db2bd9941d045f4119929f1d1f4dc9d6ea284f18dc8e2",
             ORACLE_SHA="b628ab673e7a21e65bcbcc37c8180b2a006951c83fbf70b21249890dc4cf2c18")
if __name__ == "__main__":
    scope["main"]()
