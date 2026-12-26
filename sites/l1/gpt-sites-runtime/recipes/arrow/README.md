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

## Stock compute and Acero provider candidates

The independently measured provider set is **97 genuine stock C++ roles**: the prior 95 plus one Acero PartitionLocks and one core run-end encoding utility role. All 97 previously produced actual Wasm relocatable objects (29,967,739 bytes in those attempts). Independent typed evidence matched 142 prior callable owner identities by exact Wasm type and strong definition (140 with CODE function-index relocation evidence and two address-only). The 22 Acero residual rows record prior role-symbol occurrence counts, not relocation or opcode counts. A separate roster records fourteen independently observed strong Acero definitions; it is not added again to the 142 owner-reference count. This is not transitive provider closure, a link, import, or the original L19 result.

`providers.lock.json` binds the fixed Arrow source archive and every stock source role by SHA-256 and Git blob identity. It records the measured prior references, source owner, actual per-role target profile and required groups. Core roles use `ARROW_EXPORTING`; Acero roles use the independently measured `ARROW_ACERO_EXPORTING` profile, with the same remaining target flags. The plan emits `flagsByProfile`; its compatibility `flags` value is only populated for a single selected profile. The new CLI verifies the selected source archive identity before the compiler and every observed official source dependency afterward; non-SDK generated/header inputs must match the existing lock. SDK headers outside the two pinned archive anchors are observed, not fully provenance-closed. The CLI records actual compile-only objects and dependencies; it does not re-decode the resulting machine symbols or claim the prior object bytes are identical under different build paths.

```sh
python3 arrow_recipe.py plan-providers --group registry-baseline
python3 arrow_recipe.py plan-providers --group cast-core --group selection
python3 arrow_recipe.py plan-providers --group cast-internal --group compute-residual
python3 arrow_recipe.py plan-providers --group row-helpers --group acero-residual
python3 arrow_recipe.py compile-providers --group registry-baseline \
  --source ./arrow-source --profile ./profile --arrow-config ./arrow-config \
  --sdk ./wasi-sdk --arrow-archive /path/to/apache-arrow-20.0.0.tar.gz --out ./provider-native
```

Use repeatable `--group` values `registry-baseline`, `registry-vector`, `registry-aggregate`, `registry-scalar`, `cast-core`, `selection`, `cast-internal`, `compute-residual`, `row-helpers`, `acero-root-factories`, `acero-additional-factories`, `acero-support`, `compute-runtime`, `acero-residual`, `acero-partition-locks`, `compute-ree-helpers`; or exact `--role` paths from the plan. Compile requires an explicit group or role. The build host is Linux x86_64, the target is wasm32-wasip1, and children run with the existing resource limits and network-denial policy. No new CI or Site deployment. The new tests exercise the pinned manifest, selection, exact argument order, and plan without running a compiler or guest.

The two additional groups (`acero-partition-locks`, `compute-ree-helpers`) produced genuine Wasm relocatable objects totaling 27,748 bytes in prior bounded attempts. Independent actual CODE frames and exact Wasm wires matched all eight prior callable owner identities (five Acero, three core). This does not prove an opcode, full native closure, link, or runtime behavior.

### Dataset and Python residual provider candidates

The separate groups `dataset-residual` (5 roles) and `python-residual` (6 roles) use genuine stock source pins and distinct export profiles. Prior actual object bytes were 1,594,423 and 1,025,083, with independently measured 22 and 20 distinct typed owner names respectively (25 dataset role-symbol occurrences; 16 Python CODE-function-index and four other-only names). These counts are not full linker closure or runtime tests.

Select either group with `plan-providers --group dataset-residual` or `--group python-residual`. For future `compile-providers`, the dataset profile also requires explicit `--thrift-config`, `--thrift-source` (the Thrift C++ source include directory), and `--boost-include`; none supplied selected dependencies in the five measured compiles, so any newly selected unpinned dependency fails closed. Python additionally requires `--cpython-include`, `--numpy-include`, `--snappy-config`, `--zlib-include` and `--api` (generated API headers). No raw objects or private file paths are included.

### Dataset writer/init and Python helper candidates

Two Writer/init objects totaling 208,244 bytes gave five distinct strong typed owner identities across six prior role-symbol rows (five CODE function-index rows / 16 relocations, plus one legacy no-captured-reference Initialize row). Three Python helper objects totaling 169,652 bytes gave 52 prior CODE-index role-symbol rows / 43 unique strong typed identities (167 relocations). Eight additional CIntFromPython instances (23 relocations) are actual weak definitions with exact Wasm wires and CODE/COMDAT evidence (flags 5), not strong definitions or final linker choices. The strong-only target remains HOLD and no instances were inferred from missing symbols.

Select `dataset-writer-init` and `python-helper-residual` with `plan-providers --group …`. The same Dataset and Python profiles and explicit input roots apply. The previous 113-role expansion reported 232 distinct prior measured strong identities and separately eight weak candidates, without turning weak candidates into strong or claiming complete closure. The compile-only CLI reproduces candidate targets and dependency checks, not the prior typed verification or final linker selection. No raw object, source body, private input path, guest execution, or Site activation.

### Dataset projector and scan-node candidates

Select the source-pinned stock group `dataset-projector-scan-node` with `plan-providers --group dataset-projector-scan-node`. The same Dataset profile and explicit include roots apply. Prior genuine objects measured 19,896 bytes and 237,129 bytes with 623 and 814 dependency rows respectively. Independent actual strong definitions and equal Wasm wires matched CheckProjectable (two prior caller rows / three CODE function-index relocations) and InitializeScannerV2 (one prior caller row / one CODE function-index relocation). The previous finite expansion totaled 115 roles and 234 distinct prior strong identities (228 CODE function-index, six other-only); the eight separate Python-helper weak candidates and strong-only HOLD are unchanged. No full link, final archive-member selection, COMDAT survival, guest, or Site claim.

