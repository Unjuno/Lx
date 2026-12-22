"""Restore only the pinned public CPython-WASI Python ZIP, never a Site or WASM."""
import argparse
import base64
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import tarfile
import tempfile
import zipfile

COMMIT = "204dcafb39a413ae13aa0d2b6cf49f784a50b462"
BLOBS = {
  "recovery/v43/parts.json": "b4ca19dc7e4505ff62b589dfe6f5884b7eed9b53",
  "recovery/v43/source/fixtures/site-wasi/runtime-archive.json": "8d1d3a04d1cc827f2cc53dd8c23f95283fd71fde",
  "recovery/v47/parts.json": "a9395f234646014889835f68c35dec3ad66e736a",
  "recovery/v47/source/fixtures/site-wasi/runtime-archive.json": "c237f948b4aaf9f10baeb06139c801d52f029564",
  "recovery/v49/parts.json": "6aa94e15ecb2329f5d79d3f6fe30b98d77059d77",
  "recovery/v49/source/fixtures/site-wasi/runtime-archive.json": "a050495d8bc3648f7f4035f6d6403ddd58881c98",
  "recovery/v52/parts.json": "501f8c93ad33164dc6b46193f7925ba673349a9f",
  "recovery/v52/source/fixtures/site-wasi/runtime-archive.json": "ef29f70bf546681803a033899f432355866f2444",
  "recovery/v54/parts.json": "d483fb859e3e994882e9797c8c2b3e8b4426e3b3",
  "recovery/v54/source/fixtures/site-wasi/runtime-archive.json": "0b3fb2345e28d768bc67c167e83ad21fc36e156e",
  "recovery/v56/parts.json": "a1786df11d7c4ea9330021f3539ea6a3489cab1f",
  "recovery/v56/source/fixtures/site-wasi/runtime-archive.json": "a35cc67428dd406aa377138ddc7b477ceaaf9f09",
  "recovery/v41-delta.json": "2930d364b818cefbe58bccc1af6d11044396b745",
  "recovery/v59/source/fixtures/site-wasi/runtime-archive.json": "bf6cc67d6f3e16b344b537d8bb426338384c8d94"
}
STAGES = ("v43", "v47", "v49", "v52", "v54", "v56", "v59")
GZIP_V39 = (16_817_348, "f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720")
ZIP_V39 = (17_059_767, "b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1")
ZIP_V59 = (33_388_683, "7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3")
GZIP_V59 = (32_720_865, "4b752497c8f6c7a2cb74791a9907d722a6f1a3c9cb6f38c996893653cd04405e")
ZIP_MAX = 32 * 1024 * 1024
MANIFEST_MAX = 200_000


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned(data, n, digest, label):
    need(len(data) == n and sha(data) == digest, "size or SHA mismatch: " + label)
    return data


def canonical_directory(arg):
    p = Path(arg)
    need(p.is_absolute() and p.resolve(strict=True) == p and p.is_dir(), "absolute regular directory required")
    return p


def read_file(p, cap, n=None):
    need(p.is_absolute() and p.resolve(strict=True) == p, "noncanonical asset path: " + p.name)
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        a = os.fstat(f.fileno())
        need(stat.S_ISREG(a.st_mode) and 0 < a.st_size <= cap and (n is None or a.st_size == n), "unexpected asset length: " + p.name)
        d = f.read(a.st_size + 1)
        b = os.fstat(f.fileno())
        identity = lambda x: (x.st_dev, x.st_ino, x.st_size, x.st_mtime_ns, x.st_ctime_ns)
        need(identity(a) == identity(b) and len(d) == a.st_size, "asset changed while reading: " + p.name)
        return d


def inflate(data, maximum):
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as g:
        b = g.read(maximum + 1)
    need(len(b) <= maximum, "inflated archive exceeds cap")
    return b


def manifest(root, rel):
    data = read_file(root / rel, MANIFEST_MAX)
    framing = ("blob " + str(len(data)) + chr(0)).encode("ascii")
    need(hashlib.sha1(framing + data).hexdigest() == BLOBS[rel], "Git blob mismatch: " + rel)
    return json.loads(data)


def plan(root):
    text = {rel: manifest(root, rel) for rel in BLOBS}
    v41 = text["recovery/v41-delta.json"]
    groups = [("v41", "recovery/v41-parts", "v41.delta", v41["parts"], v41["delta_bytes"], v41["delta_sha256"])]
    for s in STAGES[:-1]:
        kinds = text["recovery/" + s + "/parts.json"]
        n = "python-gzip" if s == "v43" else "zip.suffix"
        g = kinds[n]
        groups.append((s, "recovery/" + s + "/parts", n, g["parts"], g["bytes"], g["sha256"]))
    rows = []
    for s, directory, prefix, parts, size, _ in groups:
        need(sum(x["bytes"] for x in parts) == size, "group length declaration mismatch: " + s)
        for i, e in enumerate(parts):
            name = prefix + ".part-" + format(i, "03d")
            need(e["name"] == name and type(e["bytes"]) is int and 0 < e["bytes"] <= 1024**2, "unexpected part in " + s)
            rows.append({"path": directory + "/" + name, "bytes": e["bytes"], "sha256": e["sha256"]})
    need(len(rows) == len({x["path"] for x in rows}) == 68, "unexpected data-leaf inventory")
    need(sum(x["bytes"] for x in rows) == 46_076_168, "unexpected total material")
    return text, groups, rows


