#!/usr/bin/env python3
"""Source-only preflight. The current lock records measured input roles, not a reproducible build."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

LOCK_BYTES = 57762
LOCK_SHA256 = "ee97248a623abc1c23574bac9586b9a3557b5fa775a7e4455e41ae02b684218d"
LOCK_PATH = Path(__file__).with_name("source-lock.json")
MAX_LOCK = 128 * 1024
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")

class Hold(ValueError):
    """The source preflight could not establish its required evidence."""

def require(condition, message):
    if not condition:
        raise Hold(message)

def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result

def path_ok(value):
    return (isinstance(value, str) and 0 < len(value) < 512
            and not value.startswith("/") and "\\" not in value and "\x00" not in value
            and all(p not in ("", ".", "..") for p in value.split("/")))

def checked_pin(value):
    return (isinstance(value, list) and len(value) == 2 and type(value[0]) is int
            and 0 < value[0] <= 128 * 1024 * 1024
            and isinstance(value[1], str) and HEX64.fullmatch(value[1]) is not None)

def decode_lock(raw, expected=(LOCK_BYTES, LOCK_SHA256)):
    require(len(raw) <= MAX_LOCK and (len(raw), hashlib.sha256(raw).hexdigest()) == expected,
            "exact source-lock bytes/SHA mismatch")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
    require(data.get("schema") == "lx.numpy-core-linalg-public-preflight/v1", "wrong schema")
    require(data.get("sourceLockComplete") is False, "this draft cannot claim a complete source lock")
    u = data["upstreams"]
    require(u["cpython"]["commit"] == "0d4bd512fc429e3d4eacdd113c975e161f21644d", "CPython commit")
    require(u["numpy"]["commit"] == "2b686f659642080e2fc708719385de6e8be0955f", "NumPy commit")
    require(u["sdk"]["bytes"] == 192383077 and
            u["sdk"]["sha256"] == "b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4",
            "SDK official asset pin")
    rows = data["roles"]
    require(isinstance(rows, list) and len(rows) == 138, "role count")
    names, sources = set(), set()
    counts = {"stock": 0, "generated": 0, "core": 0, "linalg": 0}
    generated = {"explicit-template-edge": 0, "configured-build-input": 0}
    for r in rows:
        require(isinstance(r, dict) and path_ok(r["role"]) and path_ok(r["source"])
                and r["role"].startswith("numpy/") and r["source"].startswith("numpy/"), "safe relative role/source")
        require(r["role"] not in names and r["source"] not in sources, "duplicate role/source")
        names.add(r["role"]); sources.add(r["source"])
        require(r["kind"] in ("stock", "generated") and r["area"] in ("core", "linalg")
                and checked_pin(r["sourcePin"]), "role provenance/pin")
        counts[r["kind"]] += 1; counts[r["area"]] += 1
        if r["kind"] == "generated":
            g = r["generator"]
            require(isinstance(g, dict) and g.get("classification") in generated, "generator class")
            generated[g["classification"]] += 1
            for p in g.get("sourceInputs", []) + g.get("tools", []):
                require(path_ok(p), "unsafe generator path")
            require(r["git"] is None, "generated input is not an official Git body")
        else:
            require(r["git"] is None or (isinstance(r["git"], str) and HEX40.fullmatch(r["git"])),
                    "official stock Git field")
    require(counts == {"stock": 112, "generated": 26, "core": 128, "linalg": 10}, "role partition")
    require(generated == {"explicit-template-edge": 11, "configured-build-input": 15}, "generator partition")
    require(set(data["missing"]) == {"official-stock-git-and-transitive-source-lock",
              "derivative-transform-source-lock", "configured-baseline-generator-mechanism",
              "host-generator-and-target-toolchain-locks", "upstream-license-notice-locks"},
            "explicit missing prerequisites")
    e = data["evidence"]; r = data["runtime"]
    require(e["engineValidated"] is True and e["engineModuleConstructed"] is True
            and e["engineInstanceConstructed"] is False and e["guestExecuted"] is False
            and r["realImportExecuted"] is False and r["legacyCasePassed"] is False
            and r["siteActivation"] is False and r["sourceOnly"] is True, "evidence boundary")
    return data

def read_lock():
    fd = os.open(LOCK_PATH, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_size == LOCK_BYTES <= MAX_LOCK, "lock geometry")
        result = bytearray()
        while len(result) < LOCK_BYTES:
            block = os.read(fd, min(65536, LOCK_BYTES - len(result)))
            require(bool(block), "short source lock")
            result.extend(block)
        after = os.fstat(fd)
        named = os.lstat(LOCK_PATH)
        stamp = lambda s: (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        require(stamp(before) == stamp(after) == stamp(named), "lock changed")
        return decode_lock(bytes(result))
    finally:
        os.close(fd)

def plan(data):
    return {"schema":data["schema"],"sourceLockComplete":False,"roleCount":138,
            "coreRoles":128,"linalgRoles":10,"stockRoles":112,"generatedRoles":26,
            "explicitTemplateGeneratorEdges":11,"configuredGeneratorMechanismsMissing":15,
            "missing":data["missing"],"evidence":data["evidence"],
            "sourceOnly":True,"verifyReady":False,"runnable":False,"siteActivation":False}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "verify"))
    args = parser.parse_args(argv)
    try:
        data = read_lock()
        if args.command == "verify":
            raise Hold("source lock incomplete; no source reads or build attempted")
        print(json.dumps(plan(data), sort_keys=True, separators=(",", ":")))
        return 0
    except (Hold, OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"GO":False,"reason":str(exc),"sourceOnly":True,"guestExecuted":False},
                         sort_keys=True,separators=(",",":")), file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
