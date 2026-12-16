"""Run the normal LX project preparer/certifier with the Gaussian risk model."""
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
             MODEL_SHA="9ad8593c541e5eaca76b7b4bc77c3ceaae86a8ff8d3cc335d68d6f2e54a77126",
             ORACLE_SHA="8992883a06ad1a59828611cdeb3fd4018d6d60e162792bd9217b281758082eaf")
if __name__ == "__main__":
    scope["main"]()
