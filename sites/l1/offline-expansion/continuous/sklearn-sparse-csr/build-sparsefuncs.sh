#!/bin/sh
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
r=$1
out=$2
case "$r:$out" in /*:/*) ;; *) exit 2;; esac
sdk="$r/tools/wasi-sdk-34.0-x86_64-linux"
py="$r/Python-3.15.2"
cfg="$py/cross-build/wasm32-wasip1"
pylib="$r/tools/pylib"
check() { printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
check 5dc1efc420474e5c70867e24657e454ab3a5dface2a2e55b0490e12a93792ad0 "$here/sklearn/utils/sparsefuncs_fast.pyx"
check 75684d16f4662ab842ed5af9482ac01939aee83c8243d89993616d959d3053f8 "$here/COPYING"
check 061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea "$sdk/bin/clang"
check 54cfa94e7cbf1e4c13b7be58c4df63c7d1981f69898187f9e289e44ce8f135f0 "$sdk/bin/llvm-nm"
check 16a0a81c86d9483bab034b94686cdba00ce49ed7332e6409ce7177382b4516c5 "$py/Include/Python.h"
check cd3cc769fbf9af8c64e327b6f0e24fb24ea44e375a047a661ae606b2b3ed2456 "$cfg/pyconfig.h"
check 09d37cb29938c46953c2f2c86d4d03520f83a90bf8cc7dc79ebb62bbe31ec0eb "$pylib/bin/cython"
PYTHONPATH="$pylib" "$r/tools/python/bin/python3" -B -c 'import Cython; assert Cython.__version__ == "3.3.0"'
check 81ec3b62e0995b0a68f8959718322bc09dbe2bfea607e0b81a177f66ef4677ea "$here/sklearn/utils/_typedefs.pxd"
check d23ce6b6add77741f3ca2503c589e1b1a92a17644cc0071edad4993755df2b57 "$pylib/Cython/Compiler/Main.py"
check 1f2d1ec2ae17c36b163efae891badba47c3aafa6b3c7c0b59d1b0d5adb8c854b "$pylib/Cython/Includes/libc/math.pxd"
check a87257ce9582adbbc95926876192f6ed524fba942b793665f551a3d2380b7515 "$pylib/Cython/Includes/libc/stdint.pxd"
check 951f3346912a5c3cf5b46e6671a9ee36818c84435742f54088e6405327cba475 "$cfg/libpython3.15.a"
mkdir "$out"
cd "$out"
(umask 077; set -C; printf "scope=offline_object_only\n" > started.txt)
trap 'rc=$?; trap - EXIT; (set -C; printf "scope=offline_object_only\nexit_code=%s\n" "$rc" > terminal.txt); exit "$rc"' EXIT
PYTHONPATH="$pylib" PYTHONDONTWRITEBYTECODE=1 "$r/tools/python/bin/python3" "$pylib/bin/cython" --module-name sklearn.utils.sparsefuncs_fast -I "$here" -3 -X boundscheck=False -X wraparound=False -X initializedcheck=False -X nonecheck=False -X cdivision=True -X profile=False -o sparsefuncs_fast.c "$here/sklearn/utils/sparsefuncs_fast.pyx"
"$sdk/bin/clang" --target=wasm32-wasip1 -Oz -g0 -I"$cfg" -I"$py/Include" -c sparsefuncs_fast.c -o sparsefuncs_fast.o
test "$(od -An -tx1 -N4 sparsefuncs_fast.o | tr -d ' \n')" = 0061736d
"$sdk/bin/llvm-nm" --defined-only sparsefuncs_fast.o | grep -E '[[:space:]]T[[:space:]]+PyInit_sparsefuncs_fast$'
sha256sum sparsefuncs_fast.c sparsefuncs_fast.o
"$sdk/bin/llvm-nm" -u sparsefuncs_fast.o > undefined-symbols.txt
wc -c sparsefuncs_fast.o
