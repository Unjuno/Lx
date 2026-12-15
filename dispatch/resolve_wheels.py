"""Resolve a closed set of hash-pinned wheels for L1, without installing or downloading.

One reviewed version per distribution. Resolve transitive requirements and extras
against the measured WASI marker environment, not the host. No version guessing.
"""
import argparse
from collections import defaultdict
import io
import json
from pathlib import Path
import shutil
import stat
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version
from prepare_wheels import (
    MAX_ENTRIES, MAX_EXPANDED, MAX_ZIP, TARGET, digest, select_wheel,
)

# Measured by CPython 3.15.2 inside restored v68, 2026-12-13.
WASI_MARKERS = {
    "implementation_name": "cpython", "implementation_version": TARGET,
    "os_name": "posix", "platform_machine": "wasm32",
    "platform_release": "0.0.0", "platform_system": "wasi",
    "platform_version": "0.0.0", "python_full_version": TARGET,
    "platform_python_implementation": "CPython", "python_version": "3.15",
    "sys_platform": "wasi",
}
MAX_WHEELS = 32
MAX_BINS = 3
MAX_STATES = 20000


def encode_zip(files):
    buf = io.BytesIO()
    with ZipFile(buf, "w") as z:
        for n, data in sorted(files.items()):
            info = ZipInfo(n)
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    return buf.getvalue()


def import_roots(files):
    # Do not split a namespace/package across ZIPs: ambiguous import resolution.
    roots = set()
    for n in files:
        first = n.split("/", 1)[0]
        if first.endswith(".dist-info") or first == "licenses":
            continue
        if n.endswith(".py"):
            if "/" not in n:
                roots.add(first[:-3])
            else:
                if first + "/__init__.py" not in files:
                    raise ValueError("namespace package needs explicit support: " + first)
                roots.add(first)
    return roots


def resolve(requirements, wheelhouse, base=None, profile="v68"):
    if profile not in ("v68", "resources", "directory"):
        raise ValueError("unknown bundle profile")
    if not requirements or len(requirements) > MAX_WHEELS or len(wheelhouse) > MAX_WHEELS:
        raise ValueError("invalid requirement or wheelhouse count")
    if base is not None and not isinstance(base, dict):
        raise ValueError("base must be an explicit distribution-to-version map")
    provided = {}
    for name, value in (base or {}).items():
        key = canonicalize_name(name)
        if key in provided:
            raise ValueError("duplicate normalized base distribution")
        provided[key] = Version(value)
    candidates = {}
    for expected, path in wheelhouse:
        name, version, _, _ = parse_wheel_filename(Path(path).name)
        if name in candidates:
            raise ValueError("more than one pinned wheel for " + name)
        if name in provided:
            raise ValueError("wheel would override explicitly pinned base: " + name)
        candidates[name] = (expected, path, version)

    loaded, active, base_used = {}, defaultdict(set), {}
    processed = set()
    pending = [(Requirement(r), "root", {""}) for r in requirements]
    while pending:
        req, parent, contexts = pending.pop(0)
        if req.url:
            raise ValueError("direct URL requirements are not supported: " + req.name)
        if req.marker and not any(req.marker.evaluate(environment={**WASI_MARKERS, "extra": e}, context="metadata") for e in contexts):
            continue
        name = canonicalize_name(req.name)
        extras = {canonicalize_name(e) for e in req.extras}
        if name in provided:
            if extras or not req.specifier.contains(provided[name], prereleases=True):
                raise ValueError("base version or extras conflict: " + str(req))
            base_used[name] = str(provided[name])
            continue
        if name not in candidates:
            raise ValueError(f"missing pinned dependency {req} (from {parent})")
        expected, path, version = candidates[name]
        if not req.specifier.contains(version, prereleases=True):
            raise ValueError(f"pinned version conflict {req} (from {parent}): {version}")
        if name not in loaded:
            files, meta = select_wheel(path, expected, profile)
            loaded[name] = (files, meta)
        files, meta = loaded[name]
        active[name].update(extras)
        contexts = {""} | active[name]
        key = (name, frozenset(contexts))
        if key not in processed:
            processed.add(key)
            if len(processed) > 256:
                raise ValueError("dependency closure budget exceeded")
            pending.extend((Requirement(r), name, contexts) for r in meta["requires_dist"])
    # Base dependencies are operator-attested; partial native builds are NOT
    # automatically inferred from package names. No unreviewed host imports.
    files_seen, roots_seen, groups = set(), set(), []
    for name, (files, meta) in sorted(loaded.items()):
        roots = import_roots(files)
        if files_seen & files.keys() or roots_seen & roots:
            raise ValueError("wheel import-root or file collision: " + name)
        files_seen.update(files)
        roots_seen.update(roots)
        if profile == "directory":
            groups.append((name, files, meta, sum(map(len,files.values()))))
        else:
            raw = encode_zip(files)
            if len(raw) > MAX_ZIP:
                raise ValueError("individual wheel exceeds L1 compressed limit: " + name)
            groups.append((name, files, meta, len(raw) - 22))
    return groups, base_used


