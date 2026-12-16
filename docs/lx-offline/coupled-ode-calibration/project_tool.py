"""Run the normal LX project preparer/certifier with the coupled ODE calibration."""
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
             MODEL_SHA="b39c2325ff670b152d9541a7abf0302663df39b0ec687550d3e75672233099f4",
             ORACLE_SHA="bb9caf7e96af1798b4a4802749296d9baf977c8cbce3c485da9b81ab23e66949")
if __name__ == "__main__":
    scope["main"]()
