#!/usr/bin/env python3
"""Resolve compact HiGHS and original ABI-gate targets without building them."""
import argparse
import hashlib
from pathlib import Path

SUFFIX = ".cpython-315-wasm32-wasi.so"
DONOR = "cb4b250274d689328e66e5f52bfc3cd4f4705276"
ALIASES = {
    "scipy/sparse/_sparsetools": "scipy/sparse/sparsetools/_sparsetools",
    "scipy/sparse/linalg/_propack": "scipy/sparse/linalg/_propack/_propack",
}
ADDITIONAL = (
    "scipy/optimize/_highspy/_core",
    "scipy/optimize/_highspy/_highs_options",
    "scipy/optimize/cython_optimize/_zeros",
    "scipy/optimize/_trlib/_trlib",
)

def target_paths(configured_targets, donor_manifest):
    content = donor_manifest.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(content)).encode() + b"\x00" + content).hexdigest()
    if blob != DONOR:
        raise ValueError("unexpected donor archive allowlist")
    donor = content.decode("ascii").splitlines()
    if len(donor) != 42 or any(not p.endswith(SUFFIX) or not p.startswith("scipy/") for p in donor):
        raise ValueError("wrong donor target layout")
    selected = [ALIASES.get(p.removesuffix(SUFFIX), p.removesuffix(SUFFIX)) + SUFFIX for p in donor]
    selected.extend(name + SUFFIX for name in ADDITIONAL)
    configured = configured_targets.read_text(encoding="utf-8").splitlines()
    if len(configured) != 97 or len(set(configured)) != 97 or len(set(selected)) != 46:
        raise ValueError("unexpected configured target inventory")
    missing = set(selected).difference(configured)
    if missing:
        raise ValueError("targets absent from the configured install plan: " + ", ".join(sorted(missing)))
    return selected

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("configured_targets", type=Path, help="the original 97-target targets.txt from pinned Meson")
    args = p.parse_args()
    for target in target_paths(args.configured_targets, Path(__file__).with_name("scipy-ode-modules.txt")):
        print(target)
