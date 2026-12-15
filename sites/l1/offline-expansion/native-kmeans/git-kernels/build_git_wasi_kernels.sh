#!/bin/sh
# Standalone static archive rehearsal; no full repository build or Site invocation.
set -eu
[ "$#" -eq 3 ] || [ "$#" -eq 4 ] || { echo 'usage: build_git_wasi_kernels.sh <upstream-toolchain-root> <verified-source-dir> <new-output-dir> [all|other-three]' >&2; exit 2; }
case "${4:-all}" in
  all) names="_k_means_common _k_means_elkan _k_means_lloyd _k_means_minibatch";;
  other-three) names="_k_means_elkan _k_means_lloyd _k_means_minibatch";;
  *) exit 2;;
esac
p=$(cd "$1" && pwd)
src=$(cd "$2" && pwd)
out=$3
test -d "$out" && test -z "$(find "$out" -mindepth 1 -print -quit)"
out=$(cd "$out" && pwd)
tool="$p/build/tools"
cython="$tool/pylib/bin/cython"
export WASI_SDK_PATH="$tool/wasi-sdk-34.0-x86_64-linux"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$tool/pylib"
sdk="$WASI_SDK_PATH"
hostpy="$tool/python/bin/python3"
python="$p/build/Python-3.15.2"
pyconf="$python/cross-build/wasm32-wasip1"
numpy="$p/build/numpy-install/usr/local/lib/python3.15/site-packages/numpy/_core/include"
test -s "$python/Include/Python.h" && test -s "$pyconf/pyconfig.h"
test -d "$numpy" && test -x "$cython" && test -x "$p/scripts/wasi-cc"
test "$("$hostpy" -B -c 'import sys;print(sys.version.split()[0])')" = 3.15.2
test "$("$hostpy" -B -c 'import Cython;print(Cython.__version__)')" = 3.3.0
printf 'Python 3.15.2 / Cython 3.3.0 / WASI SDK 34\n'
cd "$src"
for name in $names; do
  printf 'CYTHON %s\n' "$name"
  "$cython" --depfile -X language_level=3 -X boundscheck=False -X wraparound=False \
    -X initializedcheck=False -X nonecheck=False -X cdivision=True -X profile=False \
    -Xfreethreading_compatible=True --shared=sklearn._cyutility --include-dir "$src" \
    --module-name "sklearn.cluster.$name" "sklearn/cluster/$name.pyx" --output-file "$out/$name.c"
  printf 'WASM32-COMPILE %s\n' "$name"
  "$p/scripts/wasi-cc" -std=c11 -O3 -DNDEBUG -fvisibility=hidden -ffp-contract=off \
    "-ffile-prefix-map=$out=/lx-kmeans-git-objects" "-ffile-prefix-map=$src=/lx-kmeans-git-source" \
    -D_WASI_EMULATED_SIGNAL -D_WASI_EMULATED_PROCESS_CLOCKS -D_WASI_EMULATED_GETPID \
    -DNPY_NO_SIGNAL -Wno-return-type "-I$python/Include" "-I$pyconf" "-I$numpy" \
    -c "$out/$name.c" -o "$out/$name.o"
  archive="$out/$name.cpython-315-wasm32-wasi.so"
  "$p/scripts/wasi-cc" -shared -o "$archive" "$out/$name.o" -lm
  header=$(od -An -tx1 -N8 "$out/$name.o" | tr -d ' \n')
  test "$header" = 0061736d01000000
  test "$("$sdk/bin/llvm-ar" t "$archive")" = "$name.o"
  object_hash=$(sha256sum "$out/$name.o" | cut -d' ' -f1)
  member_hash=$("$sdk/bin/llvm-ar" p "$archive" "$name.o" | sha256sum | cut -d' ' -f1)
  test "$object_hash" = "$member_hash"
  "$sdk/bin/llvm-nm" --defined-only "$archive" | grep -E " T PyInit_${name}$"
  test -s "$archive" && test -s "$archive.deps"
  sha256sum "$archive" "$archive.deps"
done
