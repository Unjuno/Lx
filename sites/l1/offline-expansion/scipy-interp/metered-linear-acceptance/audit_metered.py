#!/usr/bin/env python3
"""Check the pinned static and metered candidate before one offline guest."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import runpy

RAW = "39d66a65b3aa26d4b7f8b2ae8b258e572fcbc397a902f3a6b1018607b8fc9c86"
STATIC = "9060e383b45abae1699bf1d284ed5ce257d78ad1294398b152590b1eb20bc4e1"
RECIPE = "63be614b74de41009b21133ea54e1017124e11c687665d95bcb3ddd7d82a96b0"
LOADER = "4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5"
ZIP = "5b5769f8f255cb6ee2cf6ac0c07be4dea0220958cbf6ced6bb93acab5dc3e295"
SRC = "9cc2d650383cbd7c649461195fd8a66c0f008460d7b926e258e115b34a627bad"

def require(ok, error):
    if not ok:
        raise ValueError(error)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def take(path, expected):
    data = path.read_bytes()
    require(sha(data) == expected, f"{path.name} identity changed")
    return data

def int_at(data, i):
    n = 0
    for shift in range(0, 35, 7):
        c = data[i]
        i += 1
        n |= (c & 127) << shift
        if c < 128:
            require(n < (1 << 32), "ULEB overflow")
            return n, i
    raise ValueError("ULEB bound")

def name_at(data, i):
    n, at = int_at(data, i)
    require(at + n <= len(data), "truncated name")
    return data[at:at+n].decode("utf8"), at+n

def sections(blob):
    require(blob[:8] == b"\x00asm\x01\x00\x00\x00", "WASM header")
    i = 8
    answer = {}
    while i < len(blob):
        kind = blob[i]
        n, at = int_at(blob, i + 1)
        require(at+n <= len(blob), "truncated section")
        if kind:
            require(kind not in answer, "duplicate core section")
            answer[kind] = blob[at:at+n]
        i = at + n
    return answer

def export_records(data):
    n, at = int_at(data, 0)
    result = []
    for _ in range(n):
        name, at = name_at(data, at)
        kind = data[at]
        idx, at = int_at(data, at + 1)
        result.append((name, kind, idx))
    require(at == len(data), "extra export bytes")
    return result

def run():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("static_dir", type=Path)
    p.add_argument("loader", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("metered_sha256")
    o = p.parse_args()
    d = o.static_dir.resolve(strict=True)
    take(d / "relink_interp_v5.py", RECIPE)
    abi = runpy.run_path(str(d / "relink_interp_v5.py"))["no_guest_abi"]
    prior = json.loads(take(d / "evidence-static.json", STATIC))
    raw = take(d / "static-closure-v5/candidate.wasm", RAW)
    take(d / "static-closure-v5/candidate-stdlib.zip", ZIP)
    take(Path(__file__).with_name("verify_narrow_interp_guest.py"), SRC)
    take(o.loader, LOADER)
    metered = take(o.candidate, o.metered_sha256)
    require(len(metered) <= 64*1024*1024, "candidate over local raw artifact ceiling")
    a, b = abi(raw), abi(metered)
    s, t = sections(raw), sections(metered)
    require(s[1] == t[1] and s[2] == t[2] and a["imports"] == b["imports"],
            "meter changed function type or import index")
    require(s[5] == t[5] and a["memory_pages"] == b["memory_pages"] == [640,1536],
            "meter changed memory bounds")
    require(8 not in s and 8 not in t, "automatic start")
    src_funcs = int_at(s[3], 0)[0]
    meter_funcs = int_at(t[3], 0)[0]
    raw_globals, gm = int_at(s[6], 0)
    add_globals, gn = int_at(t[6], 0)
    # Existing global expressions untouched; append exactly mutable i32 initialized to 5M.
    require(add_globals == raw_globals+1 and t[6][gn:] == s[6][gm:]+b"\x7f\x01\x41\xc0\x96\xb1\x02\x0b",
            "unexpected fuel global")
    require(export_records(s[7]) + [("__l1_remaining", 3, raw_globals)] == export_records(t[7]),
            "other public exports changed")
    stats = ast.literal_eval(o.candidate.with_name("meter-counts.txt").read_text())
    require(stats == {"functions": src_funcs, "loop_headers": 75010}
            and meter_funcs == src_funcs+1 and int_at(t[10],0)[0] == meter_funcs,
            "function or loop instrumentation count")
    require(prior["abi"]["added_but_denied_import"] == "fd_renumber" and prior["abi"]["errno"] == 76
            and prior["abi"]["policy_sha256"] == LOADER, "unverified prior denial")
    print(json.dumps({"static_gate": "PASS_NO_GUEST",
                      "raw_source_sha256": RAW,"metered_sha256": o.metered_sha256,
                      "metered_bytes": len(metered),"zip_sha256": ZIP,"source_sha256": SRC,
                      "program_imports": {"count": len(b["imports"]), "identical_to_raw": True,
                                          "fd_renumber_denied_errno": 76,
                                          "loader_sha256": LOADER},
                      "memory_pages": b["memory_pages"],"autostart": False,
                      "max_fuel": 650000000,"fuel_global_mutable_i32": True,
                      "instrumented": stats,"previous_runs_replayed": 0},
                     sort_keys=True, indent=2))

if __name__ == "__main__":
    run()

