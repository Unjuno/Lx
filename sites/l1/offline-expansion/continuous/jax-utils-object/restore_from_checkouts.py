"""Restore verified source bytes from local checkouts. No networking or compiler."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import sys

MANIFEST = "4c966048ede31726254835404316e91568d743b1fdac4169afd540806a4a66be"
CONFIG_WASI = "3aab9a9d3d7757af9f8b16c4826c6a876bc86985f67bd5e13500d1f924e9cabf"
OLD = b"#elif defined(__ARM_NEON) && !defined(__CUDA_ARCH__)"
NEW = b"#elif defined(__ARM_NEON) && !(defined(__NVCC__) && defined(__CUDACC__))"

def need(ok, message):
    if not ok:
        raise ValueError(message)

def restore(destination, jax, xla, nanobind, abseil):
    raw = Path(__file__).with_name("source-manifest.json").read_bytes()
    need(sha256(raw).hexdigest() == MANIFEST, "manifest differs")
    manifest = json.loads(raw)
    need(len(manifest) == 150, "unexpected manifest size")
    body = {}
    for name, pin in manifest.items():
        need(re.fullmatch(r"[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*",name) and ".." not in name,
             "unsafe manifest path")
        group, _, p = name.partition("/")
        if group == "nanobind": source = nanobind
        elif group == "abseil": source = abseil
        elif group == "origin":
            if p.startswith("include/nanobind/"): source = nanobind
            elif p.startswith("jaxlib/") or p == "third_party/xla/workspace.bzl": source = jax
            else: source = xla
        else: raise ValueError("unknown manifest group")
        data = (source / p).read_bytes()
        need(len(data) == pin["bytes"] and sha256(data).hexdigest() == pin["sha256"]
             and sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == pin["git_blob"],
             "checksum mismatch: " + name)
        body[name] = data
    config = body["abseil/absl/base/config.h"]
    patch = body["origin/third_party/absl/nvidia_jetson.patch"]
    need(b"-"+OLD+b"\n" in patch and b"+"+NEW+b"\n" in patch and config.count(OLD)==1,
         "the original XLA patch differs")
    overlay = config.replace(OLD,NEW,1)
    need(sha256(overlay).hexdigest() == CONFIG_WASI, "patched config differs")
    destination.mkdir(exist_ok=False)
    for name,b in body.items():
        f=destination/name; f.parent.mkdir(parents=True,exist_ok=True); f.write_bytes(b)
    f=destination/"overlay/absl/base/config.h"
    f.parent.mkdir(parents=True)
    f.write_bytes(overlay)
    (destination/"source-manifest.json").write_bytes(raw)

if __name__ == "__main__":
    if len(sys.argv) != 6:
        sys.exit("Usage: restore_from_checkouts.py DEST JAX XLA NANOBIND ABSEIL")
    restore(*map(Path,sys.argv[1:]))
