#!/bin/sh
# Usage: sh link-once.sh ABSOLUTE_SDK_ROOT NEW_ABSOLUTE_OUTPUT_DIRECTORY
set -eu
root=$(CDPATH='' cd -- "$(dirname "$0")" && pwd)
sdk=$(CDPATH='' cd -- "$1" && pwd)
out=$2
case "$out" in /*) ;; *) printf '%s\n' 'absolute output path required' >&2; exit 2;; esac
unwind="$sdk/share/wasi-sysroot/lib/wasm32-wasip1/eh/libunwind.a"
check() { printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
check a1c40fe9b1d6c09598b47ffcf87673ffc348fc02415f8c6f2bfe216bb844b8c7 "$root/throw-catch.cc"
check 8ef287464acc32d8b20cc60c4d41c6e53e35b1a58e499797f7e835d53e156797 "$root/inspect_wasm.py"
check 061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea "$sdk/bin/clang-23"
check ec1daef61bc84256bf7c4a8491b3ea9abcc7163d9aaf6aa8e8bc6faa18f99043 "$sdk/bin/wasm-ld"
check 448584f518aaddf47a422a38c38653bae8589ec3f3e0794acc8600773ef07653 "$sdk/bin/clang++.cfg"
check 7f54f7d31f7c31cf7921b7ea1c4addda6c72771eecf33a34cf491d8033d2feb9 "$unwind"
mkdir "$out"
set -- "$sdk/bin/clang++" --target=wasm32-wasip1 -fwasm-exceptions -std=c++17 -O0 \
  -ffunction-sections -fdata-sections "$root/throw-catch.cc" "$unwind" \
  -Wl,--threads=1,--gc-sections,--max-memory=16777216 "-Wl,-Map,$out/canary.map" -o "$out/canary.wasm"
python3 -I -B -c 'import datetime,json,sys; print(json.dumps({"kind":"SDK EH canary, no model or guest","state":"ATTEMPTED","started_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"argv":sys.argv[1:],"link_timeout_s":40,"kill_after_s":3,"linker_threads":1,"max_guest_memory_bytes":16777216},indent=2))' "$@" > "$out/attempt.json"
link=0; inspect=null; sections=null
/usr/bin/timeout --kill-after=3s 40s /usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C "$@" > "$out/compiler.stdout" 2> "$out/compiler.stderr" || link=$?
if [ "$link" -eq 0 ]; then
  inspect=0; sections=0
  python3 -I -B "$root/inspect_wasm.py" "$out/canary.wasm" > "$out/inspection.json" 2> "$out/inspection.stderr" || inspect=$?
  /usr/bin/timeout --kill-after=1s 5s "$sdk/bin/llvm-objdump" -h "$out/canary.wasm" > "$out/sections.txt" 2> "$out/sections.stderr" || sections=$?
fi
printf '{"kind":"SDK EH canary, no model or guest","stop_observed":true,"link_exit":%s,"inspection_exit":%s,"objdump_exit":%s}\n' "$link" "$inspect" "$sections" > "$out/terminal.tmp"
mv "$out/terminal.tmp" "$out/terminal.json"
cat "$out/terminal.json"
if [ "$link" -ne 0 ]; then cat "$out/compiler.stderr" >&2; exit "$link"; fi
cat "$out/inspection.json"
if [ "$inspect" -ne 0 ]; then cat "$out/inspection.stderr" >&2; exit "$inspect"; fi
cat "$out/sections.txt"
exit "$sections"
