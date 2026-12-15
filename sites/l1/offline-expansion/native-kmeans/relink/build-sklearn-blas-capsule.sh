#!/bin/sh
set -eu
[ "$#" -eq 3 ] || exit 2
p=$(cd "$1" && pwd)
src=$(cd "$2" && pwd)
out=$(cd "$3" && pwd)
base="$p/build"
tool="$base/tools"
sdk="$tool/wasi-sdk-34.0-x86_64-linux"
py="$base/Python-3.15.2"
conf="$py/cross-build/wasm32-wasip1"
numpy="$base/numpy-install/usr/local/lib/python3.15/site-packages/numpy/_core/include"
export WASI_SDK_PATH="$sdk" PYTHONDONTWRITEBYTECODE=1
test -x "$tool/pylib/bin/cython"
test "$("$tool/python/bin/python3" -B -c 'import sys;print(sys.version.split()[0])')" = 3.15.2
test "$(git hash-object "$src/sklearn/utils/_cython_blas.pyx")" = 04bba80dc561a9b8bd5d6f95b0ac92246245e492
test "$(git hash-object "$src/sklearn/utils/_blas_int.pxi.in")" = 4e8f15f7c260bc43ce469f7af0b81573f80f1e0d
sh "$p/scripts/stage_scipy_cimports.sh" "$base/scipy-1.18.1" "$base/scipy-build" "$out/scipy-cimport"
grep -x 'ctypedef int blas_int' "$out/scipy-cimport/scipy/linalg/cython_blas.pxd"
sed 's/@BLAS_INT_DEF@/from scipy.linalg.cython_blas cimport blas_int/' \
 "$src/sklearn/utils/_blas_int.pxi.in" > "$src/sklearn/utils/_blas_int.pxi"
export PYTHONPATH="$out/scipy-cimport:$tool/pylib"
test "$("$tool/python/bin/python3" -B -c 'import Cython;print(Cython.__version__)')" = 3.3.0
cd "$src"
"$tool/pylib/bin/cython" --depfile -X language_level=3 -X boundscheck=False -X wraparound=False \
 -X initializedcheck=False -X nonecheck=False -X cdivision=True -X profile=False \
 -Xfreethreading_compatible=True --shared=sklearn._cyutility --include-dir "$src" --include-dir "$out/scipy-cimport" \
 --module-name sklearn.utils._cython_blas sklearn/utils/_cython_blas.pyx --output-file "$out/_cython_blas.c"
"$p/scripts/wasi-cc" -std=c11 -O3 -DNDEBUG -fvisibility=hidden -ffp-contract=off \
 "-ffile-prefix-map=$out=/lx-kmeans-blas-objects" "-ffile-prefix-map=$src=/lx-kmeans-git-source" \
 -D_WASI_EMULATED_SIGNAL -D_WASI_EMULATED_PROCESS_CLOCKS -D_WASI_EMULATED_GETPID \
 -DNPY_NO_SIGNAL -Wno-return-type "-I$py/Include" "-I$conf" "-I$numpy" \
 -c "$out/_cython_blas.c" -o "$out/_cython_blas.o"
a="$out/_cython_blas.cpython-315-wasm32-wasi.so"
"$p/scripts/wasi-cc" -shared -o "$a" "$out/_cython_blas.o" -lm
test "$(od -An -tx1 -N8 "$out/_cython_blas.o" |tr -d ' \n')" = 0061736d01000000
test "$("$sdk/bin/llvm-ar" t "$a")" = '_cython_blas.o'
test "$(sha256sum "$out/_cython_blas.o"|cut -d' ' -f1)" = "$("$sdk/bin/llvm-ar" p "$a" _cython_blas.o|sha256sum|cut -d' ' -f1)"
"$sdk/bin/llvm-nm" --defined-only "$a" | grep -E ' T PyInit__cython_blas$'
grep -m1 'PyImport_ImportModule("scipy.linalg.cython_blas")' "$out/_cython_blas.c" || grep -m1 '"scipy.linalg.cython_blas"' "$out/_cython_blas.c"
( cd "$out/scipy-cimport" && sha256sum scipy/linalg/cython_blas.pxd )
sha256sum "$a" "$a.deps"
