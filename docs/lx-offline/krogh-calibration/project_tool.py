"""Run the normal LX project preparer/certifier with the Krogh/Hermite calibration."""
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
             MODEL_SHA="bde934aebc608208bde5fd5d65c2e69e236fe78f1ef06e7da5c860971c53dd02",
             ORACLE_SHA="b201ab20ff533467f39a58a61f3cccfa84eea59d9d12bf37c5b22558b0e022b3")
if __name__ == "__main__":
    scope["main"]()
