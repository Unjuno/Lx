"""Reproduce only the published legacy Optuna GridSampler's four input blobs."""
import argparse
import base64
import binascii
from hashlib import sha256
from http.client import HTTPSConnection, HTTPException
from io import BytesIO
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED, ZIP_STORED

OLD = Path(__file__).resolve().parents[2] / "legacy-optuna-grid"
SOURCES = {
    "prepare_scoped.py": (4300, "151edc6afb107d801a051136caf34281caa3cfa6c3cc76c333c13ecc41cf7240"),
    "upstream-lock.json": (1828, "9856250eb9305f024e04e83b692d2feeebed2f38bc972aa37060c5e851cbba76"),
    "lx_legacy_optuna_grid_scoped.py":
        (985, "d2c6ed20237239bf9ca55a3cd376a6614889bdd3eb60f91522756e3aa33e9f85"),
}
ENTRY = "lx_legacy_optuna_grid"
RESULTS = {
    "project.bin": ("project", (685, "ac0287252c7a442b705703523fe3a1915aef315df6453b3fdb444305223a13df")),
    "directory_dependency.bin": ("optuna", (1345891, "1fe169411aa5531818bca771478939b0869bf4d5ebc19a7cda55cdc4c9f18e35")),
    "small_dependency_a.bin": ("colorlog+tqdm", (85885, "83fa7bf6ae60355317f6238b7e01950c556994f973b3e6aa8ca5a7f51e140d64")),
    "small_dependency_b.bin": ("packaging+typing-extensions", (182420, "c58f882ff52d02e15fa2d578f59a1679c96543c04dbaa18ba1a42d6a8d83812a")),
}
RDB_CHANGE = {
    "path": "optuna/storages/_rdb/storage.py",
    "original": "64d32c148e81ca1872589f237491c42c8713b496ae98bc7c8ad9845e37032b27",
    "scoped": "36eae5b61ba3729095366a670e1336e46269892e99cfa13c0a7fc1f48b9f35b7",
    "change": "defer unused native SQLite import; leave GridSampler, Study and InMemoryStorage unchanged",
}
RETAINED = {
    "optuna/samplers/_grid.py": "0b14ff8e9fbb6079cee309b8634f809045aa2cd4ec6534662078298e2ab4fb3a",
    "optuna/study/study.py": "7dc6eeb57edfcaa554a31dad8eb52535ca8a8dd1e58caa3a74e73eddbc2b41cd",
    "optuna/storages/_in_memory.py": "f2d80063bc565487c96bc47cdba563e98c42ac0871ebe07c73b5e995f3ee95e7",
    RDB_CHANGE["path"]: RDB_CHANGE["scoped"],
    "optuna-4.3.0.dist-info/licenses/LICENSE.txt":
        "c3df8e8523cf46be4b366ee7dd11578454b10ea5ec5159e57df849513aafe059",
    "optuna-4.3.0.dist-info/licenses/LICENSE_THIRD_PARTY.txt":
        "dbff6df3cb59b7fb11de7e234630e139318ee8cada55e2f14a24d184c48954a8",
}
HOST = "files.pythonhosted.org"
MAX_WHEEL = 386567
WHEEL_SUM = 664625
CHUNK = 64 * 1024
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
COMPONENT = re.compile(r"[A-Za-z0-9_.-]+\Z")
WHEEL_NAME = re.compile(r"[A-Za-z0-9_.-]+\.whl\Z")


class PreparationError(ValueError):
    """The fixed artifact or its origin failed validation."""


def need(value, reason):
    if not value:
        raise PreparationError(reason)


def sha(data):
    return sha256(data).hexdigest()


def digest(data, size, pin_value):
    need(type(data) is bytes and len(data) == size and sha(data) == pin_value, "fixed size or SHA-256 mismatch")
    return data


def json_load(raw):
    def pairs(items):
        data = {}
        for key, value in items:
            need(key not in data, "duplicate JSON member")
            data[key] = value
        return data

    def reject(value):
        raise PreparationError("non-finite JSON member")

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=reject)


def fixed_file(path, size, pin_value):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        s = os.fstat(f.fileno())
        need(stat.S_ISREG(s.st_mode) and s.st_size == size, "expected a regular pinned file")
        data = f.read(size + 1)
        t = os.fstat(f.fileno())
        need((s.st_size, s.st_mtime_ns, s.st_ctime_ns) == (t.st_size, t.st_mtime_ns, t.st_ctime_ns),
             "pinned local source changed")
    return digest(data, size, pin_value)


