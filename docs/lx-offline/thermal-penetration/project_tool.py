"""Use the same strict LX project compiler for transient conduction."""
from hashlib import sha256
from pathlib import Path
root = Path(__file__).resolve().parent
compiler = root.parent / "integration-project" / "project_tool.py"
code = compiler.read_bytes()
if len(code) > 16384 or sha256(code).hexdigest() != "e5fa6323eef760255a956870216c882297d9f7292011a24cbd6c94ffbdc7b23b":
    raise ValueError("unexpected LX project tool")
scope = {"__name__": "lx_shared_project_tool", "__file__": str(compiler)}
exec(compile(code, str(compiler), "exec"), scope)
scope.update(PARAM=root, MODEL_SHA="39a9c150a685fb81831551b81bf40077a2adf10e5342b003671dbb8362ce00ca",
             ORACLE_SHA="3b8b9093c003335a8ea2122570be165ebab786623c17acf21c97c342dae880a3")
if __name__ == "__main__":
    scope["main"]()