def actual_parts(root, group):
    s, directory, _, parts, size, digest = group
    data = bytearray()
    for e in parts:
        name = directory + "/" + e["name"]
        data.extend(pinned(read_file(root / name, e["bytes"], e["bytes"]), e["bytes"], e["sha256"], name))
    return pinned(data, size, digest, s + " complete material")


def spec(text, stage):
    return text["recovery/" + stage + "/source/fixtures/site-wasi/runtime-archive.json"]["python"]


def check_gzip(text, stage, data):
    s = spec(text, stage)
    pinned(data, s["compressed_bytes"], s["compressed_sha256"], stage + " gzip")
    raw = pinned(inflate(data, s["zip_bytes"]), s["zip_bytes"], s["zip_sha256"], stage + " raw ZIP")
    offset = 0
    for i, p in enumerate(s["parts"]):
        end = offset + p["bytes"]
        pinned(data[offset:end], p["bytes"], p["sha256"], stage + " gzip part " + str(i))
        offset = end
    need(offset == len(data), "unexpected final part extent: " + stage)
    return raw



# Held stock CPython zipimport.py (fca4f4ac...) searches canonical package
# __init__.pyc then __init__.py; module entries use .pyc then .py.
# The unchanged stock loader mounts the ZIP directly, not a site-packages prefix.
CP315_MAGIC = bytes.fromhex("520e0d0a")
PANDAS_STEMS = ("pandas/__init__", "pandas/core/groupby/__init__",
                "pandas/core/groupby/generic", "pandas/core/groupby/groupby")


def pandas_zip_identity(raw):
    with zipfile.ZipFile(io.BytesIO(raw), "r") as z:
        names = z.namelist()
        members = set(names)
        p = sorted(n for n in names if n.startswith("pandas/"))
        groupby = [n for n in p if n.startswith("pandas/core/groupby/")]
        report = {"root_prefix_entries": len(p), "groupby_prefix_entries": len(groupby)}
        def no_layout(why):
            nearby = [n[:160] for n in names if
                      ("pandas" in n.lower() and ("__init__" in n or "/groupby/" in n))]
            raise ValueError("unverified pandas ZIP layout: " + json.dumps(
                {**report, "reason": why, "sample": nearby[:16]}, separators=(",", ":")))
        if len(members) != len(names):
            no_layout("duplicate archive pathname")
        leaves = []
        for base in PANDAS_STEMS:
            cand = [base + suffix for suffix in (".pyc", ".py") if base + suffix in members]
            if not cand:
                no_layout("missing canonical import leaf " + base)
            path = cand[0]
            entry = z.getinfo(path)
            mode = stat.S_IFMT(entry.external_attr >> 16)
            if entry.is_dir() or entry.flag_bits & 1 or mode not in (0, stat.S_IFREG) or not 0 < entry.file_size <= 2*1024**2:
                no_layout("invalid canonical import leaf " + path)
            with z.open(entry, "r") as f:
                data = f.read(entry.file_size + 1)  # ZipExtFile checks actual CRC on full read.
            if len(data) != entry.file_size:
                no_layout("leaf size mismatch " + path)
            record = {"path": path, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                      "zip_crc32": f"{entry.CRC:08x}"}
            if path.endswith(".pyc"):
                flags = int.from_bytes(data[4:8], "little")
                if len(data) <= 16 or data[:4] != CP315_MAGIC or flags not in (0, 1, 3):
                    no_layout("wrong CPython 3.15 header " + path)
                record.update(format="cpython315-pyc", magic=data[:4].hex(), flags=flags)
            else:
                try:
                    if b"\0" in data:
                        no_layout("NUL in Python source " + path)
                    data.decode("utf-8")
                except UnicodeDecodeError:
                    no_layout("invalid UTF-8 Python source " + path)
                record.update(format="python-source")
            leaves.append(record)
        return {"pandas_zipimport_leaves": leaves, "pandas_inventory": report,
                "pandas_python_source_leaves": sum(n.endswith(".py") for n in p),
                "pandas_python_bytecode_leaves": sum(n.endswith(".pyc") for n in p)}


