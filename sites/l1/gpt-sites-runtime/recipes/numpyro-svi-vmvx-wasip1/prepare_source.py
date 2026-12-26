"""Read-only preflight for the exact public NumPyro SVI host/source lock.

No download, extraction, package import, subprocess, compiler, guest, or Site.
Operator-provided files only. CI tests use tiny synthetic fixtures.
"""
import argparse
import base64
import csv
import email.parser
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import unicodedata
from urllib.parse import urlsplit
import zipfile

PROFILE_PATH = Path(__file__).with_name("source-profile.json")
MAX_PROFILE_BYTES = 128 * 1024
MAX_SOURCE_BYTES = 4 * 1024 * 1024
MAX_WHEEL_BYTES = 256 * 1024 * 1024
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
WHEEL_VERSIONS = {
    "opt-einsum": "3.4.0", "multipledispatch": "1.0.0",
    "tqdm": "4.67.1", "flatbuffers": "25.2.10", "absl-py": "2.1.0",
    "numpy": "2.2.6", "scipy": "1.15.3", "ml-dtypes": "0.5.1",
    "jax": "0.5.3", "jaxlib": "0.5.3",
}


def require(value, message):
    if not value:
        raise ValueError(message)


def exact_int(value, minimum, maximum):
    return type(value) is int and minimum <= value <= maximum


def unique_pairs(rows):
    result = {}
    for key, value in rows:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def safe_relative(name):
    require(isinstance(name, str) and 0 < len(name.encode("utf-8")) <= 1024
            and unicodedata.normalize("NFC", name) == name
            and "\\" not in name and ":" not in name
            and all(32 <= ord(ch) != 127 for ch in name),
            "unsafe relative pathname")
    parts = name.split("/")
    require(all(p and p not in (".", "..", ".git") and
                len(p.encode("utf-8")) <= 255 for p in parts),
            "unsafe relative pathname component")
    return name


def canonical_dir(path):
    p = Path(path)
    require(p.is_absolute() and p.resolve(strict=True) == p
            and stat.S_ISDIR(p.lstat().st_mode), "absolute canonical directory required")
    return p


def stamp(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def open_regular(path, expected_size, maximum):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            "canonical regular file required")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and type(expected_size) is int and before.st_size == expected_size
            and 0 <= expected_size <= maximum, "regular exact size/cap")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        f = os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise
    try:
        require(stamp(os.fstat(f.fileno())) == stamp(before), "open metadata changed")
        return f, before
    except BaseException:
        f.close()
        raise


def unchanged(path, f, before):
    require(stamp(os.fstat(f.fileno())) == stamp(before) ==
            stamp(Path(path).lstat()), "same named descriptor metadata changed")


def stream_exact(f, size, keep=False):
    h = hashlib.sha256()
    out = bytearray()
    remaining = size
    while remaining:
        block = f.read(min(1024 * 1024, remaining))
        require(block, "short exact input")
        remaining -= len(block)
        h.update(block)
        if keep:
            out.extend(block)
    require(not f.read(1), "input exceeds exact size")
    return h.hexdigest(), bytes(out) if keep else None


def read_profile(path=PROFILE_PATH):
    p = Path(path).absolute()
    size = p.lstat().st_size
    require(0 < size <= MAX_PROFILE_BYTES, "profile size cap")
    f, before = open_regular(p, size, MAX_PROFILE_BYTES)
    with f:
        _, raw = stream_exact(f, size, True)
        unchanged(p, f, before)
    obj = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=unique_pairs)
    validate_profile(obj)
    source = p.with_name('original_svi.py')
    source_pin = obj['export']['sourcePin']
    f, before = open_regular(source, source_pin[0], MAX_PROFILE_BYTES)
    with f:
        digest, body = stream_exact(f, source_pin[0], True)
        unchanged(source, f, before)
    require(digest == source_pin[1] and body.count(b'ACTIVE = False') == 1,
            'exact dormant original SVI source pin')
    return obj


def validate_source_spec(spec):
    rows = spec["rows"]
    require(isinstance(rows, list) and 0 < len(rows) <= 1024
            and spec["sourceFiles"] == len(rows), "source roster count")
    names = set()
    for r in rows:
        require(set(r) == {"path", "git", "bytes", "mode"}
                and safe_relative(r["path"]).startswith("numpyro/")
                and r["path"] not in names and r["mode"] == "100644"
                and HEX40.fullmatch(r["git"]) is not None
                and exact_int(r["bytes"], 0, MAX_SOURCE_BYTES), "official blob row")
        names.add(r["path"])
    require(sum(r["bytes"] for r in rows) == spec["sourceBytes"]
            and spec["sourceBytes"] <= MAX_SOURCE_BYTES
            and HEX40.fullmatch(spec["packageTree"]) is not None, "source aggregate/pin")
    by_name = {r["path"]: r for r in rows}
    selected = set()
    for r in spec["selectedSHA"]:
        require(set(r) == {"path", "git", "pin"} and r["path"] in names
                and r["path"] not in selected and r["git"] == by_name[r["path"]]["git"]
                and isinstance(r["pin"], list) and len(r["pin"]) == 2
                and r["pin"][0] == by_name[r["path"]]["bytes"]
                and HEX64.fullmatch(r["pin"][1]) is not None, "selected source SHA")
        selected.add(r["path"])
    return by_name


