"""Check the native JAX import prefix only. No linker or guest invocation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys


REVISION = "c8032a9904eeb2410995425f817929f507fe22d5"


def sha(content):
    return hashlib.sha256(content).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    if sha(data) != expected:
        raise ValueError("input differs: " + path.name)
    return data


def run(jax, cpython, sdk):
    guard = pinned(jax / "jaxlib/cpu_feature_guard.c",
                   "72f0172a9810791f2364053148ad7b5568f4b0529a2a84078cac152ef6f04ffb")
    utils = pinned(jax / "jaxlib/utils.cc",
                   "5c7241a31ef69cd66f65ace157f898a25ec09457dd163cc74247cdaeb69258bb")
    include, config = cpython / "Include", cpython / "cross-build/wasm32-wasip1"
    pinned(include / "Python.h", "16a0a81c86d9483bab034b94686cdba00ce49ed7332e6409ce7177382b4516c5")
    pinned(config / "pyconfig.h", "cd3cc769fbf9af8c64e327b6f0e24fb24ea44e375a047a661ae606b2b3ed2456")
    clang, nm = sdk / "bin/clang", sdk / "bin/llvm-nm"
    pinned(clang, "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea")
    pinned(nm, "54cfa94e7cbf1e4c13b7be58c4df63c7d1981f69898187f9e289e44ce8f135f0")
    common = [clang, "--target=wasm32-wasip1", "-I", include, "-I", config]
    result = subprocess.run(common + ["-x","c","-std=c11","-O2","-fPIC","-c","-o","-","-"],
                            input=guard, capture_output=True, check=True)
    obj = result.stdout
    if not obj.startswith(b"\0asm\x01\0\0\0") or result.stderr:
        raise RuntimeError("unexpected object format or compiler warning")
    symbols = subprocess.run([nm, "-"], input=obj, capture_output=True, check=True)
    names = [row.split() for row in symbols.stdout.decode().splitlines() if row.strip()]
    if not any(row[-2:] == ["T","PyInit_cpu_feature_guard"] for row in names):
        raise RuntimeError("initialization symbol absent")
    boundary = subprocess.run(common + ["-x","c++","-std=c++17","-fsyntax-only","-"],
                              input=utils, capture_output=True)
    return dict(revision=REVISION, target="wasm32-wasip1", guard_object_bytes=len(obj),
                guard_object_sha256=sha(obj), defined="PyInit_cpu_feature_guard",
                unresolved=sorted(row[-1] for row in names if row[-2] == "U"),
                utils_exit=boundary.returncode,
                utils_first_diagnostic=next(iter(boundary.stderr.decode().splitlines()), ""),
                linked=False, guest_calls=0)


if __name__ == "__main__":
    print(json.dumps(run(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
