#!/usr/bin/env bash
# Native build only; a result is never a runtime admission.
set -euo pipefail
cd -- "$(dirname -- "$0")"
test "${LX_XGB_APPROVED_NATIVE_SLOT:-}" = yes
test "$#" -eq 3
sdk_archive=$(realpath -- "$1")
tag=$2
sdk=$(realpath -- "$3")
[[ "$tag" =~ ^[0-9A-Za-z-]+$ ]]
work="source-preflight-$tag"
test ! -e "$work"
echo 'b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4  '"$sdk_archive" | sha256sum -c -
bash preflight-source.sh "$work"
python -B stage_wasi_platform.py "$work/source"
mkdir -- "$work"/{obj,log}
python -B verify-sdk-extract.py "$sdk_archive" "$sdk" > "$work/log/sdk-extract.json"
src=$(realpath "$work/source")
cxx="$sdk/bin/clang++"
"$cxx" --target=wasm32-wasip1 --sysroot="$sdk/share/wasi-sysroot" \
    -dM -E -x c++ - </dev/null >"$work/log/target-macros.txt"
grep -Fxq "#define __wasi__ 1" "$work/log/target-macros.txt"
grep -Fxq "#define __wasm32__ 1" "$work/log/target-macros.txt"
grep -Fxq "#define __BYTE_ORDER__ __ORDER_LITTLE_ENDIAN__" "$work/log/target-macros.txt"
grep -Fxq "#define __ORDER_LITTLE_ENDIAN__ 1234" "$work/log/target-macros.txt"
flags=(--target=wasm32-wasip1 --sysroot="$sdk/share/wasi-sysroot"
       -std=c++17 -O1 -g0 -DNDEBUG -ffp-contract=off -fno-fast-math
       "-ffile-prefix-map=$src=/src/xgboost"
       -fwasm-exceptions -mllvm -wasm-use-legacy-eh=false
       -DDMLC_CMAKE_LITTLE_ENDIAN=1 -DDMLC_ENABLE_STD_THREAD=0 -DDMLC_LOG_STACK_TRACE=0 -DDMLC_USE_FOPEN64=0
       -DDMLC_USE_HDFS=0 -DDMLC_USE_S3=0 -DDMLC_USE_AZURE=0
       -I"$src/include" -I"$src/dmlc-core/include")
mapfile -t xb < "$work/xgboost-cpu-tus.txt"
test "${#xb[@]}" -eq 92
io=(line_split recordio_split indexed_recordio_split input_split_base filesys local_filesys)
dmlc=("$src"/dmlc-core/src/*.cc)
for tu in "${io[@]}"; do dmlc+=("$src/dmlc-core/src/io/$tu.cc"); done
i=0; objects=()
compile_one() {
  local f=$1
  local label
  printf -v label '%03d' "$i"
  ((i+=1))
  local obj="$work/obj/$label.o"
  printf '%s\t%s\n' "$label" "$f" >> "$work/log/order.tsv"
  timeout --kill-after=5s 100s "$cxx" "${flags[@]}" -c "$f" -o "$obj" >"$work/log/$label.txt" 2>&1
  objects+=("$obj")
}
for f in "${dmlc[@]}"; do compile_one "$f"; done
for f in "${xb[@]}"; do compile_one "$src/$f"; done
compile_one "$(realpath legacy_probe.cc)"
timeout --kill-after=5s 100s "$cxx" "${flags[@]}" -Wl,--max-memory=100663296 \
    -Wl,-z,stack-size=2097152 "${objects[@]}" -o "$work/candidate.raw.wasm" >"$work/log/link.txt" 2>&1
sha256sum "$work/candidate.raw.wasm"
# Deliberately no guest or policy relaxation. Meter/import-admit separately.