def pack(groups):
    # Per-entry compressed data and ZIP headers are independent of other entries
    # for the bounded non-ZIP64 archives; only the 22-byte end record is shared.
    ordered = sorted(groups, key=lambda x: (-x[3], -len(x[1]), x[0]))
    if not ordered:
        return []
    bins = [([], 22, 0, 0) for _ in range(MAX_BINS)]
    steps = 0

    def search(i):
        nonlocal steps
        steps += 1
        if steps > MAX_STATES:
            raise ValueError("bundle packing search budget exceeded")
        if i == len(ordered):
            return True
        group = ordered[i]
        _, files, _, cost = group
        n, size = len(files), sum(map(len, files.values()))
        seen = set()
        for j, (items, used, count, expanded) in enumerate(bins):
            shape = (used, count, expanded)
            if shape in seen:
                continue
            seen.add(shape)
            if used + cost > MAX_ZIP or count + n > MAX_ENTRIES or expanded + size > MAX_EXPANDED:
                continue
            bins[j] = (items + [group], used + cost, count + n, expanded + size)
            if search(i + 1):
                return True
            bins[j] = (items, used, count, expanded)
        return False

    if not search(0):
        raise ValueError("dependency closure cannot fit into three L1 bundles")
    result = []
    for items, predicted, count, expanded in bins:
        if not items:
            continue
        files = {n: data for _, group, _, _ in items for n, data in group.items()}
        raw = encode_zip(files)
        if len(raw) != predicted or len(raw) > MAX_ZIP or len(files) != count or sum(map(len, files.values())) != expanded:
            raise ValueError("bundle packing size mismatch")
        result.append((raw, {"dataset_id": digest(raw), "bytes": len(raw),
                             "entries": count, "expanded_bytes": expanded,
                             "packages": [m for _, _, m, _ in items]}))
    return result


def prepare(requirements, wheelhouse, output, base=None, profile="v68"):
    if profile not in ("v68", "resources"):
        raise ValueError("use prepare_directory.py for directory bundles")
    groups, base_used = resolve(requirements, wheelhouse, base, profile)
    bundles = pack(groups)
    manifest = {"schema": "lx.dependency_plan/v1", "profile": profile,
                "marker_environment": WASI_MARKERS, "requirements": sorted(requirements),
                "base_used": base_used, "bundles": [], "dependency_ids": [],
                "dependency_resolution": "closed_pinned_wheelhouse",
                "runtime_compatibility": "not_tested"}
    output = Path(output)
    output.mkdir()  # never overwrite an existing directory
    try:
        for raw, record in bundles:
            filename = record["dataset_id"] + ".zip"
            (output / filename).write_bytes(raw)
            manifest["bundles"].append({**record, "filename": filename})
            manifest["dependency_ids"].append(record["dataset_id"])
        (output / "plan.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except BaseException:
        shutil.rmtree(output)
        raise
    return manifest


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--require", action="append", required=True)
    p.add_argument("--wheel", nargs=2, action="append", default=[], metavar=("SHA256", "PATH"))
    p.add_argument("--base", type=Path, help="JSON map of explicitly accepted base distribution versions")
    p.add_argument("--profile", choices=("v68", "resources"), default="v68")
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    base = json.loads(a.base.read_text()) if a.base else {}
    print(json.dumps(prepare(a.require, a.wheel, a.output, base, a.profile), indent=2, sort_keys=True))
