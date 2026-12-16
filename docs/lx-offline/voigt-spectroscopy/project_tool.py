"""Use the same strict LX project compiler for Voigt spectral line."""
from hashlib import sha256
from pathlib import Path
root = Path(__file__).resolve().parent
compiler = root.parent / "integration-project" / "project_tool.py"
code = compiler.read_bytes()
if len(code) > 16384 or sha256(code).hexdigest() != "e5fa6323eef760255a956870216c882297d9f7292011a24cbd6c94ffbdc7b23b":
    raise ValueError("unexpected LX project tool")
scope = {"__name__": "lx_shared_project_tool", "__file__": str(compiler)}
exec(compile(code, str(compiler), "exec"), scope)
scope.update(PARAM=root, MODEL_SHA="2379553280d871d6f7a7113e235e12faae9cbc350035b4612935cf11365cc399",
             ORACLE_SHA="7ca95d90e842c69c443c865939121f604e264de2e35a8e0c18f2566605e2657c")
if __name__ == "__main__":
    scope["main"]()
