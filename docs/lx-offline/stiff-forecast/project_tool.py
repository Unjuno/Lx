"""Run the normal LX project preparer/certifier with the stiff thermal forecast."""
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
             MODEL_SHA="89efdafdda3cd2fa0c820be470f276858513f5e49decbe154c70ed493f0f34b4",
             ORACLE_SHA="9f567116bd8f78205b51ec33479accb247616eee76b31f093dd3d9184bce4b50")
if __name__ == "__main__":
    scope["main"]()