### Python reader and benchmark candidates

Select the stock source-pinned group `python-reader-benchmark` with `plan-providers --group python-reader-benchmark`. It uses the existing Python provider profile and explicit include roots. The prior compile-only objects were 881 bytes (benchmark) and 34,154 bytes (IPC), with 811 and 857 dependency rows, respectively. Independent actual strong definitions (flags 0), CODE frames and exact Wasm wires matched three prior `pyarrow/lib` callable identities: Benchmark_PandasObjectIsNull (one CODE function-index reference), PyRecordBatchReader::Make and CastingRecordBatchReader::Make (one reference each). The benchmark used target NumPy headers; both used target CPython headers. These are three distinct prior strong candidate identities, not final linkage or opcode/runtime proof. The finite plan now totals 117 roles and 237 distinct prior measured strong identities (231 CODE function-index, six other-only); the eight earlier weak CODE/COMDAT candidates and their strong-only target HOLD remain separate. No full link, final archive-member selection, COMDAT survival, guest, or Site claim.

### Bit and decimal utility provider candidates

The two stock source-pinned groups `bit-utilities` (four roles) and `decimal-utilities` (two roles) use the existing measured core WASIp1 C++17 profile. Previous genuine compile-only objects totaled 34,944 bytes and 132,758 bytes, respectively, with 2,361 and 1,292 dependency rows. Independent actual Wasm wires, strong flags 0 and physical CODE frames match 16 prior bit owner identities (145 role-symbol rows, 4,879 CODE function-index relocations) and 97 prior decimal owner identities (263 rows, 3,233 relocations). These are counts of prior relocation evidence, not opcode execution or linker selection. The separate 16 Array/Builder names (24 rows, 34 references) are not covered by the decimal group.

```sh
python3 arrow_recipe.py plan-providers --group bit-utilities --group decimal-utilities
python3 arrow_recipe.py compile-providers --group bit-utilities --group decimal-utilities \
  --source ./arrow-source --profile ./profile --arrow-config ./arrow-config \
  --sdk ./wasi-sdk --arrow-archive /path/to/apache-arrow-20.0.0.tar.gz --out ./bit-decimal-native
```

Before the following increment, the finite plan contained 123 genuine candidates and 350 distinct prior measured strong identities (344 CODE function-index, six other-only); the eight earlier Python-helper weak CODE/COMDAT candidates remain separate with their strong-only target HOLD. A separate roster preserves the fourteen already observed strong definitions. Build host Linux x86_64, target wasm32-wasip1. The same explicit roots, pinned archive and dependency checks, partial SDK provenance, bounded child policies and fresh outputs apply. No new per-role CMake database, full link, COMDAT survival, original scientific calculation, guest or Site activation is established. The plan and synthetic tests do not run a compiler.


### Datum, ArrayBuilder base and buffer provider candidates

The stock group `datum-builder-buffer` adds three exact source-pinned core WASIp1 C++17 roles: `array/builder_base.cc`, `datum.cc` and `buffer.cc`. Their previous genuine compile-only objects totaled 224,870 bytes, with 2,072 dependency rows, four warnings and zero error lines. Independent fresh saved-object machine decoding confirmed 29 distinct strong flags-0 definitions, physical CODE frames and exact Wasm wires corresponding to 258 prior role-symbol rows and 1,580 CODE function-index relocations. Three additional free Builder owner names (13 prior rows, 193 CODE relocations) were not defined or used in these three measured objects; they remain a separate scoped HOLD, not global absence or a strong definition claim.

```sh
python3 arrow_recipe.py plan-providers --group datum-builder-buffer
python3 arrow_recipe.py compile-providers --group datum-builder-buffer \
  --source ./arrow-source --profile ./profile --arrow-config ./arrow-config \
  --sdk ./wasi-sdk --arrow-archive /path/to/apache-arrow-20.0.0.tar.gz --out ./datum-builder-buffer-native
```

The previously measured finite plan contains 126 roles and 379 distinct prior measured strong identities (373 CODE function-index, six other-only), eight separately retained weak CODE/COMDAT candidates and their earlier strong-only target HOLD, plus fourteen separately observed strong definitions. The separate free Builder HOLD is not counted among strong or weak owners. Existing source and archive pins, target profile, bounded compile-only execution and dependency checks remain unchanged; no per-role CMake database, final link, COMDAT survivor, calculation, guest or Site result is established.

### Table-to-DuckDB registration source candidates

The new source-only candidate plan adds four exact official Arrow 20.0.0 translation units: core `table.cc`, `record_batch.cc`, `c/bridge.cc`, and dataset `dataset/scanner.cc`. The finite plan now contains 130 roles, but all 379 prior strong measured owner identities, eight separate weak candidates, and three scoped missing owners are unchanged; there are zero newly measured typed owner identities. The two new groups use the existing core and dataset profiles and the same explicit dataset include roots.

```sh
python3 arrow_recipe.py plan-providers --group table-c-stream-core --group table-dataset-scanner
```

The genuine DuckDB 1.3.0 PyArrow Table registration branch uses the dataset scanner and a RecordBatchReader C stream export; registering a raw capsule instead is a different dispatch path. Existing generated `lib.cpp` and `_dataset.cpp` pins and prior native compile-only evidence are retained, not repeated. Current object custody and type/link closure, generated extension package importability, original calculation, C-stream lifetime and release at runtime, and Site execution remain unverified. This narrow shared route is separate from any original workload that requires actual Polars or Parquet operations.
