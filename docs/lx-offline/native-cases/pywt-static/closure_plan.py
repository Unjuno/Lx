"""No-execution symbol gate for a future pinned PyWavelets static link."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

MODULES = ("_pywt", "_dwt", "_cwt", "_swt")
PROVIDERS = ("common", "convolution", "cwt", "wavelets", "wt")
OBJECTS = {**{f"{m}.o": f"PyInit_{m}" for m in MODULES}, **{f"c-{m}.o": None for m in PROVIDERS}}
STRONG = set("ABDGIRST")
# llvm-nm --extern-only --defined-only --format=posix, once per actual target object.
OTHER = set("CVWvwUu")
PUBLIC_RUN = 50518563040
ORIGINAL_OBJECT_DIGEST = "d1b994af911288f53803d8052b2784444d6cc56ae9dd76cffc846768a9c52188"


def need(ok, problem):
    if not ok:
        raise ValueError(problem)


def plan():
    registry = {f"pywt._extensions.{m}": f"PyInit_{m}" for m in MODULES}
    return {"registry": registry, "objects": OBJECTS,
            "compiled_once": {"object": "_pywt.o", "bytes": 515736, "sha256": ORIGINAL_OBJECT_DIGEST,
                              "run": PUBLIC_RUN, "retained_run_artifacts": 0},
            "previous_archives_bytes": 331803819}


def audit(records, base_config):
    """Audit only parseable symbols from a complete group and the real base registry C source."""
    need(records.keys() == OBJECTS.keys(), "incomplete or additional Meson object group")
    occupied = set(re.findall(r"\b(PyInit_\w+)\s*\(", base_config))
    owners = {}
    for file, init in OBJECTS.items():
        inits = []
        for row in records[file].splitlines():
            if not row.strip():
                continue
            fields = row.split()
            need(len(fields) == 4 and len(fields[1]) == 1, f"invalid nm row: {file}")
            name, kind, value, size = fields
            need(kind in STRONG | OTHER and all(re.fullmatch("[0-9a-fA-F]+", x) for x in (value, size)),
                 f"unsupported or invalid global symbol: {file}")
            if name.startswith("PyInit_"):
                inits.append((name, kind))
                need(name not in occupied, f"base CPython initializer collision: {name}")
            if kind in STRONG:
                need(name not in owners, f"duplicate strong symbol: {name} in {owners.get(name)} and {file}")
                owners[name] = file
        need(inits == ([(init, "T")] if init else []), f"unexpected static initializers: {file}")
    need(occupied, "missing base initialization declarations")
    return {"status": "symbols_only", "new_objects": len(OBJECTS), "registry": plan()["registry"],
            "links_performed": 0, "guest_runs": 0}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--nm-records", type=Path)
    p.add_argument("--base-config", type=Path)
    args = p.parse_args()
    if args.nm_records is None and args.base_config is None:
        report = plan()
    else:
        need(args.nm_records and args.base_config, "supply both real per-object nm and the base config")
        records = {f.name.removesuffix(".nm"): f.read_text() for f in args.nm_records.glob("*.o.nm")}
        report = audit(records, args.base_config.read_text())
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
