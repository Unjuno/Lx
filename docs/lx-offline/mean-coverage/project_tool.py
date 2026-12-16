"""Run the normal LX project preparer/certifier with the mean interval coverage audit."""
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
             MODEL_SHA="eb5373213c09eeca8365aa35488bdc71b77f4a7d043378f1e0432f1363cc2100",
             ORACLE_SHA="91785a6c4f051e43a5d64667ddf91dc0f77cfbd5773566ab53660a05daf8fdaf")
if __name__ == "__main__":
    scope["main"]()
