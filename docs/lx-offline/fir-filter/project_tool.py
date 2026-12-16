"""Run the normal LX project preparer/certifier with the scalar-denominator FIR filtering."""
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
             MODEL_SHA="4e298755fe9712b5491eb50bc4a6fb91dd556d268caaf0dfbca269e259dcd4c4",
             ORACLE_SHA="96b80f526dbbfe8353c5a0722b5c7eafb90dd5312a15d3786f48daad947c2269")
if __name__ == "__main__":
    scope["main"]()
