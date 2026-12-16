"""Run the normal LX project preparer/certifier with the two-cohort right-censored log-rank."""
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
             MODEL_SHA="9e87fe7f70b74cb7f11ef8bc41f9c60f971ebe9e73411cad2e25c61dcda3cbb2",
             ORACLE_SHA="6c373cf737d040c5b51d5cd0d54cde3db69a27739e89602a89bd2261ba451e9b")
if __name__ == "__main__":
    scope["main"]()
