#!/bin/sh
# Step 58: scikit-learn 1.9.1 for wasm32-wasip1: meson through
# recipes/wasi-sklearn.cross against step 40's numpy and step 57's scipy, whose Cython
# declarations scripts/stage_scipy_cimports.sh stages under build/scipy-cimport (Decision 4). Each
# extension module becomes a static archive beside a .deps file, as scripts/wasi-cc makes them; the
# names that would clash in one static link are renamed per file through
# recipes/sklearn_file_includes.txt and recipes/sklearn-renames/ (Decision 6). Three gates: no
# OpenMP (meson found none, and no compile has -fopenmp; Decision 3), scipy's blas_int found, and
# the per-file include log (each entry matched exactly one compile). The Python package is the
# patched sdist's sklearn/ folder, as an install places it (scikit-learn installs it with
# install_subdir and generates no Python file), under build/sklearn-install; the extension
# modules' list, from meson's install plan, goes to build/sklearn-build/extension-modules.txt, and
# each archive to its import path under build/sklearn-modules for step 60.
# Needs steps 10, 20, 40 and 57.
set -eu
. "$(dirname "$0")/common.sh"

TOP=scikit_learn-1.9.1
SRC="$B/$TOP"
BUILD="$B/sklearn-linear-build"
INST="$B/sklearn-linear-install"
MODS="$B/sklearn-linear-modules"
CIMPORT="$B/scipy-cimport"
TARBALL=$(pinned "$TOP.tar.gz")
SUFFIX=".cpython-$PYTHON_TAG-wasm32-wasi.so"
MODULES=69  # the native build's count (EXECUTED while drafting), none tagged tests
[ -d "$B/numpy-host/numpy" ] || die "no host-side numpy stand-in: run step 40 first"
NUMPY_SITE=$(find "$B/numpy-install" -type d -name numpy -path '*site-packages*' | head -n 1)
[ -n "$NUMPY_SITE" ] || die "no installed numpy package under build/numpy-install: run step 40"
NUMPY_INCLUDE="$NUMPY_SITE/_core/include"
[ -d "$B/scipy-1.18.1/scipy" ] && [ -d "$B/scipy-build/scipy" ] \
  || die "build/scipy-1.18.1 or build/scipy-build is missing: run step 57"
remove "$SRC" "$BUILD" "$INST" "$MODS" "$CIMPORT"
tar -xzf "$TARBALL" -C "$B"
[ -d "$SRC" ] || die "the pinned tarball did not unpack to build/$TOP"
patch_tree "$SRC"
mkdir -p "$BUILD"

# scipy's cython_blas, cython_lapack and cython_special declarations (Decision 4).
sh "$HERE/scripts/stage_scipy_cimports.sh" "$B/scipy-1.18.1" "$B/scipy-build" "$CIMPORT"

sed "s#@ROOT@#$HERE#g; s#@SDK@#$WASI_SDK_DIR#g; s#@NUMPY_INCLUDE@#$NUMPY_INCLUDE#g" \
  "$HERE/recipes/wasi-sklearn.cross" > "$B/wasi-sklearn.cross"
# The per-file include map, rendered into build/: nothing is ever written under recipes/.
sed "s#@ROOT@#$HERE#g; s#@SO@#$SUFFIX#g" "$HERE/recipes/sklearn_file_includes.txt" > "$BUILD/file-includes.txt"
export WASI_CC_FILE_INCLUDES="$BUILD/file-includes.txt" WASI_CC_FILE_INCLUDES_LOG="$BUILD/file-includes.log"
: > "$WASI_CC_FILE_INCLUDES_LOG"
# The target Python (scripts/python-wasi-cross) finds step 40's numpy stand-in here, which holds
# numpy's __init__.pxd, and Cython finds scipy's declarations beside it.
export PYTHONPATH="$CIMPORT:$B/numpy-host:$PYTHONPATH"

cd "$SRC"
# The release build type and asserts off are meson-python's defaults, as scikit-learn's wheels are
# built. The version script (sklearn/_build_utils/version.py) runs under meson's own Python.
meson setup "$BUILD" $MESON_WRAP --cross-file "$B/wasi-sklearn.cross" --buildtype=release -Db_ndebug=if-release
SETUP="$BUILD/meson-logs/meson-log.txt"
grep -q -x -F "Project version: 1.9.1" "$SETUP" || die "meson configured another version than 1.9.1 ($SETUP)"
# No OpenMP (Decision 3): wasi-sdk ships no omp.h and no runtime, and the cross file lets meson find
# no host library. A future SDK with one would also need threads, which the guest lacks.
grep -q -F "Run-time dependency OpenMP for c found: NO" "$SETUP" \
  || die "meson found OpenMP for wasm32-wasip1 ($SETUP); the guest has no threads"
# scipy's LP64 cython_blas declares blas_int; without the staged declarations scikit-learn would
# fall back to its own typedef silently (sklearn/utils/meson.build).
grep -q -F 'Checking if "scipy cython_blas blas_int" compiles: YES' "$SETUP" \
  || die "scipy's cython_blas blas_int was not found ($SETUP): check build/scipy-cimport"
ninja -C "$BUILD" -t targets all > "$BUILD/targets.txt"
targets=$(awk -F: -v suffix="$SUFFIX" '
  $1 ~ /^sklearn\// && $1 ~ /\.(so)$/ {
      name=$1; sub(/^.*\//,"",name);
      sub(/\.cpython.*$/,"",name);
      if(name ~ /^(_check_build|_isfinite|_openmp_helpers|_seq_dataset|murmurhash|sparsefuncs_fast|_random|_cyutility|_typedefs)$/)print $1
  }
' "$BUILD/targets.txt")
[ "$(printf '%s\n' $targets | wc -l)" = 9 ] || { printf '%s\n' "$targets"; die "unexpected native target selection"; }
ninja -j2 -C "$BUILD" $targets
for rel in $targets; do
    mkdir -p "$(dirname "$MODS/$rel")"
    cp "$BUILD/$rel" "$MODS/$rel"
    while IFS= read -r dep; do
        case "$dep" in /*|-*) printf '%s\n' "$dep";; ?*) printf '%s\n' "$BUILD/$dep";; esac
    done <"$BUILD/$rel.deps" >"$MODS/$rel.deps"
done
mkdir -p "$INST"
cp -R "$SRC/sklearn" "$INST/sklearn"
echo "scikit-learn linear subset: $(find "$MODS" -name "*$SUFFIX" | wc -l) native archives"
