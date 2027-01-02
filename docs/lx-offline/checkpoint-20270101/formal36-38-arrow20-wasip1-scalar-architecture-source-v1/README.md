# Arrow 20 WASIp1 scalar architecture recognition

This inert source-only checkpoint preserves one small, reversible compatibility correction to the genuine stock Apache Arrow 20 CMake processor recognition path. It is not a compiled library, generated configuration, dependency lock distribution, production deployment or scientific acceptance. It supplements the [prior static binding candidate](../formal36-37-stock-PyArrow-Rasterio-static-binding-source-v1/README.md) and [Cython generation checkpoint](../formal36-arrow20-cython330-sequential-gil-source-v1/README.md); it does not replace them.

## Exact upstream and patch scope

- Arrow 20 official upstream [commit `3ad0370a04ccdae638755b94c3c31c8760a11193`](https://github.com/apache/arrow/tree/3ad0370a04ccdae638755b94c3c31c8760a11193), stock [`cpp/cmake_modules/SetupCxxFlags.cmake`](https://github.com/apache/arrow/blob/3ad0370a04ccdae638755b94c3c31c8760a11193/cpp/cmake_modules/SetupCxxFlags.cmake).
- Genuine [WASI SDK 34](https://github.com/WebAssembly/wasi-sdk/tree/5a0bf653a1a06e1c18867567c5937006d3394a69) target toolchain and sysroot. No substitute system, processor or compiler target variables.
- Retain the exact existing Apache Arrow upstream license and notices located at [profile-LICENSE.txt](../../../../sites/l1/gpt-sites-runtime/recipes/arrow/profile-LICENSE.txt) and [profile-NOTICE.txt](../../../../sites/l1/gpt-sites-runtime/recipes/arrow/profile-NOTICE.txt) (Git blobs `7d5de9e3bfeb7d25621faf43daabe2efd4ed25af` and `2089c6fb20358ccf5e3a58ea27a234555b923f6b`). The patch identifies the modification, preserves stock context, and does not replace the upstream source notices.

| Source or patch | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Stock `SetupCxxFlags.cmake` | 34336 | `ed1598cc92fffe8aa07ed04c5076ea16c25059d7d76e4b198edd9534bef68dc2` | `fdb28b540e2d22766e62eee0d235373c245a24ff` |
| Patched `SetupCxxFlags.cmake` | 34898 | `840db52d1895de02591f7a9796ffee1900925092285a9751c581c55aaf50e567` | `939084e285b2615ff024c0e6825dacfadb0a953a` |
| Forward patch | 1005 | `7347796f47203cbd67526c7972864f53b04f21649a671e5a4692b671cd54a0de` | `75464e21b823808507fbdf5309733db266c584e9` |
| Inverse patch | 1005 | `27c8f4542a3d7daa4407d908a997cea3015673573b0f9473a30f6fe947709355` | `d7a832015bfd92614b9a4662d13dedfb752221bb` |

Apply the forward patch once in an independently authenticated fresh stock root after checking the exact full old file and unique context; use `patch -p1 --dry-run --forward` first. Rejoin the full patched SHA-256 and Git blob. In a separate source verification, the exact inverse patch reproduces the complete original file. Both artifacts are ordinary textual source patches, not an installer.

The prior genuine target compiler and executable C/CXX ABI probes succeeded, but the stock configuration stopped with the missing processor-recognition diagnostic "Unknown system processor". The patch adds exactly nine lines and removes none. In the stock automatic processor selection, after the existing Emscripten branch, recognize only actual `CMAKE_SYSTEM_NAME=WASI` and `CMAKE_SYSTEM_PROCESSOR=wasm32`. That branch requires actual C and CXX compiler targets both `wasm32-wasip1`, pointer width four bytes and both stock SIMD settings `NONE` before setting `ARROW_CPU_FLAG=wasm32`. It fails closed on mismatch. No unrelated architecture path, Emscripten linker behavior, existing SIMD backend or stock default is changed; this is not a SIMD implementation. Do not predefine `ARROW_CPU_FLAG`, spoof the target toolchain, force try-compile result variables, or bypass genuine compiler/executable ABI probes.

## General stock configuration recipe

Use actual authenticated Arrow source plus this patch, the genuine selected stock SDK toolchain file, CMake and stock Unix Makefiles generator. All paths below are parameters for an owned bounded run with fresh output, current source/tool identity, actual resource accounting and no implicit source acquisition. This example gives the exact source-selected profile options, not a complete historical command receipt or permission to execute. In the actual toolchain, require genuine WASI/wasm32 metadata, C/CXX target wasm32-wasip1, and current compiler-proven pointer width and little-endian target. Keep executable C/CXX try-compile behavior.

```sh
"$CMAKE" -S "$ARROW_SOURCE/cpp" -B "$BUILD" -G "Unix Makefiles" \
  -DCMAKE_TOOLCHAIN_FILE="$WASI_TOOLCHAIN_FILE" \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_EXPORT_COMPILE_COMMANDS=ON \
  -DARROW_BUILD_STATIC=ON \
  -DARROW_BUILD_SHARED=OFF \
  -DARROW_PARQUET=ON \
  -DARROW_IPC=ON \
  -DARROW_FILESYSTEM=ON \
  -DARROW_DATASET=ON \
  -DARROW_ACERO=ON \
  -DARROW_COMPUTE=ON \
  -DARROW_WITH_SNAPPY=ON \
  -DARROW_WITH_ZLIB=ON \
  -DPARQUET_MINIMAL_DEPENDENCY=OFF \
  -DARROW_PYTHON=OFF \
  -DARROW_DEPENDENCY_SOURCE=BUNDLED \
  -DARROW_WITH_RE2=ON \
  -DARROW_WITH_UTF8PROC=ON \
  -DARROW_MIMALLOC=OFF \
  -DARROW_JEMALLOC=OFF \
  -DARROW_ENABLE_THREADING=OFF \
  -DARROW_SIMD_LEVEL=NONE \
  -DARROW_RUNTIME_SIMD_LEVEL=NONE \
  -DARROW_USE_PRECOMPILED_HEADERS=OFF \
  -DARROW_BUILD_TESTS=OFF \
  -DARROW_BUILD_BENCHMARKS=OFF \
  -DARROW_BUILD_EXAMPLES=OFF \
  -DARROW_BUILD_UTILITIES=OFF \
  -DARROW_BUILD_INTEGRATION=OFF
```

This profile keeps genuine static core, Parquet, IPC, filesystem, Dataset, Acero, compute, Snappy, zlib, RE2 and UTF8PROC. The stock Table-to-Dataset/Acero route is retained until an actual equivalent selected consumer proves otherwise. The stock deprecated `ARROW_PYTHON=OFF` flag is not an assertion that real PyArrow native bindings are unnecessary; the separately selected stock PyArrow binding profile remains mandatory. No Parquet minimal-dependency binary workaround. The real stock system allocator and stock no-OS-thread serial executor are selected for this target, rather than fabricated allocators or thread APIs. Threading, host and runtime SIMD throughput are not claimed. Build-only examples/tests/benchmarks/utilities/integration are not admitted in this native candidate; original scientific acceptance tests must still run.

`ARROW_DEPENDENCY_SOURCE=BUNDLED` means actual required official upstream dependency material must be supplied and verified when that stock target needs it. It does not authorize hidden network fetch, missing provider substitutes, a fake archive or disabling required functions to make the configuration pass. Inspect the generated target graph, complete dependencies, compile database and exact stock flags; fail on any unavailable required provider, unrecognized dependency, unrelated source change or incompatible target. Use a real CMake configure in a fresh build root with no external network actor. Not all core/Parquet or Python binding providers have been physically admitted.

## Evidence boundary

The selected real derived configure completed with return code zero; real stock SDK Clang 23.1.0 C and CXX executable ABI probes completed successfully. The generated graph and compile database identified 22 actual Array object roles for the selected stock Array target, with no reachable external target in that selected graph. This is the actual configure/graph boundary, at which the Array object build itself was not yet executed. It is not proof of the entire Arrow or Parquet provider closure or its scientific behavior.

The separate native Array object compilation, complete core/PyArrow provider closure, strict final same-guest CPython link, exact original Arrow/Polars/DuckDB and base regression computation, durable retrieval, and module/aggregate capacity remain distinct acceptance stages. This checkpoint records only the source correction and observed configure/selected graph, not outcomes of any later build. No generated configuration, compile database, binary, private material, actual built pin or owner receipt is distributed here. A capacity or formal completion gain has not been established.
