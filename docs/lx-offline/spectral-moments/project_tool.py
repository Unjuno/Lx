"""Use the same strict LX project compiler for spectral moments."""
from hashlib import sha256
from pathlib import Path
root = Path(__file__).resolve().parent
compiler = root.parent / "integration-project" / "project_tool.py"
code = compiler.read_bytes()
if len(code) > 16384 or sha256(code).hexdigest() != "e5fa6323eef760255a956870216c882297d9f7292011a24cbd6c94ffbdc7b23b":
    raise ValueError("unexpected LX project tool")
scope = {"__name__": "lx_shared_project_tool", "__file__": str(compiler)}
exec(compile(code, str(compiler), "exec"), scope)
scope.update(PARAM=root, MODEL_SHA="2bbf51c393b50ea41a03ff68b9e6d884ef8081d5f781896f654fc33dcc6a6b62",
             ORACLE_SHA="d0b8bd652c84a6690cab2d2355a680e4c2d97ac7c7708850770b0fca58f4c9ca")
if __name__ == "__main__":
    scope["main"]()
