#!/bin/sh
# sh link.sh SDK_ROOT LIGHTGBM_4_6_0_TARBALL PINNED_DUMP NEW_ABSOLUTE_OUTPUT
set -eu
root=$(CDPATH='' cd -- "$(dirname "$0")" && pwd)
sdk=$(CDPATH='' cd -- "$1" && pwd)
tarball=$2; dump=$3; out=$4
case "$out" in /*) ;; *) exit 2;; esac
unwind="$sdk/share/wasi-sysroot/lib/wasm32-wasip1/eh/libunwind.a"
check() { printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
check e32d083908fa314872f69f3ade3cee1d3effc9435e09182387c151920ee10dc5 "$root/make_fixture.py"
check f314a29149c6f44131cc30c515d522ec480d316bf8bf4a48099a0e3009895104 "$root/predict.cc"
check cb1c59720eb569389c0ba74d14f52351b573af489f230032a1c9f314f8bab7fe "$tarball"
check ec17a3d719d55d38f359e1649775cbf8e0a50d0cb916e09d72bf4fdcc4b2e32a "$dump"
check 061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea "$sdk/bin/clang-23"
check ec1daef61bc84256bf7c4a8491b3ea9abcc7163d9aaf6aa8e8bc6faa18f99043 "$sdk/bin/wasm-ld"
check 7f54f7d31f7c31cf7921b7ea1c4addda6c72771eecf33a34cf491d8033d2feb9 "$unwind"
mkdir "$out"
tar --no-same-owner -xzf "$tarball" -C "$out"
src="$out/lightgbm-4.6.0"
check 0d5f59647140af32ddcb342a4780b0f6945df37eafe5abe3bfa12fb9278f33ba "$src/src/io/tree.cpp"
check 40f4ea25d8bc082c84de2c9b8b1534878a1ab893c232da383ef9df4aa4d83fb2 "$src/include/LightGBM/tree.h"
python3 -I -B "$root/make_fixture.py" "$dump" > "$out/fixture.h"
set -- "$sdk/bin/clang++" --target=wasm32-wasip1 -fwasm-exceptions -std=c++17 -Oz -g0 \
  -ffunction-sections -fdata-sections -I"$src/include" -I"$src/external_libs/fmt/include" \
  -I"$src/external_libs/fast_double_parser/include" -I"$src/external_libs/eigen" -I"$out" \
  "$root/predict.cc" "$src/src/io/tree.cpp" "$unwind" \
  -Wl,--threads=1,--gc-sections,--strip-all,--max-memory=16777216 "-Wl,-Map,$out/link.map" -o "$out/tree.raw.wasm"
python3 -I -B -c 'import datetime,json,sys; print(json.dumps({"scope":"LightGBM numeric Tree reconstruction, no guest","started_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"timeout_s":60,"kill_after_s":3,"args":sys.argv[1:]},indent=2))' "$@" > "$out/link-attempt.json"
rc=0
/usr/bin/timeout --kill-after=3s 60s /usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C TMPDIR="$out" "$@" > "$out/link.stdout" 2> "$out/link.stderr" || rc=$?
printf '{"stop_observed":true,"link_exit":%s,"guest_started":false}\n' "$rc" > "$out/link-terminal.tmp"
mv "$out/link-terminal.tmp" "$out/link-terminal.json"
cat "$out/link-terminal.json"
test "$rc" -eq 0 || { cat "$out/link.stderr" >&2; exit "$rc"; }
sha256sum "$out/fixture.h" "$out/tree.raw.wasm"
wc -c "$out/tree.raw.wasm"
