# Native tree API: which part actually builds?

**No native guest pass.** LightGBM 4.6.0's C++ tree reader is the smaller
candidate: compile [the adapter](probe.cc) plus the unmodified
[upstream tree.cpp](https://github.com/lightgbm-org/LightGBM/blob/v4.6.0/src/io/tree.cpp).
The adapter splits a **fixed, reviewed** model at tree records, calls
`LightGBM::Tree(const char*, size_t*)` and `Tree::Predict(const double*)`,
and sums the five responses. It does not implement its own splits.
There is no arbitrary-model or public-input interface. The [existing JSON
scoring result](../native-tree-ml/README.md) is separate; it is not a native
package or C++ inference pass.

## Evidence

* The 4,497-byte [model](model.txt) came from the pinned native LightGBM
  4.6.0 oracle. [make_text.py](make_text.py) emits the booster text and
  host-only scores. All five thresholds and ten leaf values matched the
  earlier JSON dump. Training and this reference calculation ran on the
  host only.
* Under WASI SDK 34, clang++ 23.1.0, C++17, no OpenMP or GPU, the original
  `src/io/tree.cpp` and `src/c_api.cpp` both passed syntax checks. This is
  not a C API link result. The two-translation-unit executable failed to
  link with default C++ exception settings: `__cxa_allocate_exception` and
  `__cxa_throw` were unresolved.
* With `-fwasm-exceptions`, the unresolved pair became `__cpp_exception`
  and `_Unwind_RaiseException`. The SDK's own EH libunwind defines both,
  as checked with `llvm-nm --defined-only`. The subsequent explicit
  `-lunwind` link lost its terminal result. Only the generated model include
  was observed on recovery, **not** a WASM binary. This attempt remains
  **UNCERTAIN**, with no automatic replay. No stub imports were added.
* For XGBoost 3.0.2, the CPU predictor transitively includes collective
  socket code. After supplying the C++ exception header and configuring
  little-endian DMLC without stack traces, the SDK still lacked
  `SO_ERROR`, `SO_RCVTIMEO` and `SO_SNDBUF`. This blocks this translation
  unit, not every possible subset of XGBoost.

[Diagnostics](diagnostics.json) records observed exit statuses and
symbol names, not complete compiler logs. [Inputs](inputs.json) pins the
[SDK](https://github.com/WebAssembly/wasi-sdk/releases/tag/wasi-sdk-34),
both official source tarballs and the exact component hashes. The SDK runs
on x86-64 Linux; the intended guest ABI is single-threaded wasm32-wasip1.

## Reproduction and limits

The supplied build scripts are manual diagnostic recipes. They do not run
a guest. Check SHA-256 before extracting the SDK or using its compiler;
use only the exact matching source archives. No source archives or
binaries are vendored here.

* To inspect the two known linker failures, compare the options in
  [build-wasi.sh](build-wasi.sh) with the recorded attempt flags:
  omit `-lunwind` and `--max-memory=16777216` for the EH-only case and
  also omit `-fwasm-exceptions` for the initial case. The bound is a
  linker option on the proposed probe, not evidence of a runtime limit.
* The XGBoost compiler diagnosis is reproduced by
  `sh probe_xgb.sh SDK_DIRECTORY xgboost-3.0.2.tar.gz NEW_OUTPUT_DIRECTORY`.
  A nonzero compiler exit is expected.
* Do not automatically relaunch an attempt whose terminal is missing.
  Any future independently authorized build needs its own empty output
  directory, terminal record, import/memory review and isolated scoring
  test. Even a verified C++ scorer would not itself import the Python
  package, enable training or update a Site.
