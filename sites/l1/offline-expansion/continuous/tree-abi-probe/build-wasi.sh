#!/bin/sh
# Usage: sh build-wasi.sh SDK_DIRECTORY LIGHTGBM_SOURCE_TARBALL NEW_OUTPUT_DIRECTORY
set -eu
root=$(CDPATH='' cd -- "$(dirname "$0")" && pwd)
cxx="$1/bin/clang++"
tarball=$2
out=$3
mkdir "$out"
printf '%s  %s\n' cb1c59720eb569389c0ba74d14f52351b573af489f230032a1c9f314f8bab7fe "$tarball" | sha256sum -c -
printf '%s  %s\n' 26c6a1dd1d10372f726855a50870287345aa589ba12b6f857ea773cd3f4d6100 "$root/model.txt" | sha256sum -c -
tar -xzf "$tarball" -C "$out" --no-same-owner
src="$out/lightgbm-4.6.0"
{
    printf '%s' 'static const char model[] = R"LXMODEL('
    cat "$root/model.txt"
    printf '%s\n' ')LXMODEL";'
} > "$out/model.inc"
"$cxx" --target=wasm32-wasip1 -fwasm-exceptions -std=c++17 -Oz -ffunction-sections -fdata-sections \
    -I"$src/include" -I"$src/external_libs/fmt/include" -I"$src/external_libs/fast_double_parser/include" \
    -I"$src/external_libs/eigen" -I"$out" "$root/probe.cc" "$src/src/io/tree.cpp" \
    -lunwind -Wl,--gc-sections,--strip-all,--max-memory=16777216 -o "$out/tree.wasm"
sha256sum "$out/tree.wasm"
wc -c "$out/tree.wasm"
