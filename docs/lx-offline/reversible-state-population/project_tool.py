"""Use the same strict LX project compiler for reversible state occupation."""
from hashlib import sha256
from pathlib import Path
root = Path(__file__).resolve().parent
compiler = root.parent / "integration-project" / "project_tool.py"
code = compiler.read_bytes()
if len(code) > 16384 or sha256(code).hexdigest() != "e5fa6323eef760255a956870216c882297d9f7292011a24cbd6c94ffbdc7b23b":
    raise ValueError("unexpected LX project tool")
scope = {"__name__": "lx_shared_project_tool", "__file__": str(compiler)}
exec(compile(code, str(compiler), "exec"), scope)
scope.update(PARAM=root, MODEL_SHA="59a55de5235b1795c5d839b72bded7720b0a7c4769d9eda8c6ea452cdfa9ba2d",
             ORACLE_SHA="42376296d18a1e20e1c2656804765247ca0ee5e73022d027e8cc4d613b034ada")
if __name__ == "__main__":
    scope["main"]()