def validate_wheel_row(row):
    require(set(row) == {"name", "version", "filename", "bytes", "sha256",
                         "url", "coreMetadataSha256", "module", "kind"}, "wheel row fields")
    filename = safe_relative(row["filename"])
    url = urlsplit(row["url"])
    require("/" not in filename and filename.endswith(".whl")
            and url.scheme == "https" and url.netloc == "files.pythonhosted.org"
            and not url.query and not url.fragment and url.path.endswith("/" + filename)
            and row["kind"] in ("pure", "native")
            and exact_int(row["bytes"], 1, MAX_WHEEL_BYTES)
            and HEX64.fullmatch(row["sha256"]) is not None
            and HEX64.fullmatch(row["coreMetadataSha256"]) is not None,
            "official exact wheel pin")
    require(isinstance(row["name"], str) and isinstance(row["version"], str)
            and isinstance(row["module"], str), "wheel identity")
    return filename


def validate_profile(profile):
    require(profile["schema"] == "lx.numpyro-svi-vmvx-source-profile/v1",
            "profile schema")
    source = profile["numpyro"]
    validate_source_spec(source)
    require(source["sourceFiles"] == 87 and source["sourceBytes"] == 1366075
            and len(source["selectedSHA"]) == 6 and source["version"] == "0.18.0"
            and source["commit"] == "fc3a7b169357b516608cb30f51dc2ad53f7c1343"
            and source["packageTree"] == "02c1e9f44ec6c2210a2720d0ec59692a7e7ad7d5",
            "exact official source lock")
    host = profile["host"]
    roles = host["wheels"]
    names, filenames = set(), set()
    for r in roles:
        n = validate_wheel_row(r)
        require(r["name"] not in names and n not in filenames
                and WHEEL_VERSIONS.get(r["name"]) == r["version"], "exact wheel role/version")
        names.add(r["name"])
        filenames.add(n)
    require(names == set(WHEEL_VERSIONS) and len(roles) == 10
            and sum(x["bytes"] for x in roles) == host["selectedWheelBytes"] == 166363626
            and host["python"] == "3.13.5" and host["historicalPython"] == "3.12.3"
            and host["historicalNumericParity"] is False
            and host["wheelLimits"] == {
                "entryCount": 20000, "expandedBytes": 1073741824,
                "memberBytes": 536870912, "metadataBytes": 1048576},
            "host lock; historical boundary")
    source_pin = profile['export']['sourcePin']
    require(isinstance(source_pin, list) and len(source_pin) == 2
            and exact_int(source_pin[0], 1, MAX_PROFILE_BYTES)
            and HEX64.fullmatch(source_pin[1]) is not None, 'dormant source lock')
    require(profile["original"]["updates"] == 10
            and profile["export"]["dynamicInput"] == "uint32[2]"
            and profile["export"]["hostOutputs"] == 27
            and profile["export"]["hostElements"] == 120
            and profile["export"]["integerElements"] == 36
            and profile["export"]["floatElements"] == 84
            and profile["iree"]["targetFlags"] == [
                "--iree-input-type=stablehlo", "--iree-hal-target-device=local",
                "--iree-hal-local-target-device-backends=vmvx",
                "--iree-opt-const-eval=false"], "original/target plan boundary")
    return True


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def git_tree(rows, prefix="numpyro"):
    children = {}
    for name, digest in rows.items():
        require(name.startswith("numpyro/"), "source package prefix")
        if not name.startswith(prefix + "/"):
            continue
        tail = name[len(prefix) + 1:]
        parts = tail.split("/")
        if len(parts) == 1:
            require(parts[0] not in children, "tree path collision")
            children[parts[0]] = (False, digest)
        else:
            require(parts[0] not in children or children[parts[0]][0], "tree path collision")
            children[parts[0]] = (True, None)
    raw = bytearray()
    for name, (isd, digest) in sorted(children.items(),
            key=lambda item: (item[0] + ("/" if item[1][0] else "")).encode("utf-8")):
        if isd:
            digest = git_tree(rows, prefix + "/" + name)
        raw.extend(("40000" if isd else "100644").encode("ascii")
                   + b" " + name.encode("utf-8") + b"\0" + bytes.fromhex(digest))
    return hashlib.sha1(b"tree " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def source_namespace(root, rows):
    expected_dirs = {"numpyro"}
    for n in rows:
        expected_dirs.update("/".join(n.split("/")[:i]) for i in range(1, len(n.split("/"))))
    seen_dirs, seen_files = set(), set()
    pkg = canonical_dir(root / "numpyro")
    for directory, dirs, files in os.walk(pkg, followlinks=False):
        p = Path(directory)
        d = p.relative_to(root).as_posix()
        require(d in expected_dirs and p.resolve(strict=True) == p
                and stat.S_ISDIR(p.lstat().st_mode), "unexpected package directory")
        seen_dirs.add(d)
        for n in dirs:
            q = p / n
            rel = safe_relative(q.relative_to(root).as_posix())
            require(rel in expected_dirs and stat.S_ISDIR(q.lstat().st_mode)
                    and not q.is_symlink(), "unexpected/symlink package directory")
        for n in files:
            q = p / n
            rel = safe_relative(q.relative_to(root).as_posix())
            st = q.lstat()
            require(rel in rows and stat.S_ISREG(st.st_mode) and st.st_nlink == 1
                    and not (st.st_mode & 0o111)
                    and st.st_size == rows[rel]["bytes"], "unexpected package file/mode")
            seen_files.add(rel)
    require(seen_dirs == expected_dirs and seen_files == set(rows), "exact package namespace")


def verify_source(root, spec):
    root = canonical_dir(root)
    rows = validate_source_spec(spec)
    source_namespace(root, rows)
    selected = {r["path"]: r["pin"] for r in spec["selectedSHA"]}
    got = {}
    for n, r in sorted(rows.items()):
        p = root / n
        f, before = open_regular(p, r["bytes"], MAX_SOURCE_BYTES)
        with f:
            digest, data = stream_exact(f, r["bytes"], True)
            unchanged(p, f, before)
        g = git_blob(data)
        require(g == r["git"] and (n not in selected or
                [len(data), digest] == selected[n]), "source Git/SHA mismatch " + n)
        got[n] = g
    tree = git_tree(got)
    require(tree == spec["packageTree"], "official package tree mismatch")
    source_namespace(root, rows)
    return {"sourceFiles": len(got), "sourceBytes": spec["sourceBytes"],
            "packageTree": tree, "selectedSHA": len(selected), "sourceExecution": 0}


def normalize_dist(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def zip_roster(zf, limits):
    names, files, dirs = set(), {}, set()
    infos = zf.infolist()
    require(0 < len(infos) <= limits["entryCount"], "ZIP entry cap")
    expanded = 0
    for info in infos:
        require(info.filename == info.orig_filename and not (info.flag_bits & 1)
                and info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED),
                "unsupported ZIP member")
        n = safe_relative(info.filename[:-1] if info.is_dir() else info.filename)
        require(n not in names, "duplicate ZIP path")
        names.add(n)
        mode = (info.external_attr >> 16) & 0xFFFF
        kind = stat.S_IFMT(mode)
        if info.is_dir():
            require(kind in (0, stat.S_IFDIR) and info.file_size == 0, "ordinary ZIP directory")
            dirs.add(n)
        else:
            require(kind in (0, stat.S_IFREG)
                    and exact_int(info.file_size, 0, limits["memberBytes"]),
                    "ordinary bounded ZIP regular member")
            parts = n.split("/")
            if parts[0].endswith(".data"):
                require(len(parts) >= 3 and parts[1] not in ("purelib", "platlib"),
                        "relocation requires a separate plan")
            expanded += info.file_size
            require(expanded <= limits["expandedBytes"], "ZIP expanded cap")
            files[n] = info
    for n in names:
        parts = n.split("/")
        require(not any("/".join(parts[:i]) in files for i in range(1, len(parts))),
                "ZIP file/directory collision")
    return files, expanded, len(infos)


def read_zip_member(zf, info, cap, keep=False):
    require(info.file_size <= cap, "ZIP member cap")
    with zf.open(info, "r") as f:
        return stream_exact(f, info.file_size, keep)


def verify_wheel(path, row, limits):
    validate_wheel_row(row)
    f, before = open_regular(path, row["bytes"], MAX_WHEEL_BYTES)
    with f:
        digest, _ = stream_exact(f, row["bytes"])
        require(digest == row["sha256"], "official wheel SHA mismatch")
        f.seek(0)
        with zipfile.ZipFile(f, "r") as zf:
            files, expanded, entry_count = zip_roster(zf, limits)
            meta = [n for n in files if n.endswith(".dist-info/METADATA")]
            require(len(meta) == 1, "one dist-info metadata")
            dist = meta[0].rsplit("/", 1)[0]
            require('/' not in dist and dist.endswith('.dist-info'), 'ordinary dist-info root')
            mp, wp, rp = (dist + "/" + n for n in ("METADATA", "WHEEL", "RECORD"))
            require(all(n in files for n in (mp, wp, rp))
                    and sum(n.endswith(".dist-info/RECORD") for n in files) == 1
                    and sum(n.endswith(".dist-info/WHEEL") for n in files) == 1,
                    "one exact metadata role set")
            cache = {}
            for n in (mp, wp, rp):
                d, raw = read_zip_member(zf, files[n], limits["metadataBytes"], True)
                cache[n] = (d, raw)
            require(cache[mp][0] == row["coreMetadataSha256"], "official core METADATA SHA")
            metadata = email.parser.BytesParser().parsebytes(cache[mp][1])
            wheel = email.parser.BytesParser().parsebytes(cache[wp][1])
            require(all(len(metadata.get_all(k, [])) == 1 for k in ('Name', 'Version'))
                    and len(wheel.get_all('Root-Is-Purelib', [])) == 1
                    and isinstance(metadata['Name'], str) and isinstance(metadata['Version'], str)
                    and isinstance(wheel['Root-Is-Purelib'], str), 'unique packaged identity headers')
            require(normalize_dist(metadata["Name"]) == row["name"]
                    and metadata["Version"] == row["version"]
                    and wheel["Root-Is-Purelib"].lower() == ("true" if row["kind"] == "pure" else "false"),
                    "packaged identity")
            record = {}
            for rec in csv.reader(io.StringIO(cache[rp][1].decode("utf-8", "strict"),
                                               newline=""), strict=True):
                require(len(rec) == 3, "RECORD fields")
                n, h, size = rec
                safe_relative(n)
                require(n in files and n not in record, "RECORD unique exact path")
                if n == rp:
                    require(h == size == "", "RECORD self")
                    record[n] = None
                else:
                    require(re.fullmatch(r"sha256=[A-Za-z0-9_-]{43}", h)
                            and re.fullmatch(r"[0-9]+", size), "RECORD SHA/size")
                    enc = h.split("=", 1)[1].encode("ascii")
                    raw = base64.b64decode(enc + b"=", altchars=b"-_", validate=True)
                    require(len(raw) == 32 and base64.urlsafe_b64encode(raw).rstrip(b"=") == enc
                            and int(size) == files[n].file_size, "RECORD exact pin")
                    record[n] = raw.hex()
            require(set(record) == set(files), "RECORD complete exact file roster")
            for n, want in record.items():
                if n == rp:
                    continue
                have = cache[n][0] if n in cache else read_zip_member(
                    zf, files[n], limits["memberBytes"])[0]
                require(have == want, "RECORD member SHA mismatch " + n)
        unchanged(path, f, before)
    return {"name": row["name"], "version": row["version"], "archiveBytes": row["bytes"],
            "files": len(files), "zipEntries": entry_count, "expandedBytes": expanded,
            "allRecordSHA": True, "noExtraction": True}


def verify_wheels(wheelhouse, host):
    wheelhouse = canonical_dir(wheelhouse)
    results = []
    remaining_entries = host["wheelLimits"]["entryCount"]
    remaining_expanded = host["wheelLimits"]["expandedBytes"]
    for row in host["wheels"]:
        name = validate_wheel_row(row)
        local_limits = dict(host["wheelLimits"], entryCount=remaining_entries,
                            expandedBytes=remaining_expanded)
        result = verify_wheel(wheelhouse / name, row, local_limits)
        remaining_entries -= result["zipEntries"]
        remaining_expanded -= result["expandedBytes"]
        results.append(result)
    require(sum(r["archiveBytes"] for r in results) == host["selectedWheelBytes"],
            "exact selected archive aggregate")
    return {"wheelCount": len(results), "roles": results,
            "noExtraction": True, "install": 0, "packageImport": 0}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("profile", "verify-source", "verify-wheels"))
    p.add_argument("--source", type=Path)
    p.add_argument("--wheelhouse", type=Path)
    a = p.parse_args(argv)
    try:
        profile = read_profile()
        if a.command == "profile":
            require(a.source is None and a.wheelhouse is None, "profile accepts no directories")
            result = {"profile": profile["schema"], "sourceFiles": 87, "wheelCount": 10}
        elif a.command == "verify-source":
            require(a.source is not None and a.wheelhouse is None, "one source directory")
            result = verify_source(a.source, profile["numpyro"])
        else:
            require(a.wheelhouse is not None and a.source is None, "one wheelhouse directory")
            result = verify_wheels(a.wheelhouse, profile["host"])
        print(json.dumps({"ok": True, "result": result, "native": 0, "guest": 0,
                          "siteActivation": False}, sort_keys=True, allow_nan=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, csv.Error) as e:
        print(json.dumps({"ok": False, "error": str(e), "native": 0,
                          "guest": 0}, sort_keys=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
