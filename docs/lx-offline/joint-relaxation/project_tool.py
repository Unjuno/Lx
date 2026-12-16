"""Run the normal LX project preparer/certifier with the joint thermal relaxation fit."""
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
             MODEL_SHA="ed9a4ab4ee5a35edee8b8aa9baac885e925190cd076cfae99a7949d870ef65a7",
             ORACLE_SHA="d3a5b69a7e850145db3fbf1fc25a9d80887ce75ec8ecf10022393c33c34bef26")
if __name__ == "__main__":
    scope["main"]()