def wheel_path(row):
    name, size, pin_value = row["filename"], row["size"], row["sha256"]
    need(WHEEL_NAME.fullmatch(name) and type(size) is int and 0 < size <= MAX_WHEEL and HEX64.fullmatch(pin_value),
         "invalid fixed wheel pin")
    uri = urlsplit(row["url"])
    need(uri.scheme == "https" and uri.netloc == HOST and not uri.query and not uri.fragment
         and uri.path.startswith("/packages/") and uri.path.split("/")[-1] == name
         and all(segment not in (".", "..") and COMPONENT.fullmatch(segment) for segment in uri.path[1:].split("/")),
         "wheel URL does not match the fixed public origin and basename")
    return uri.path


def fetch_wheel(row, *, connect=None):
    target = wheel_path(row)
    create = HTTPSConnection if connect is None else connect
    conn = create(HOST, timeout=10)
    deadline = monotonic() + 20
    try:
        # http.client neither follows redirects nor retries. One GET, no credentials.
        conn.request("GET", target, headers={"Accept-Encoding": "identity"})
        response = conn.getresponse()
        need(response.status == 200, f"fixed wheel HTTP status {response.status}; not followed or retried")
        need(response.getheader("Content-Length") == str(row["size"])
             and response.getheader("Content-Encoding") in (None, "identity")
             and response.getheader("Transfer-Encoding") is None,
             "fixed wheel response size or encoding differs")
        out = bytearray()
        while len(out) <= row["size"]:
            need(monotonic() <= deadline, "fixed wheel response deadline exceeded")
            chunk = response.read1(min(CHUNK, row["size"] + 1 - len(out)))
            if not chunk:
                break
            out.extend(chunk)
        return digest(bytes(out), row["size"], row["sha256"])
    except (OSError, HTTPException) as e:
        raise PreparationError(f"fixed wheel transfer failed ({type(e).__name__}); not retried") from e
    finally:
        conn.close()


def download_wheels(rows, *, environ=None, connect=None):
    env = os.environ if environ is None else environ
    need(env.get("GITHUB_ACTIONS") == "true", "--ci-download is only for a GitHub Actions job")
    return {row["filename"]: fetch_wheel(row, connect=connect) for row in rows}


def old_lock(sources):
    lock = json_load(sources["upstream-lock.json"])
    need(type(lock) is list and len(lock) == 5 and
         {r["name"] for r in lock} == {"optuna", "colorlog", "tqdm", "packaging", "typing-extensions"} and
         len({r["filename"] for r in lock}) == 5 and sum(r["size"] for r in lock) == WHEEL_SUM,
         "unexpected old wheel lock")
    for row in lock:
        wheel_path(row)
    return lock


def member_path(name):
    need(type(name) is str and 0 < len(name) <= 240 and len(name.split("/")) <= 12
         and all(n not in (".", "..") and COMPONENT.fullmatch(n) for n in name.split("/")),
         "invalid archive member name")


def inspect_zip(data):
    need(len(data) <= 256 * 1024, "ZIP above old transport cap")
    try:
        with ZipFile(BytesIO(data)) as z:
            files = z.infolist()
            need(1 <= len(files) <= 128 and sum(i.file_size for i in files) <= 2 * 1024 * 1024,
                 "ZIP inventory exceeds bounds")
            members = {}
            for info in files:
                member_path(info.filename)
                need(info.filename not in members and info.compress_type in (ZIP_STORED, ZIP_DEFLATED)
                     and not (info.flag_bits & 1) and stat.S_IFMT(info.external_attr >> 16) in (0, stat.S_IFREG)
                     and 0 <= info.file_size <= 1024 * 1024, "bad or duplicate ZIP member")
                raw = z.read(info)  # A full read verifies every member CRC.
                need(len(raw) == info.file_size, "ZIP member length differs")
                members[info.filename] = sha(raw)
            return {"entries": len(files), "expanded_bytes": sum(i.file_size for i in files), "members": members}
    except (BadZipFile, RuntimeError, NotImplementedError) as e:
        raise PreparationError("invalid ZIP structure or CRC") from e


def inspect_directory(data, *, expected_entries):
    need(data.startswith(b"LXDIR001") and 13 <= len(data) <= 2 * 1024 * 1024,
         "unrecognized or oversized LXDIR")
    n = int.from_bytes(data[8:12], "big")
    offset = 12 + n
    need(0 < n <= 64 * 1024 and offset <= len(data), "invalid LXDIR manifest size")
    manifest = json_load(data[12:offset])
    need(type(manifest) is dict and set(manifest) == {"schema", "files"}
         and manifest["schema"] == "lx.directory/v1" and type(manifest["files"]) is list
         and 1 <= len(manifest["files"]) == expected_entries <= 256, "unexpected LXDIR schema or file count")
    members, last, start = {}, "", offset
    for row in manifest["files"]:
        need(type(row) is dict and set(row) == {"path", "bytes"}, "invalid LXDIR member")
        name, size = row["path"], row["bytes"]
        member_path(name)
        need(last < name and type(size) is int and 0 <= size <= 1024 * 1024
             and offset + size <= len(data), "LXDIR member order, duplicate or byte count differs")
        members[name] = sha(data[offset:offset + size])
        offset += size
        last = name
    need(offset == len(data), "unexpected LXDIR trailing data")
    return {"entries": len(members), "expanded_bytes": offset - start, "members": members}


