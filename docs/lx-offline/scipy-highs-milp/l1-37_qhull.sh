#!/bin/sh
set -eu
. "$(dirname "$0")/common.sh"
PREFIX="$B/plot-libs"
mkdir -p "$PREFIX/lib/pkgconfig"
tar -xf "$(pinned qhull-8.0.2.tar.gz)" -C "$B"
patch_tree "$B/qhull-8.0.2"
# qhull: libqhull_r's 17 files, as matplotlib's own qhull wrap lists them, compiled directly in
# sorted order; qh_errexit longjmps (setjmp through exception handling, as for C in the cross
# file), and WASI has no process clock, so clock() is the emulated one.
mkdir -p "$B/qhull-build" "$PREFIX/include/libqhull_r"
QH_OBJS=""
for f in $(cd "$B/qhull-8.0.2/src/libqhull_r" && ls geom2_r.c geom_r.c global_r.c io_r.c libqhull_r.c \
  mem_r.c merge_r.c poly2_r.c poly_r.c qset_r.c random_r.c rboxlib_r.c stat_r.c usermem_r.c \
  userprintf_rbox_r.c userprintf_r.c user_r.c | sort); do
  "$SDK/bin/clang" --target=wasm32-wasip1 -O2 -ffile-prefix-map="$HERE=/wasi-python-build" \
    -fwasm-exceptions -mllvm -wasm-enable-sjlj -mllvm -wasm-use-legacy-eh=false \
    -D_WASI_EMULATED_PROCESS_CLOCKS -I"$B/qhull-8.0.2/src" -c "$B/qhull-8.0.2/src/libqhull_r/$f" \
    -o "$B/qhull-build/${f%.c}.o"
  QH_OBJS="$QH_OBJS $B/qhull-build/${f%.c}.o"
done
"$SDK/bin/llvm-ar" rcD "$PREFIX/lib/libqhull_r.a" $QH_OBJS
cp "$B/qhull-8.0.2/src/libqhull_r/"*.h "$PREFIX/include/libqhull_r/"
# Its .pc: scipy's dependency('qhull_r') and matplotlib's
# first try both read it; its paths are relative to its own folder.
cp "$HERE/recipes/qhull_r.pc.in" "$PREFIX/lib/pkgconfig/qhull_r.pc"