def restore(root, base_path, output, text, groups):
    out = output / "python315.zip"
    need(not os.path.lexists(out), "refusing to replace an existing zip")
    basis39 = pinned(read_file(base_path, GZIP_V39[0], GZIP_V39[0]), *GZIP_V39, "existing v39 gzip")
    pinned(inflate(basis39, ZIP_V39[0]), *ZIP_V39, "existing v39 raw ZIP")
    actual = {row[0]: actual_parts(root, row) for row in groups}
    v41 = text["recovery/v41-delta.json"]
    tail = None
    with tarfile.open(fileobj=io.BytesIO(actual.pop("v41")), mode="r:") as f:
        for m in f:
            if m.name == "archive-suffix.bin":
                need(tail is None and m.isfile() and 0 < m.size <= 20_000_000, "invalid v41 suffix member")
                with f.extractfile(m) as part:
                    tail = part.read(m.size + 1)
                need(len(tail) == m.size, "truncated v41 suffix member")
    need(tail is not None, "v41 Python suffix missing")
    need(v41["base_sha256"] == GZIP_V39[1], "v41 source mismatch")
    prefix = bytes.fromhex(v41["header_hex"]) + basis39[v41["baseline_start"]:v41["baseline_end"]]
    basis41 = pinned(prefix + tail, v41["final_archive_bytes"], v41["final_archive_sha256"], "v41 gzip dictionary")
    raw41 = inflate(basis41, ZIP_MAX)
    with tempfile.TemporaryDirectory(prefix=".v59-zip-only-", dir=output) as d:
        temp = Path(d)
        dictionary, patch, product = (temp / n for n in ("basis.zip", "python.patch", "v43.gz"))
        dictionary.write_bytes(raw41)
        patch.write_bytes(actual.pop("v43"))
        cap = spec(text, "v43")["compressed_bytes"]
        subprocess.run(["/usr/bin/prlimit", "--fsize=" + str(cap) + ":" + str(cap), "--", "/usr/bin/zstd",
                        "-q", "-d", "--patch-from=" + str(dictionary), str(patch), "-o", str(product)],
                       check=True, timeout=75, stdin=subprocess.DEVNULL, env={"PATH": "/usr/bin:/bin"})
        gzip_bytes = read_file(product, cap, cap)
        check_gzip(text, "v43", gzip_bytes)
        for rev, keep in (("v47", 27_850_000), ("v49", 27_870_000)):
            need(len(gzip_bytes) >= keep, rev + " basis truncated")
            gzip_bytes = gzip_bytes[:keep] + actual.pop(rev)
            check_gzip(text, rev, gzip_bytes)
        for rev in ("v52", "v54", "v56"):
            m = text["recovery/" + rev + "/parts.json"]
            split = spec(text, rev)["parts"][0]["bytes"]
            head, old = gzip_bytes[:split], gzip_bytes[split:]
            keep = m["zip_tail_prefix"]
            need(0 < keep <= len(old) and sha(old) == m["zip_tail_basis_sha256"], rev + " old tail mismatch")
            gzip_bytes = head + old[:keep] + actual.pop(rev)
            check_gzip(text, rev, gzip_bytes)
        end = spec(text, "v59")
        overlay = end["suffix_overlay"]
        need(len(gzip_bytes) == overlay["compressed_bytes"] and spec(text, "v56")["parts"] == overlay["parts"],
             "wrong v59 overlay basis")
        keep = overlay["keep_bytes"]
        need(0 < keep <= len(gzip_bytes) and not actual, "wrong overlay boundary")
        gzip_bytes = gzip_bytes[:keep] + base64.b64decode(overlay["suffix_base64"], validate=True)
        pinned(gzip_bytes, *GZIP_V59, "exact final v59 compressed Python")
        final = pinned(check_gzip(text, "v59", gzip_bytes), *ZIP_V59, "exact final v59 Python ZIP")
        pandas_identity = pandas_zip_identity(final)
        pending = temp / "python315.zip"
        fd = os.open(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(final)
            f.flush()
            os.fsync(f.fileno())
        os.link(pending, out, follow_symlinks=False)
        dir_fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    print(json.dumps({"schema": "lx.v59-python-only.receiver/v2", "bytes": ZIP_V59[0], "sha256": ZIP_V59[1],
                      **pandas_identity, "guest_executions": 0, "network": 0,
                      "site_operations": 0, "runtime_import_verified": False}, separators=(",", ":")))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("inventory-only", "restore-once"))
    p.add_argument("asset_root")
    p.add_argument("--base-gzip")
    p.add_argument("--writable-output")
    a = p.parse_args()
    root = canonical_directory(a.asset_root)
    text, groups, rows = plan(root)
    if a.mode == "inventory-only":
        need(not a.base_gzip and not a.writable_output, "inventory never opens a physical payload")
        print(json.dumps({"commit": COMMIT, "manifests": BLOBS, "data_leaves": rows}, separators=(",", ":")))
    else:
        need(bool(a.base_gzip and a.writable_output), "fixed existing v39 and a private writable output directory required")
        restore(root, Path(a.base_gzip), canonical_directory(a.writable_output), text, groups)
