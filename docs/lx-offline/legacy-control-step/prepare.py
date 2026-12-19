from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from struct import pack
import sys
from zipfile import ZipFile, ZipInfo

WHEEL_SHA256 = "8f7b5c58f5ccd761a6c070e3dedceca4c53c7a9cf105fcc22caba7a67f99025a"
WHEEL_BYTES = 578274
META = ("control-0.10.2.dist-info/METADATA", "control-0.10.2.dist-info/WHEEL")
LICENSE = "control-0.10.2.dist-info/licenses/LICENSE"


def build_package(raw):
    if len(raw) != WHEEL_BYTES or sha256(raw).hexdigest() != WHEEL_SHA256:
        raise ValueError("wrong pinned source wheel")
    files = {}
    with ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        if len(names) != len(set(names)):
            raise ValueError("duplicate source names")
        for n in names:
            if (n.startswith("control/") and not n.startswith("control/tests/") and n.endswith(".py")) or n in META:
                files[n] = z.read(n)
        files[LICENSE + ".txt"] = z.read(LICENSE)  # same licensed text; allowed transport suffix
    ordered = sorted(files.items())
    if len(ordered) != 50 or max(len(data) for name, data in ordered) > 1048576:
        raise ValueError("unexpected file inventory")
    meta = {"schema":"lx.directory/v1",
            "files":[{"path":name,"bytes":len(data)} for name,data in ordered]}
    header = json.dumps(meta,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii")
    payload = b"LXDIR001"+pack(">I",len(header))+header+b"".join(data for _,data in ordered)
    if len(payload)>2*1024*1024:
        raise ValueError("directory dependency cap")
    return payload

MODULE = "lx_legacy_control_step"
DIRECTORY_SHA256 = "a0190f2642c55f5e4fb05836fe62d214c545a3f15a2ad1ffcb05fd1f6025e0ce"


def checked_wheel(path):
    with path.open("rb") as stream:
        raw = stream.read(WHEEL_BYTES+1)
    if len(raw)!=WHEEL_BYTES or sha256(raw).hexdigest()!=WHEEL_SHA256:
        raise ValueError("unexpected wheel")
    return raw


def build_project():
    raw = Path(__file__).with_name(MODULE + ".py").read_bytes()
    buf = BytesIO()
    info = ZipInfo(MODULE + ".py")
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    with ZipFile(buf, "w") as z:
        z.writestr(info, raw)
    return buf.getvalue()


def prepare(wheel):
    dependency = build_package(checked_wheel(wheel))
    if sha256(dependency).hexdigest() != DIRECTORY_SHA256:
        raise ValueError("unexpected directory dependency")
    project = build_project()
    manifest = {
        "schema": "lx.legacy-control-step-preparation/v1",
        "entry_module": MODULE,
        "project_id": sha256(project).hexdigest(), "project_bytes": len(project),
        "directory_dependency_id": DIRECTORY_SHA256, "directory_bytes": len(dependency),
        "wheel_sha256": WHEEL_SHA256,
        "scope": "local packaging only; no upload, job, or retention",
    }
    return project, dependency, manifest


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("wheel",type=Path)
    parser.add_argument("--write",type=Path,help="new isolated local directory, not an upload")
    args = parser.parse_args()
    project, dependency, manifest = prepare(args.wheel)
    output = json.dumps(manifest, sort_keys=True)
    if args.write:
        args.write.mkdir(mode=0o700)
        (args.write/"project.zip").write_bytes(project)
        (args.write/"directory.lxd").write_bytes(dependency)
        (args.write/"manifest.json").write_text(output+"\n",encoding="utf-8")
    print(output)
