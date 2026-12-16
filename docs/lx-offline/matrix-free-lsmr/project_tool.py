"""Run the normal LX project preparer/certifier with the original matrix-free LSMR reconstruction."""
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
             MODEL_SHA="de1c2cd447f115d0a453233ac86f6d4a3d6b5f983e225c19a4a2ce9ceb03f241",
             ORACLE_SHA="d10d3d6f5da3076beb675cfe7e06616ff02f4bfa365a7b6f5b2f361dcf9e335b")
if __name__ == "__main__":
    scope["main"]()
