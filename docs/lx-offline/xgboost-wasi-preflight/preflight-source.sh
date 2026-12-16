#!/usr/bin/env bash
# Verify pinned unmodified source inputs and prepare a disposable WASI boundary.
set -euo pipefail
cd -- "$(dirname -- "$0")"
test "$#" -eq 1
[[ "$1" =~ ^source-preflight-[0-9A-Za-z-]+$ ]]
work=$1
manifest=source-closure.json
printf '%s  %s\n' 183a663f8f80237b516d764b07df8c4b3a13c2f524b86bb32b358271ed2c63ce "$manifest" | sha256sum -c -
python -B materialize-source.py verify pristine-src "$manifest"
mkdir -- "$work"
cp -a -- pristine-src "$work/source"
python -B stage_boundary.py "$work/source" > "$work/excluded-transport.txt"
test "$(wc -l < "$work/excluded-transport.txt")" -eq 6
python -B - "$work" <<'PY'
import hashlib, json, sys
from pathlib import Path
base = Path(sys.argv[1])
original = Path("pristine-src")
src = base / "source"
def allfiles(x):
    return {p.relative_to(x).as_posix() for p in x.rglob("*") if p.is_file()}
files = allfiles(original)
assert files == allfiles(src)
changed = {f for f in files if (original/f).read_bytes() != (src/f).read_bytes()}
assert changed == {"src/collective/comm.h", "src/collective/comm_group.cc"}
excluded = set((base/"excluded-transport.txt").read_text().splitlines())
excluded.add("src/cli_main.cc")
cpu = sorted(f for f in files-excluded if f.startswith("src/") and f.endswith(".cc"))
(base/"xgboost-cpu-tus.txt").write_text("\n".join(cpu)+"\n")
print(json.dumps({"source_files":len(files),"xgboost_cpu_translation_units":len(cpu),
    "changed_boundary":sorted(changed),"excluded_compilation":sorted(excluded),
    "scope":"source verification only; no compiler/linker/runtime"}, sort_keys=True))
PY
# Verify the staged app source total is exact and pristine bytes stayed intact.
python -B materialize-source.py verify pristine-src "$manifest"
sha256sum source-closure.json legacy_probe.cc serial_comm.h stage_boundary.py "$work/xgboost-cpu-tus.txt"
