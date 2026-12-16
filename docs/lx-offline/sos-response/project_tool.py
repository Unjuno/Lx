"""Run the normal LX project preparer/certifier with the digital SOS frequency response."""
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
             MODEL_SHA="2d177032b6b158dca9b4133cf94db998ef2aa524d6b7cea1882fd5ffbd806c94",
             ORACLE_SHA="336318df4d689411c791fb61d24c2cfec27e074debb47533adc4e058780de095")
if __name__ == "__main__":
    scope["main"]()
