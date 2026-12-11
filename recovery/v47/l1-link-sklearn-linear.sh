#!/bin/sh
# Scoped command-ABI link for the L1 experiment. Does not link the reactor or host bridge.
set -eu
. "$(dirname "$0")/common.sh"
L="$B/l1-sklearn-linear-link"
SCIPY_MODULE_DIR="${SCIPY_MODULE_DIR:-$B/scipy-modules}"
test -s "$B/scipy-shims/libscipy_lapack_shims.a"
remove "$L"
mkdir -p "$L/archives" "$OUT"
test -f "$W/Modules/config.c"
test -s "$B/zlib-wasi/lib/libz.a"
test -s "$B/numpy-shims/libnumpy_lapack_shims.a"
"$HOSTPY" "$HERE/scripts/${L1_INITGEN:-gen_inittab.py}" --against "$W/Modules/config.c" "$L/inittab.c" numpy="$B/numpy-build" scipy="$SCIPY_MODULE_DIR" pandas="$B/pandas-build" PIL="$B/plot-modules/pillow" kiwisolver="$B/plot-modules/kiwisolver" matplotlib="$B/plot-modules/matplotlib" contourpy="$B/plot-modules/contourpy" sklearn="$B/sklearn-linear-modules"
archives=""; deps=""
for so in $(find "$B/numpy-build" -name "*.cpython-$PYTHON_TAG-wasm32-wasi.so" | sort); do
 name=$(basename "$so" ".cpython-$PYTHON_TAG-wasm32-wasi.so")
 case "$name" in *_tests|_simd) continue;; esac
 a="$L/archives/numpy_$name.a"
 [ ! -e "$a" ] || die "duplicate NumPy module archive: $name"
 cp "$so" "$a"
 archives="$archives $a"
 deps="$deps $(sed "s#^\([^/-]\)#$B/numpy-build/\1#" "$so.deps" | tr '\n' ' ')"
done
[ -n "$archives" ] || die "missing NumPy module archives"
test "$(find "$SCIPY_MODULE_DIR/scipy" -name "*.cpython-$PYTHON_TAG-wasm32-wasi.so" | wc -l)" -gt 0
for so in $(find "$SCIPY_MODULE_DIR/scipy" -name "*.cpython-$PYTHON_TAG-wasm32-wasi.so" | sort); do
 suffix=".cpython-$PYTHON_TAG-wasm32-wasi.so"
 rel=${so#"$SCIPY_MODULE_DIR"/}
 a="$L/archives/$(printf '%s' "${rel%"$suffix"}" | tr / _).a"
 [ ! -e "$a" ] || die "duplicate SciPy module archive: $rel"
 cp "$so" "$a"
 archives="$archives $a"
 deps="$deps $(tr '\n' ' ' < "$so.deps")"
done
for so in $(find "$B/pandas-build" -name "*.cpython-$PYTHON_TAG-wasm32-wasi.so" | sort); do
 name=$(basename "$so" ".cpython-$PYTHON_TAG-wasm32-wasi.so")
 case "$name" in *_tests) continue;; esac
 ar="$L/archives/pandas_$name.a"
 [ ! -e "$ar" ] || die "duplicate pandas module archive: $name"
 cp "$so" "$ar"
 archives="$archives $ar"
 deps="$deps $(sed "s#^\([^/-]\)#$B/pandas-build/\1#" "$so.deps" | tr '\n' ' ')"
done
for so in $(find "$B/plot-modules" -name "*.cpython-$PYTHON_TAG-wasm32-wasi.so" | sort); do
 suffix=".cpython-$PYTHON_TAG-wasm32-wasi.so"
 rel=${so#"$B/plot-modules"/}
 case "$rel" in */_tkagg*) continue;; esac
 a="$L/archives/$(printf '%s' "${rel%"$suffix"}" | tr / _).a"
 [ ! -e "$a" ] || die "duplicate plot module archive: $rel"
 cp "$so" "$a"
 archives="$archives $a"
 deps="$deps $(tr '\n' ' ' < "$so.deps")"
