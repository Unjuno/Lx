"""Run the normal LX project preparer/certifier with the stiff ODE restart."""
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
             MODEL_SHA="fdce77a3aea26caf5cd560b064bab9bf0764250b6904afd0009dc960ee81bbc7",
             ORACLE_SHA="311d0b16c9fea5e936ba853d2a27a5c5b4d9ee77e95dce0720ffad179534d9d7")
if __name__ == "__main__":
    scope["main"]()
