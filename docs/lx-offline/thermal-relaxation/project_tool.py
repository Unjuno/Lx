"""Run the normal LX project preparer/certifier with the thermal relaxation fit."""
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
             MODEL_SHA="2e1029ab08fc0a6a29612f4466d096aafa53127685ac18e26b8fba6042a60811",
             ORACLE_SHA="7b1b7734e5ce3dd8a6389198325d0833f6846aa9fbc936d32a09eb1d825d454d")
if __name__ == "__main__":
    scope["main"]()
