#!/usr/bin/env python3
"""Read-only evidence from the frozen static narrow SciPy interpolation build."""
import argparse
import gzip
import io
import json
from pathlib import Path
import re
import runpy
import zipfile

RECIPE = "63be614b74de41009b21133ea54e1017124e11c687665d95bcb3ddd7d82a96b0"
WASM = "39d66a65b3aa26d4b7f8b2ae8b258e572fcbc397a902f3a6b1018607b8fc9c86"
ZIP = "5b5769f8f255cb6ee2cf6ac0c07be4dea0220958cbf6ced6bb93acab5dc3e295"
C = "82f0979ec5679e61893e3e35d46d58f796d3142ff0a3d0669833ebbbc4a50c19"
O = "f6cb5354d3fc665376423a86c793652dfe19b37adc9062e5facb511a14ab7d7f"
POLICY = "4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5"
QHULL = "bb946307e9d05b57f68e8bf167f5a1a7164977d479a1d71dad2531a1ee705425"
LIBC = "a9aff53312240258085fd94da05e18545f4c98b2f6a91ce4985b519eb8159fb9"

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path, help="exact ml-wasi-preflight archived input")
    p.add_argument("policy_source", type=Path, help="exact archived site-wasi-runtime.mjs")
    args = p.parse_args()
    root = args.archive.resolve(strict=True)
    folder = Path(__file__).resolve().parent
    recipe = folder / "relink_interp_v5.py"
    link = folder / "static-closure-v5"
    import hashlib
    if hashlib.sha256(recipe.read_bytes()).hexdigest() != RECIPE:
        raise ValueError("recipe identity mismatch")
    functions = runpy.run_path(str(recipe))
    pin, must, digest = [functions[k] for k in ("pinned", "require", "sha")]
    policy = pin(args.policy_source, POLICY).decode()
    build = root / "upstream-src/build"
    raw = pin(link / "candidate.wasm", WASM)
    projected = pin(link / "candidate-stdlib.zip", ZIP)
    pin(link / "inittab.o", O)
    pin(build / "tools/wasi-sdk-34.0-x86_64-linux/share/wasi-sysroot/lib/wasm32-wasip1/libc.a", LIBC)
    qhull = pin(build / "qhull-8.0.2/src/libqhull_r/global_r.c", QHULL)
    must(qhull.count(b"freopen(") == 2, "Qhull redirection source changed")
    baseline = pin(build / "out/l1-scipy-command.wasm", functions["BASE_WASM"])
    abi = functions["no_guest_abi"]
    a, b = abi(baseline), abi(raw)
    base_import, cand_import = [{v[1] for v in z["imports"]} for z in (a,b)]
    must(len(a["imports"]) == len(base_import) == 42 and len(b["imports"]) == len(cand_import) == 43
         and cand_import - base_import == {"fd_renumber"} and not base_import - cand_import,
         "unexpected ABI delta")
    must(a["memory_pages"] == b["memory_pages"] == [640, 1536]
         and a["exports"] == b["exports"] and ["_start", 0] in b["exports"]
         and ["__l1_remaining", 3] not in b["exports"], "command ABI or meter changed")
    allow, deny = [(re.search(r"const " + k + r"=new Set\(\('([^']+)'\)", policy).group(1).split()) for k in ("allow","deny")]
    must("fd_renumber" not in allow and "fd_renumber" in deny and set(allow).isdisjoint(deny)
         and cand_import <= set(allow + deny) and "const notCapable=76;" in policy
         and "bound[x.name]=deny.has(x.name)?()=>notCapable:fn;" in policy,
         "archived policy does not recognize or refuse import as expected")
    must(not (link / "cc.log").read_bytes() and not (link / "ld.log").read_bytes(), "nonempty compiler/log")
    original_c = pin(build / "l1-scipy-link/inittab.c", functions["BASE_C"])
    must(pin(link / "inittab.c", C) == functions["extend_c"](original_c), "registration mapping changed")
    for name in functions["MODULES"]:
        must(raw.count(name.encode() + b"\0") == 1, "native built-in marker missing/duplicate")
    original = gzip.decompress(pin(root / "research-integrated-scipy-ode.zip.gz", functions["BASE_ZIP_GZIP"]))
    must(digest(original) == functions["BASE_ZIP"], "base stdlib changed")
    with zipfile.ZipFile(io.BytesIO(original)) as zx, zipfile.ZipFile(io.BytesIO(projected)) as zy:
        old = zx.namelist()
        additions = sorted(set(zy.namelist()) - set(old))
        must(len(old) == 2011 and len(additions) == 7 and zy.namelist() == old + additions
             and all(zx.read(n) == zy.read(n) for n in old), "projection no longer add-only")
        for name, expected in functions["PYTHON"].items():
            source = pin(build / "scipy-install/scipy/interpolate" / name, expected)
            guest = zy.read("scipy/interpolate/" + name)
            if name == "_bsplines.py":
                statement, location = [functions[k] for k in ("RELOCATE", "SMOOTHING")]
                source = functions["once"](source, statement + b"\n", b"")
                source = functions["once"](source, location, b"\n    " + statement + b"\n" + location)
            must(source == guest, f"upstream source changed: {name}")
    print(json.dumps(
        {
            "status": "PASS_STATIC_LINK_HOLD_UNMETERED_GUEST_UNTESTED",
            "candidate": {"wasm": {"bytes": len(raw), "sha256": WASM},
                          "python_zip": {"bytes": len(projected), "sha256": ZIP}},
            "abi": {"same_exports": True, "wasi_functions": [42, 43], "memory_pages": [640,1536],
                    "added_but_denied_import": "fd_renumber", "errno": 76, "policy_sha256": POLICY},
            "projection": {"retained_native": 55, "added_native": list(functions["MODULES"]),
                           "unchanged_zip_members": 2011, "added_zip_members": 7,
                           "compiled_real_api": "scipy.interpolate.interp1d; guest import not executed",
                           "smoothing_available": False},
            "scope": {"runtime_guests_started_by_this_build": 0, "interrupted_inputs_replayed": 0,
                      "uses_existing_allow_deny_policy_if_metered_and_qualified": True,
                      "production": "not accessed; not deployed"},
        },
        sort_keys=True,
        indent=2,
    ))

if __name__ == "__main__":
    main()

