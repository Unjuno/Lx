"""Use the same strict LX project compiler for bounded sensitivity."""
from hashlib import sha256
from pathlib import Path
root = Path(__file__).resolve().parent
compiler = root.parent / "integration-project" / "project_tool.py"
code = compiler.read_bytes()
if len(code) > 16384 or sha256(code).hexdigest() != "e5fa6323eef760255a956870216c882297d9f7292011a24cbd6c94ffbdc7b23b":
    raise ValueError("unexpected LX project tool")
scope = {"__name__": "lx_shared_project_tool", "__file__": str(compiler)}
exec(compile(code, str(compiler), "exec"), scope)
scope.update(PARAM=root, MODEL_SHA="1b72b5339392512d65cb29f63392d2d1aeafb78524691777e5334c385a0e6c91",
             ORACLE_SHA="eadcaed542698dff6ffeaa5755a1f4aaa44629d75706f74407a4e5df399b69e6")
if __name__ == "__main__":
    scope["main"]()