done
for so in $(find "$B/sklearn-linear-modules" -name "*.cpython-$PYTHON_TAG-wasm32-wasi.so" | sort); do
 suffix=".cpython-$PYTHON_TAG-wasm32-wasi.so"
 rel=${so#"$B/sklearn-linear-modules"/}
 a="$L/archives/$(printf '%s' "${rel%"$suffix"}" | tr / _).a"
 [ ! -e "$a" ] || die "duplicate sklearn module archive: $rel"
 cp "$so" "$a"
 archives="$archives $a"
 deps="$deps $(tr '\n' ' ' < "$so.deps")"
done
libs=$(printf '%s\n' $deps | grep '\.a$' | sort -u | tr '\n' ' ')
libs="$libs$(printf '%s\n' $deps | grep '^-L' | sort -u | tr '\n' ' ')"
libs="$libs$(printf '%s\n' $deps | grep '^-l' | sort -u | tr '\n' ' ')"
libs="$libs$B/scipy-shims/libscipy_lapack_shims.a $B/numpy-shims/libnumpy_lapack_shims.a -lwasi-emulated-mman "
cat "$HERE/recipes/l1-weak-duplicates-allowed.txt" "$HERE/recipes/weak-duplicates-allowed.txt" > "$L/weak-allow-union.txt"
run_weak_gate() {
 "$HOSTPY" "$HERE/scripts/weak_duplicates.py" archives "$SDK/bin/llvm-nm" "$SDK/bin/llvm-cxxfilt" "$1" $archives $(printf '%s\n' $deps | grep '\.a$' | sort -u | tr '\n' ' ') "$B/scipy-shims/libscipy_lapack_shims.a" "$B/numpy-shims/libnumpy_lapack_shims.a" "$B/zlib-wasi/lib/libz.a"
}
if ! run_weak_gate "$L/weak-allow-union.txt" > "$L/weak-duplicates-initial.log" 2>&1; then
 "$HOSTPY" - "$L" <<'PY_GATE'
import ast, pathlib, re, sys
root=pathlib.Path(sys.argv[1])
allowed=root/'weak-allow-union.txt'
lines=(root/'weak-duplicates-initial.log').read_text().splitlines()
assert re.search(r'0 unreviewed, [1-9][0-9]* stale patterns$',lines[-1]), lines[-10:]
prefix=f'ERROR: {allowed}: '
suffix=' allows no weak definition of this link'
errors=[line for line in lines if line.startswith('ERROR: ')]
assert all(line.startswith(prefix) and line.endswith(suffix) for line in errors), errors
stale={ast.literal_eval(line[len(prefix):-len(suffix)]) for line in errors}
(root/'weak-allow-effective.txt').write_text('\n'.join(dict.fromkeys(
 line for line in allowed.read_text().splitlines()
 if line.split('#',1)[0].strip() not in stale
))+ '\n')
PY_GATE
 run_weak_gate "$L/weak-allow-effective.txt" > "$L/weak-duplicates.log" 2>&1 || { tail -20 "$L/weak-duplicates.log"; exit 1; }
else
 cp "$L/weak-duplicates-initial.log" "$L/weak-duplicates.log"
fi
cp "$L/inittab.c" "$CP/Modules/"
cat > "$CP/Modules/l1_numpy_bootstrap.c" <<'C'
#include "Python.h"
static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "_l1_numpy_bootstrap", NULL, -1, NULL
};
PyMODINIT_FUNC PyInit__l1_numpy_bootstrap(void) {
    return PyModule_Create(&module);
}
C
{
 echo '*static*'
 echo "_l1_numpy_bootstrap l1_numpy_bootstrap.c inittab.c $archives $libs -lc++ -lc++abi -lunwind -lsetjmp -lc-printscan-long-double"
 echo "zlib zlibmodule.c -I$B/zlib-wasi/include $B/zlib-wasi/lib/libz.a"
} > "$W/Modules/Setup.local"
cd "$W"
make -j2 python.wasm LDFLAGS_NODIST="-fwasm-exceptions -Wl,--max-memory=100663296" > "$L/build.log" 2>&1 || { tail -25 "$L/build.log"; exit 1; }
if grep -E 'signature mismatch|duplicate symbol' "$L/build.log"; then exit 1; fi
cp python.wasm "$OUT/l1-sklearn-linear-command.wasm"
wc -c "$OUT/l1-sklearn-linear-command.wasm"
