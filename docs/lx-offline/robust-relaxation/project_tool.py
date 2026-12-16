"""Run the normal LX project preparer/certifier with the robust thermal relaxation fit."""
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
             MODEL_SHA="8fe2fbee586abb625f9a1868ca84a1557f327ad9c250328fd0975058cd418ecd",
             ORACLE_SHA="ece0aa821086ac18991250313eedba2c74faf9f18031aea9563e88a524d325f9")
if __name__ == "__main__":
    scope["main"]()
