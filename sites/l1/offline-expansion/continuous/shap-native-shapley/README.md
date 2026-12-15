# The upstream TreeSHAP C++ kernel in local WASI

One metered call to the original SHAP v0.47.2 path-dependent C++ kernel matched
all eight contributions, four baselines and four reconstructed predictions.
Elapsed inside the call was 6.081 ms, with 1387 of 2,000,000 fuel ticks.
This is not the SHAP Python distribution, its TreeExplainer API, or a Sites run.

Run `python3 -IB verify_receipt.py` to check the saved outputs via the separate
exact coalition oracle. That command does not run WASI. The run and source
receipts are text only; the upstream header and binaries are not bundled.

Build inputs: upstream shap/shap commit fa8c184021ffd851e73575cb87fdecf9d796f1a6,
`shap/cext/tree_shap.h` Git blob 9570ed824c9943aabd793afa5d0f49e51ab6c41d,
MIT LICENSE blob 10ad600d6ac6ced9c6cc4ab9798f9d1d39e4c0a0. Build with WASI SDK 34
and original CPython 3.15.2 headers (including generated WASI pyconfig.h);
the referenced Python progress helper is not linked or executed. Link with
`--target=wasm32-wasip1 -std=c++17 -Oz -g0 -fno-exceptions -Wl,--max-memory=16777216`.
Raw Wasm SHA-256 is `79f55f5cbcf09d798eb1f30e8832efcb2ee51cf10337235406c6ceb6661a942c`.
The metering audit used the same WABT procedure as the native LightGBM receipt.
