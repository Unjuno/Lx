"""Use the same strict LX project compiler for spectral unmixing."""
from hashlib import sha256
from pathlib import Path
root = Path(__file__).resolve().parent
compiler = root.parent / "integration-project" / "project_tool.py"
code = compiler.read_bytes()
if len(code) > 16384 or sha256(code).hexdigest() != "e5fa6323eef760255a956870216c882297d9f7292011a24cbd6c94ffbdc7b23b":
    raise ValueError("unexpected LX project tool")
scope = {"__name__": "lx_shared_project_tool", "__file__": str(compiler)}
exec(compile(code, str(compiler), "exec"), scope)
scope.update(PARAM=root, MODEL_SHA="800764e2efb6d20d92356498360eb26ee84620a0449861d14bf9ffda0ea965ff",
             ORACLE_SHA="1fa4ec1f97da7ddc03340bf0d151e6b742bddfbfed35fee311fdee76a9cfae3e")
if __name__ == "__main__":
    scope["main"]()
