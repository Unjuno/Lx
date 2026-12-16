# XGBoost 3.0.2 serial WASI preflight

Source-only staging. This is not a compiled, admitted, or deployed XGBoost release.

- XGBoost Git commit: `2ddf6aefe6cd334e7639a68d1b811503c5fbe084`.
- Its dmlc-core gitlink: `8986b0598df709117570984571476c3614f55724`.
- WASI SDK 34 Linux x86-64 release archive SHA-256: `b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4`.
- The source manifest records all 425 inputs (346 XGBoost and 79 dmlc-core). Original upstream LICENSE files are verified inputs and remain in the reconstructed source tree.
- Given local official Git repositories containing both pinned commits, run `python3 from-git.py /path/to/xgboost /path/to/dmlc-core pristine-src`, followed by `bash preflight-source.sh source-preflight-local`. The latter runs without compiling. The source verifier's transfer mode documents the original connector recovery but is not needed when using Git.
- Only after a bounded native compile is authorized, run `timeout --kill-after=10s 720s env LX_XGB_APPROVED_NATIVE_SLOT=yes bash compile-candidate.sh /path/to/wasi-sdk-34.0-x86_64-linux.tar.gz ATTEMPT-ID`. It compiles in sequence and stops at the first failed unit; it writes the planned order and per-unit logs. Do not run the output until the ABI, imports, memory and metering have been independently admitted.

The platform scope is single worker, no OpenMP/GPU/tracker/network/external-memory worker or mmap/command execution. Portable parser partitions are executed inline rather than spawned. Original learner, gradient, tree, prediction and serialization code is unchanged. Five source files are adapted only in an independent build tree; an existing source or output is never overwritten. The probe prepares original labels, flipped labels and exact-byte reload in separate invocations; neither a package compatibility claim nor a runtime pass follows from source verification.
