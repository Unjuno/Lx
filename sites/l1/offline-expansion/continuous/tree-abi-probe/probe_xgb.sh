#!/bin/sh
# A compiler diagnostic only: this intentionally does not link or run any binary.
# Usage: sh probe_xgb.sh SDK_DIRECTORY XGBOOST_SOURCE_TARBALL NEW_OUTPUT_DIRECTORY
set -eu
cxx=$(CDPATH='' cd -- "$1/bin" && pwd)/clang++
mkdir "$3"
printf '%s  %s\n' 0ea95fef12313f8563458bbf49458db434d620af27b1991ddb8f46806cb305a5 "$2" | sha256sum -c -
tar --no-same-owner -xzf "$2" -C "$3"
cd "$3/xgboost-3.0.2/cpp_src"
"$cxx" --target=wasm32-wasip1 -std=c++17 -Iinclude -Idmlc-core/include -Isrc \
  -DDMLC_LOG_CUSTOMIZE=1 -DDMLC_USE_CXX11=1 -include exception -DDMLC_LOG_STACK_TRACE=0 \
  -DDMLC_CMAKE_LITTLE_ENDIAN=1 -fsyntax-only -ferror-limit=3 src/predictor/cpu_predictor.cc
