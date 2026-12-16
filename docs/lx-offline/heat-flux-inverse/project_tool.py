"""Run the normal LX project preparer/certifier with the inverse surface-temperature calibration."""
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
             MODEL_SHA="99331c91e74a97f97b3afd69652323b0223daf097445ce16de0e9a0f3b16b9a3",
             ORACLE_SHA="051cc898409ffc9e49c17869a53844d288f77b1d566fe1f2921e59cbc3da075c")
if __name__ == "__main__":
    scope["main"]()
