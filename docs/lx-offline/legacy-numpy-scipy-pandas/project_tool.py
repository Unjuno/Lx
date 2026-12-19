"""Prepare/certify the single immutable legacy LX example without networking."""
from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parent
compiler = root.parent / "integration-project" / "project_tool.py"
code = compiler.read_bytes()
if len(code) > 16384 or sha256(code).hexdigest() != "e5fa6323eef760255a956870216c882297d9f7292011a24cbd6c94ffbdc7b23b":
    raise ValueError("unexpected LX project tool")
scope = {"__name__": "lx_shared_project_tool", "__file__": str(compiler)}
exec(compile(code, str(compiler), "exec"), scope)
scope.update(
    PARAM=root,
    MODEL_SHA="5ca3858f395e18606c15646c76ab934367d74d48f09bcc774c3667ecf87f508e",
    ORACLE_SHA="ce58e035a15bade075620c50be938ef49da6d7a617c1dbdbcd4e5fc070a6d5be",
)
shared_prepare = scope["prepare"]
INPUT_SHA256 = "c3cb58b3f8db4cdd00280a6448ed94600283f376c11e4dbccc024e7654b120ed"
PROJECT_ID = "0666e8abfd6e47612e336355d1ae6687899b5bd1c572d9a3f7ab9f1e9b1df4a2"


def prepare(data, request_id, runtime_build):
    if sha256(data).hexdigest() != INPUT_SHA256:
        raise ValueError("expected the fixed original fixture bytes")
    packed = shared_prepare(data, request_id, runtime_build)
    if len(packed[0]) != 4346 or packed[1]["project_id"] != PROJECT_ID:
        raise ValueError("unexpected immutable project")
    return packed


scope["prepare"] = prepare
if __name__ == "__main__":
    scope["main"]()
