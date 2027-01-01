#!/usr/bin/env python3
"""Verify one already-acquired public workflow as inert source. Never run it."""
import ast
import hashlib
import json
import sys
from pathlib import Path

SOURCE_BYTES = 178510
SOURCE_SHA256 = "8c673154964cf77170aaf6021fe7cef9218e8bbab242d04815cc588ff65d5b5e"
SOURCE_GIT_BLOB = "9c727788d615192b19248d257dcc2dfed7193669"
BRANCH = "lx/arrow20-sdk34-contained-genuine-configure-v2-7-1"
EMBEDDED = {
    "ADAPTER": (43023, "123c9dc58c7fffd388a95c72f759ea0e3e5eea143fa33ed03888e557a5c109ed"),
    "FAMILY": (21371, "56ccf0f3ea6fc452ed948ba250412c0228244b225761b14c9eab60e8756b03a8"),
    "INVENTORY": (34990, "be3d9b45fecb597888c38bdb729279d0dadda8de25c98df573da2720b624287e"),
}

def verify(raw):
    if type(raw) is not bytes or len(raw) != SOURCE_BYTES:
        raise ValueError("source-length")
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("source-sha256")
    git = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
    if git != SOURCE_GIT_BLOB:
        raise ValueError("source-git-blob")
    text = raw.decode("utf8", "strict")
    begin = "<<'PYTHON' 2>/dev/null\n"
    end = "\n          PYTHON\n"
    if text.count(begin) != 1 or text.count(end) != 1:
        raise ValueError("exact-heredoc")
    block = text.split(begin, 1)[1].split(end, 1)[0]
    lines = block.split("\n")
    if not all(l.startswith("          ") for l in lines):
        raise ValueError("controller-indent")
    controller = "\n".join(l[10:] for l in lines) + "\n"
    tree = ast.parse(controller, filename="<inert-public-controller>")
    compile(tree, "<inert-public-controller>", "exec")
    keys = {k + suffix for k in EMBEDDED for suffix in ("_SOURCE", "_PIN")}
    vals = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            k = n.targets[0].id
            if k in keys:
                if k in vals:
                    raise ValueError("duplicate-embedded")
                vals[k] = ast.literal_eval(n.value)
    if set(vals) != keys:
        raise ValueError("embedded-roster")
    for k, expected in EMBEDDED.items():
        body = vals[k + "_SOURCE"].encode("utf8")
        if (len(body), hashlib.sha256(body).hexdigest()) != expected or tuple(vals[k + "_PIN"]) != expected:
            raise ValueError("embedded-pin")
        compile(body, "<inert-embedded-" + k + ">", "exec")
    if controller.count("contained-configure-family-RC1-diagnostic") != 1:
        raise ValueError("diagnostic-hook")
    if text.count(BRANCH) != 4:
        raise ValueError("dedicated-branch")
    return {"sourceOnly": True, "sourceBytes": SOURCE_BYTES, "sourceSHA256": SOURCE_SHA256,
            "sourceGitBlob": SOURCE_GIT_BLOB, "embeddedPins": EMBEDDED, "actorStarts": 0}

def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify-workflow-source.py <exact public workflow file>")
    path = Path(sys.argv[1])
    if not path.is_file() or path.stat().st_size != SOURCE_BYTES:
        raise SystemExit("source-length")
    with path.open("rb") as f:
        raw = f.read(SOURCE_BYTES + 1)
    print(json.dumps(verify(raw), sort_keys=True))

if __name__ == "__main__":
    main()
