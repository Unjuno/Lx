"""Build separate offline LX candidates from reviewed, pinned Git releases."""
import argparse
import hashlib
import io
import json
import pathlib
import re
import subprocess
import zipfile
import zlib

HERE = pathlib.Path(__file__).resolve().parent
PIN = re.compile(r"[a-f0-9]{40}")
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
PATH = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*")
CAP = 256 * 1024
EXPANDED_CAP = 2 * 1024 * 1024


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def path_ok(value):
    return isinstance(value, str) and PATH.fullmatch(value) and not any(
        part in (".", "..") for part in value.split("/")
    )


def bundle(spec, repo, out):
    name, commit = spec["name"], spec["commit"]
    if not NAME.fullmatch(name) or not PIN.fullmatch(commit):
        raise ValueError("invalid release pin")
    if git(repo, "rev-parse", "HEAD").decode().strip() != commit:
        raise ValueError("checkout is not the pinned release commit")
    source, licenses = spec["source"], spec["licenses"]
    if not licenses or not all(path_ok(p) for p in [source, *licenses]):
        raise ValueError("invalid exact source/license paths")
    source_exists, seen_licenses = False, set()
    entries, manifest, total = {}, {}, 0
    for line in git(repo, "ls-tree", "-rz", "--full-tree", commit, "--",
                    source, *licenses).split(b"\0"):
        if not line:
            continue
        raw, raw_path = line.split(b"\t", 1)
        actual = raw_path.decode("ascii")
        mode, kind, oid = raw.decode("ascii").split()
        if actual in licenses:
            dest = "licenses/" + name + "/" + pathlib.PurePosixPath(actual).name + ("" if actual.endswith(".txt") else ".txt")
            seen_licenses.add(actual)
        elif actual == source or actual.startswith(source + "/"):
            # This is an import-oriented snapshot, not a wheel installer.
            if not actual.endswith((".py", ".pyi", "/py.typed")):
                continue
            root = pathlib.PurePosixPath(source).parent
            dest = pathlib.PurePosixPath(actual).relative_to(root).as_posix()
            source_exists = source_exists or actual.endswith(".py")
        else:
            raise ValueError("unexpected source entry")
        if mode not in ("100644", "100755") or kind != "blob" or not path_ok(dest) or dest in entries:
            raise ValueError("nonregular or conflicting selected entry")
        size = int(git(repo, "cat-file", "-s", oid))
        if len(entries) >= 256 or size + total > EXPANDED_CAP:
            raise ValueError("expanded archive bound exceeded")
        blob = git(repo, "cat-file", "blob", oid)
        if len(blob) != size or hashlib.sha1(b"blob " + str(size).encode() + b"\0" + blob).hexdigest() != oid:
            raise ValueError("source blob identity mismatch")
        total += size
        entries[dest] = blob
        manifest[dest] = {"git_blob": oid, "sha256": sha(blob), "bytes": size}
    if not source_exists or seen_licenses != set(licenses):
        raise ValueError("source closure or license missing")
    def pack(method):
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w", allowZip64=False) as z:
            for key, value in sorted(entries.items()):
                info = zipfile.ZipInfo(key, (1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, value, compress_type=method,
                           compresslevel=9 if method == zipfile.ZIP_DEFLATED else None)
        return output.getvalue()
    raw = pack(zipfile.ZIP_STORED)
    kind = "stored"
    if len(raw) > CAP:
        raw = pack(zipfile.ZIP_DEFLATED)
        kind = "deflate"
    if len(raw) > CAP:
        raise ValueError("compressed candidate exceeds the 256 KiB offline intake limit")
    with zipfile.ZipFile(io.BytesIO(raw)) as zipped:
        if zipped.namelist() != sorted(entries) or zipped.testzip() is not None or any(
            zipped.read(key) != val for key, val in entries.items()
        ):
            raise ValueError("archive byte readback mismatch")
    out.mkdir(exist_ok=True, parents=True)
    with (out / (name + ".zip")).open("xb") as f:
        f.write(raw)
    return {"name": name, "version": spec["version"], "commit": commit,
            "status": "prepared_source_only", "scope": "source bytes and ZIP verified; no import/runtime/hosted/wheel claim",
            "source_tree": source, "license_paths": licenses, "zip_bytes": len(raw),
            "zip_sha256": sha(raw), "compression": kind,
            "zlib_runtime": zlib.ZLIB_RUNTIME_VERSION if kind == "deflate" else None,
            "entries": manifest}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkouts", type=pathlib.Path)
    p.add_argument("output", type=pathlib.Path)
    a = p.parse_args()
    specs = json.loads((HERE / "source-lock.json").read_text())["packages"]
    if len({v["name"] for v in specs}) != len(specs):
        p.error("duplicate package name")
    out = []
    for spec in specs:
        try:
            out.append(bundle(spec, a.checkouts / spec["name"], a.output))
        except (ValueError, OSError, subprocess.CalledProcessError) as error:
            out.append({"name": spec["name"], "status": "not_prepared",
                        "reason": str(error)})
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0 if all(x["status"] == "prepared_source_only" for x in out) else 2


if __name__ == "__main__":
    raise SystemExit(main())
