"""Add upstream supervised cluster scoring to the pinned LX classical project."""
import argparse
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pack_lx_project as lx

PINS = "db582439ca289c96a09cbf752a4d0438b3f15c3e9bb697b6d5eb30aecd68d983"
FIXTURE = "f408cadbe7ce1dd94a5ddcc8ca1aeae6de4124205cec19a78aec664d427ff4bd"
CLASSICAL = "09cd8e03b66d7dfb5995051e4ff8024f79383311efb7e5ff108912a3a2017f8d"
EXPORTED = b"adjusted_rand_score, fowlkes_mallows_score, pair_confusion_matrix, rand_score"


def build(root, original):
    project = lx.members(original, CLASSICAL)
    for name, pin in json.loads(lx.load(HERE / "scores-pins.json", PINS)).items():
        raw = lx.load(root / name, pin["sha256"])
        if sha1(b"blob %d\0" % len(raw) + raw).hexdigest() != pin["git_blob"]:
            raise ValueError(name)
        if name.endswith("__init__.py"):
            raw = raw.split(b"from ._bicluster", 1)[0]
            project[name] = raw + b"from ._supervised import contingency_matrix, " + EXPORTED + b"\n"
        else:
            # Keep these 1.6.1 source ranges, including their public decorators.
            # No adjusted mutual information or its optional native dependency.
            lines = raw.splitlines(keepends=True)
            project[name] = b"".join(lines[:21] + lines[22:70] +
                                     lines[86:452] + lines[1173:1259])
    project["sklearn/metrics/__init__.py"] += b"from .cluster import " + EXPORTED + b"\n"
    project["scores_fixture.py"] = lx.load(HERE / "scores_fixture.py", FIXTURE)
    return lx.encode(project)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "project", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    data = build(args.root, args.project)
    with ZipFile(BytesIO(data)) as z:
        if z.testzip() is not None or len(z.namelist()) != 48:
            raise ValueError("invalid scoring archive")
    with args.output.open("xb") as f:
        f.write(data)
    print(json.dumps({"bytes": len(data), "sha256": sha256(data).hexdigest(),
                      "guest_count": 0, "hosted": False}))
