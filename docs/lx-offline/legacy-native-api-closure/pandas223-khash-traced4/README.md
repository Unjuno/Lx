# Pandas 2.2.3: ownership of four khash allocation helpers

This is a small, reproducible **source preparation** step and a record of a measured static-Wasm object frontier. It is not a complete Pandas build, a linked interpreter, a WebAssembly guest result, or an LX Site admission.

## Why the change is needed

The unmodified Pandas 2.2.3 header `pandas/_libs/include/pandas/vendored/klib/khash_python.h` defines four externally linked allocation helpers. Each C translation unit that includes it can therefore define the same four strong symbols. The old measured hashtable, algos and interval objects had three strong owners of each name. The selected old native callers had no external undefined reference to these four helpers.

The repair adds exactly the seven-byte prefix `static ` to each of the four definition lines: `traced_malloc`, `traced_calloc`, `traced_realloc`, and `traced_free`. This is **static, not static inline**. Their signatures, allocation behavior, CPython version guards, trace domain 424242, Track/Untrack calls, macro aliases and all remaining bytes are unchanged. No weak symbols, duplicate-definition linker option, dummy allocator, or tracing removal is used. The independent scope does not establish that every other Pandas translation unit is safe to include unchanged.

## Pinned stock input and derivative

Obtain Pandas v2.2.3 from the official upstream [immutable commit](https://github.com/pandas-dev/pandas/tree/0691c5cf90477d3503834d983f69350f250a6ff7). This tool does not fetch or install it. The [exact header](https://github.com/pandas-dev/pandas/blob/0691c5cf90477d3503834d983f69350f250a6ff7/pandas/_libs/include/pandas/vendored/klib/khash_python.h) must be present in your stock checkout.

| Header | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Unmodified stock | 13,318 | `727209adb2370bb68969650a70abbb99366bec41c403f84658d8aa3376947b80` | `5a933b45d9e211c5e4ceb02570576e077944ac8c` |
| Derived header | 13,346 | `e0e285edce3d14f641896ec24ba99c56800c0059e6fad4158664c7fd75acf255` | `d75851914e559adaa546ed9bae1491e3af7cd7db` |

The script validates both full content pins, requires exactly one occurrence of each complete definition line, applies all four prefixes, and verifies the exact inverse. It checks only this input header; use a verified stock checkout for the other compilation inputs. The stock header is not vendored here and must not be replaced in place.

Run the standalone standard-library recipe on an existing host checkout:

```sh
recipe=docs/lx-offline/legacy-native-api-closure/pandas223-khash-traced4
python3 -IB "$recipe/prepare_khash_traced4.py" check "$PANDAS_STOCK"
python3 -IB "$recipe/prepare_khash_traced4.py" build "$PANDAS_STOCK" "$FRESH_OVERLAY"
```

`PANDAS_STOCK` is a canonical stock checkout root. `FRESH_OVERLAY` must be a new directory outside that checkout, under an existing canonical parent. The build command writes exactly one derived header under the same relative path in that new root, does not overwrite an existing root or leaf, and verifies the same open file after writing. The pure transform uses only the standard library; the safe filesystem wrapper requires supported POSIX directory-fd and no-follow operations (for example, a Linux GitHub runner or local build host). A failed partial root is not silently removed or reused.

The tests are separate from CI workflow settings. The first command exercises only synthetic lexical and pin-rejection controls. Supplying the exact stock checkout enables the four additional real-stock source tests, including fresh-output readback and rejection of an existing or overlapping output root. Without the environment variable those real-stock tests are explicitly skipped, not reported as actual-source passes.

```sh
python3 -IB "$recipe/test_prepare_khash_traced4.py" -v
LX_PANDAS223_STOCK_ROOT="$PANDAS_STOCK" \
  LX_PANDAS223_TEST_PARENT="$SCRATCH" \
  python3 -IB "$recipe/test_prepare_khash_traced4.py" -v
```

The real-stock write test requires an explicit existing canonical scratch directory outside the stock checkout as its test parent; it checks this before creating temporary output. Temporary test output is removed by its test context. These commands do not compile or execute Pandas or a Wasm guest. In an isolated local fixture containing only the exact official header and these two scripts, all seven tests passed (three synthetic guards and four exact-stock tests, Python 3.13.5, no skips). This is a header-only source test result, not a complete checkout test or a GitHub CI result.

## Use in the scoped compile preparation

The measured host preparation used Cython 3.0.12 and the target profile CPython 3.13.18, NumPy 2.2.6, WASI SDK 34 / Clang 23, `wasm32-wasip1`. It retained the generated C translation units from the genuine stock `pandas/_libs/hashtable.pyx`, `algos.pyx`, and `interval.pyx`. In each measured dependency-only command, the derivative overlay was inserted before the original Pandas include root; the original klib directory remained a quoted-include search path for the unchanged `khash.h` sibling.

For the three consumer translation units, keep the exact already-measured target compiler, sysroot, resource directory, host/target CPython and NumPy generated headers, other include flags and source inputs. Insert these include arguments before the stock Pandas include argument:

```text
-I<FRESH_OVERLAY>/pandas/_libs/include
-iquote <PANDAS_STOCK>/pandas/_libs/include/pandas/vendored/klib
-I<PANDAS_STOCK>/pandas/_libs/include
```

The measured C11 profile used `-DNPY_NO_DEPRECATED_API=0` and `-DNPY_TARGET_VERSION=NPY_1_21_API_VERSION`. First verify `-M` dependency rows; in the measured three roles they were 236, 236 and 241 (713 total), in the same order, with only the `khash_python.h` path/metadata substitution. Then compile once with `-MD/-c` to new object names and independently verify the actual dependency and typed symbol evidence. This recipe does not reconstruct the full historical generated-source build environment or provide a complete compiler command for unrelated roles.

## Measured static frontier and what remains

See [evidence.json](evidence.json) for the observed counts and corrections. The current 13 selected objects were genuinely compiled with exit code zero and independently checked. They total 13,424,717 raw object bytes; the previously read selected evidence (including dependency files, diagnostics and receipts) totals 14,124,611 bytes. The four traced global names are absent, and the 58 selected strong definitions have no duplicate name. The 1,315 measured undefined caller-role rows and 75,159 relocation references are all classified against the measured internal, linker-managed and selected external candidate roster. This is a **direct typed candidate classification**, not a static link. CPython's six newly required names were verified through four selected archive owners, including five callable wires and one DATA storage extent; that storage extent does not establish caller layout or initialization.

The replacement hashtable and algos objects retain the four local helpers with the measured call reference counts and the CPython tracking imports. In interval the wrappers were historically unused; the corrected compiler eliminated those local wrappers and four associated undefined rows, with the measured reference-count differences in the evidence. The old recovered algos object had structural proof only, not an observed prior compiler exit code; the corrected object has a new genuine RC0 receipt.

The remaining gates include other native roles, transitive provider and archive-member closure, actual strict link, correct builtin registration, import, genuine numeric behavior and same-result verification. This procedure does not change the historical Site migration tally and is not the separately measured current Site Pandas 3.1.0 compatibility test. No private runtime, whole object blobs, user data, or internal build paths are supplied. Existing CI is unchanged; local source-test results are kept distinct from any natural CI runs.
