# Arrow 20.0.0 / PyArrow for WASIp1

This is an offline, input-pinned **source and compile-only recipe** for the existing GPT Sites runtime target `wasm32-wasip1`. The fixed L19 calculation creates an Arrow table, writes and reads Parquet, passes the same table to Polars and DuckDB, and checks the grouped sums `[3, 4]`. The recipe is not a substitute for that calculation.

Previously measured evidence: six genuine Cython-generated C++ extension objects and five genuine `arrow_python` helper objects compiled successfully; seven measured directly called helper symbols matched definitions by exact Wasm function type. The actual helper target uses `ARROW_PYTHON_EXPORTING` (fixed Python CMakeLists.txt), and only `pyarrow.cc` adds the upstream Clang cast-qual warning suppression. The C++ compiler uses the previously measured WASIp1 exception profile, C++17 and release flags. Those are compile-only results, not a full package link, complete provider closure, import, original guest execution or formal Site update.

## Inputs

`inputs.lock.json` contains exact SHA-256 byte pins from the verified material. The Arrow release, Snappy, Thrift and Cython pure wheel pins identify the observed archive bytes. Obtain them separately from the upstream releases, then verify; this recipe performs no downloads. The exact historical trimmed Boost material is identified separately and is not the full official Boost release. No private artifact, private paths, credentials, raw object, source archive or runtime is committed here. The source-only profile patch includes exact upstream license/notice and prominent change documentation; see PROFILE_CHANGES.md.

Remaining externally prepared inputs are named, not hidden: three exact generated Arrow CMake configuration headers, the two Snappy generated headers, zlib headers, CPython 3.13.18 and NumPy 2.4.6 target headers, NumPy Cython site context and the extracted SDK34 toolchain. The lock verifies the listed role bytes. For actual compile dependencies under the official Arrow source root, the script additionally matches every selected dependency byte pin against the exact authenticated Arrow archive. The SDK check covers two target archives and the reported Clang 23.1.0-wasi-sdk version; active SDK headers outside those pins are measured in the receipt, **not** independently bound to a complete SDK release archive. A successful compile is therefore not full exact-material reproduction. The source profile overlay can be generated using the included exact source-only transformation; configuration-header generation is not recreated by this recipe yet. A clean checkout alone therefore does not establish a complete reproducible Arrow build. Do not use a substitute header or fabricate a platform capability.

## Run (local/offline)

```sh
python3 arrow_recipe.py verify-archive arrow-source /path/to/apache-arrow-20.0.0.tar.gz
python3 arrow_recipe.py stage-source --archive /path/to/apache-arrow-20.0.0.tar.gz --out ./arrow-source
python3 apply_profile.py --source ./arrow-source --out ./profile
python3 arrow_recipe.py sourcegen --source ./arrow-source --profile ./profile \
  --numpy-site ./numpy-site --cython-wheel /path/to/Cython-3.0.12-py2.py3-none-any.whl --out ./sourcegen
python3 arrow_recipe.py preflight --source ./arrow-source --profile ./profile \
  --arrow-config ./arrow-config --snappy-config ./snappy-config --zlib-include ./zlib-include \
  --cpython-include ./cpython-include --numpy-include ./numpy-include --sdk ./wasi-sdk \
  --generated ./sourcegen/generated --api ./sourcegen/api --arrow-archive /path/to/apache-arrow-20.0.0.tar.gz
python3 arrow_recipe.py compile --source ./arrow-source --profile ./profile \
  --arrow-config ./arrow-config --snappy-config ./snappy-config --zlib-include ./zlib-include \
  --cpython-include ./cpython-include --numpy-include ./numpy-include --sdk ./wasi-sdk \
  --generated ./sourcegen/generated --api ./sourcegen/api --arrow-archive /path/to/apache-arrow-20.0.0.tar.gz --out ./native \
  --role helper:pyarrow
```

Omit the repeatable `--role` option to compile only the eleven locked roles (six generated extensions and five helpers), never the full library. Fresh output directories are required. Tool execution is deliberately limited to Linux x86_64 with bounded address space, CPU, file size and child time, and socket/network syscall denial; any unavailable child policy fails closed. Exact generated source pins and actual dependency count are checked. Target compiler output receipts include actual dependency role paths relative to explicitly provided roots and byte pins. Both real failures and observer failures must remain evidence. Local compiler diagnostics may contain local paths; do not publish them. No archive/link/import/guest actions are implemented.

The profile patch tests verify the exact eight-role/34-span structure, synthetic hash failure checks, and full license/notice file pins. The tests (`python3 -m unittest discover -s . -p 'test_*.py'`) use only temporary fixtures to verify source pin, path handling, source staging, dependency-root, official archive dependency and manifest rules. A separate local host-only fixture verifies bounded resource settings and that creating a socket is denied. They are **not** native or guest evidence. No new CI workflow has been added; existing workflow path filters do not certify this recipe. License/distribution gate and deployment remain separate.

## Stock compute provider candidates

The independently measured provider set is **61 genuine stock C++ roles** (39 registry owners, 10 cast/core function providers, three selection helpers, one internal cast provider, and eight residual compute/array helpers). All 61 previously produced actual Wasm relocatable objects (26,583,999 bytes in those attempts), and independent bytes-in analysis matched 92 prior callable owner references by exact Wasm type and strong definition (90 CODE function-index relocation references and two prior address-only references). This is not an opcode-level reachability claim. This is not complete transitive provider closure, a link, an import, or the original L19 result.

`providers.lock.json` binds the fixed Arrow source archive and every stock source role by SHA-256 and Git blob identity. It records the measured prior references, source owner, actual target profile and required groups. The new CLI verifies the selected source archive identity before the compiler and every observed official source dependency afterward; non-SDK generated/header inputs must match the existing lock. SDK headers outside the two pinned archive anchors are observed, not fully provenance-closed. The CLI records actual compile-only objects and dependencies; it does not re-decode the resulting machine symbols or claim the prior object bytes are identical under different build paths.

```sh
python3 arrow_recipe.py plan-providers --group registry-baseline
python3 arrow_recipe.py plan-providers --group cast-core --group selection
python3 arrow_recipe.py plan-providers --group cast-internal --group compute-residual
python3 arrow_recipe.py compile-providers --group registry-baseline \\
  --source ./arrow-source --profile ./profile --arrow-config ./arrow-config \\
  --sdk ./wasi-sdk --arrow-archive /path/to/apache-arrow-20.0.0.tar.gz --out ./provider-native
```

Use repeatable `--group` values `registry-baseline`, `registry-vector`, `registry-aggregate`, `registry-scalar`, `cast-core`, `selection`, `cast-internal`, `compute-residual`; or exact `--role` paths from the plan. Compile requires an explicit group or role. The build host is Linux x86_64, the target is wasm32-wasip1, and children run with the existing resource limits and network-denial policy. No new CI or Site deployment. The new tests exercise the pinned manifest, selection, exact argument order, and plan without running a compiler or guest.
