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
check f2ea34304be8aa08095f226e83a5f588eb6b1c48c4b911c4cbc5caf44104b151 "$here/_check_build.pyx"
check 75684d16f4662ab842ed5af9482ac01939aee83c8243d89993616d959d3053f8 "$here/COPYING"
check 061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea "$sdk/bin/clang"
check 54cfa94e7cbf1e4c13b7be58c4df63c7d1981f69898187f9e289e44ce8f135f0 "$sdk/bin/llvm-nm"
check 16a0a81c86d9483bab034b94686cdba00ce49ed7332e6409ce7177382b4516c5 "$py/Include/Python.h"
check cd3cc769fbf9af8c64e327b6f0e24fb24ea44e375a047a661ae606b2b3ed2456 "$cfg/pyconfig.h"
check 09d37cb29938c46953c2f2c86d4d03520f83a90bf8cc7dc79ebb62bbe31ec0eb "$pylib/bin/cython"
PYTHONPATH="$pylib" "$r/tools/python/bin/python3" -B -c 'import Cython; assert Cython.__version__ == "3.3.0"'
mkdir "$out"
cd "$out"
PYTHONPATH="$pylib" PYTHONDONTWRITEBYTECODE=1 "$r/tools/python/bin/python3" "$pylib/bin/cython" --module-name sklearn.__check_build._check_build -3 -o _check_build.c "$here/_check_build.pyx"
"$sdk/bin/clang" --target=wasm32-wasip1 -Oz -g0 -I"$cfg" -I"$py/Include" -c _check_build.c -o _check_build.o
test "$(od -An -tx1 -N4 _check_build.o | tr -d ' \n')" = 0061736d
"$sdk/bin/llvm-nm" --defined-only _check_build.o | grep -E '[[:space:]]T[[:space:]]+PyInit__check_build$'
sha256sum _check_build.c _check_build.o
