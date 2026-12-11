#!/bin/sh
# Extend the already pinned 1.9.1 Meson build with official tree modules, without rebuilding other modules.
set -eu
. "$(dirname "$0")/common.sh"
MODS="$B/sklearn-linear-modules"
BUILD="$B/sklearn-linear-build"
SUFFIX=".cpython-$PYTHON_TAG-wasm32-wasi.so"
[ -f "$BUILD/build.ninja" ] && [ -d "$MODS/sklearn/utils" ]
export WASI_CC_FILE_INCLUDES="$BUILD/file-includes.txt" WASI_CC_FILE_INCLUDES_LOG="$BUILD/file-includes.log"
export PYTHONPATH="$B/scipy-cimport:$B/numpy-host:$PYTHONPATH"
names="sklearn/tree/_criterion sklearn/tree/_partitioner sklearn/tree/_splitter sklearn/tree/_tree sklearn/tree/_utils sklearn/utils/_sorting sklearn/neighbors/_quad_tree"
files=""
for name in $names; do files="$files $name$SUFFIX"; done
ninja -j2 -C "$BUILD" $files
for rel in $files; do
    mkdir -p "$(dirname "$MODS/$rel")"
    cp "$BUILD/$rel" "$MODS/$rel"
    while IFS= read -r dep; do
        case "$dep" in /*|-*) printf '%s\n' "$dep";; ?*) printf '%s\n' "$BUILD/$dep";; esac
    done <"$BUILD/$rel.deps" >"$MODS/$rel.deps"
done
printf 'scikit-learn tree module set: '
find "$MODS" -name "*$SUFFIX" | wc -l