def decode_record(record, label, pin_value):
    size, hash_value = pin_value
    need(type(record) is dict and set(record) == {"label", "bytes", "sha256", "base64"}
         and record["label"] == label and type(record["bytes"]) is int and record["bytes"] == size
         and record["sha256"] == hash_value and type(record["base64"]) is str
         and len(record["base64"]) == 4 * ((size + 2) // 3), "packer artifact metadata differs")
    try:
        raw = base64.b64decode(record["base64"], validate=True)
    except (ValueError, binascii.Error) as e:
        raise PreparationError("packer artifact base64 invalid") from e
    need(base64.b64encode(raw).decode("ascii") == record["base64"], "packer artifact base64 is not canonical")
    return digest(raw, size, hash_value)


def pack_original(sources, wheels):
    # Keep the existing packer and program exact; they only read from the private temp copy.
    with TemporaryDirectory(prefix="lx-optuna-old-inputs-") as scratch:
        local = Path(scratch)
        for name, raw in sources.items():
            (local / name).write_bytes(raw)
        cache = local / "wheel-cache"
        cache.mkdir()
        for name, raw in wheels.items():
            (cache / name).write_bytes(raw)
        run = subprocess.run([sys.executable, "-SIB", str(local / "prepare_scoped.py")],
                             cwd=local, capture_output=True, timeout=25)
    need(run.returncode == 0 and not run.stderr and 0 < len(run.stdout) <= 3 * 1024 * 1024,
         "the pinned old packer did not produce an exact preparation result")
    return json_load(run.stdout)


def verify_old_records(packed):
    need(packed["entry_module"] == ENTRY and packed["optuna_directory_files"] == 222
         and packed["compatibility_edits"] == [RDB_CHANGE]
         and len(packed["dependency_zips"]) == 2, "old entry, profile, or sole compatibility edit differs")
    prepared = [packed["project"], packed["directory"], *packed["dependency_zips"]]
    files, summary = {}, {}
    for (filename, (label, pin_value)), record in zip(RESULTS.items(), prepared, strict=True):
        raw = decode_record(record, label, pin_value)
        info = inspect_directory(raw, expected_entries=222) if filename == "directory_dependency.bin" else inspect_zip(raw)
        if filename == "project.bin":
            need(info["members"] == {ENTRY + ".py": SOURCES["lx_legacy_optuna_grid_scoped.py"][1]},
                 "original Optuna entry differs")
        elif filename == "directory_dependency.bin":
            need(all(info["members"].get(p) == h for p, h in RETAINED.items()),
                 "original GridSampler, Study, storage or license differs")
        files[filename] = raw
        summary[filename] = {"bytes": len(raw), "sha256": pin_value[1],
                             "entries": info["entries"], "expanded_bytes": info["expanded_bytes"]}
    return files, summary


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path, help="absent output directory for exactly four local files")
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--ci-download", action="store_true")
    group.add_argument("--wheel-cache", type=Path, help="use only pre-existing pinned wheels; no download fallback")
    args = ap.parse_args()
    try:
        need(not os.path.lexists(args.output), "output directory must be absent")
        if args.ci_download:
            need(os.environ.get("GITHUB_ACTIONS") == "true", "--ci-download is only for a GitHub Actions job")
        source = {n: fixed_file(OLD / n, *pin_value) for n, pin_value in SOURCES.items()}
        lock = old_lock(source)
        wheels = download_wheels(lock) if args.ci_download else {
            r["filename"]: fixed_file(args.wheel_cache / r["filename"], r["size"], r["sha256"]) for r in lock
        }
        files, report = verify_old_records(pack_original(source, wheels))
        args.output.mkdir(mode=0o700)
        for name, raw in files.items():
            target = args.output / name
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "wb") as handle:
                handle.write(raw)
            fixed_file(target, len(raw), report[name]["sha256"])
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
        # Emit only our fixed explanations or the exception class, no provider response data.
        reason = str(e) if isinstance(e, PreparationError) else type(e).__name__
        ap.exit(1, f"old Optuna preparation stopped: {reason}\n")
    print(json.dumps({"scope":"prepared fixed old inputs only; no guest or Sites",
                      "entry_module":ENTRY,"wheel_count":5,"wheel_bytes":WHEEL_SUM,
                      "fresh_wasi_executions":0,"sites_calls":0,"artifacts":report},sort_keys=True))


if __name__ == "__main__":
    main()
