"""Run the normal LX project preparer/certifier with the right-censored Kaplan–Meier."""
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
             MODEL_SHA="3646d3811afcaec40ead2fa309782a83d853fa003f6c63a822298ddb4a3523fe",
             ORACLE_SHA="9a66d3316e08845a9dcdf489bf9f2860f89bc64269c927944348812adc462421")
if __name__ == "__main__":
    scope["main"]()
