"""Use the same strict LX project compiler for typed repairable reliability."""
from hashlib import sha256
from pathlib import Path
root = Path(__file__).resolve().parent
compiler = root.parent / "integration-project" / "project_tool.py"
code = compiler.read_bytes()
if len(code) > 16384 or sha256(code).hexdigest() != "e5fa6323eef760255a956870216c882297d9f7292011a24cbd6c94ffbdc7b23b":
    raise ValueError("unexpected LX project tool")
scope = {"__name__": "lx_shared_project_tool", "__file__": str(compiler)}
exec(compile(code, str(compiler), "exec"), scope)
scope.update(PARAM=root, MODEL_SHA="4f8f31372c97325da0609a7ce8102cddbc7309a0b29a78c58363b07a05e8a5ea",
             ORACLE_SHA="7411ce495dd1b0e1ba21868aa7cad1d11c6ac42fa3e1b528ac752479420cad2a")
if __name__ == "__main__":
    scope["main"]()
