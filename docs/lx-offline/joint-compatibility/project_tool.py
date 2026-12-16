"""Run the normal LX project preparer/certifier with the joint-fit compatibility check."""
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
             MODEL_SHA="c2a39638250a816ca185ed4233c0eb5fdbc807c911103527b35d44bb12e04c5b",
             ORACLE_SHA="db25ce5fdffdacd0241d5466afbb254dafe5503de98c61bd55d6a98774e0e26c")
if __name__ == "__main__":
    scope["main"]()
