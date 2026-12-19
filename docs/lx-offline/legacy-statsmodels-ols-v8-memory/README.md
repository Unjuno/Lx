# V8 memory diagnostic for the exact-source OLS candidate

The [old source subset](../legacy-statsmodels-ols-exact-subset/README.md) has a known genuine standalone WASI output. This experiment used the **public wasi-python 0.1.7 reactor**, the pinned browser WASI shim, and the actual v71 project-wrapper source from an authorized checkout, with the *same* fixed project and read-only directory bytes. The guest was run in local Node V8. It was not the deployed v71 runtime, job ledger, or LX's custom meter. There was no network mount, hosted submission, result API or persistent LX result.

Only V8's `--wasm-max-mem-pages` differed between the two captured attempts.

| Per-process Wasm memory limit | Outcome |
|---|---|
| 3,072 pages (192 MiB diagnostic) | Exit 0, all eight values equal the saved WASIF result byte for byte; 3.289 s after compilation, 122,159,104 bytes of guest linear memory on return |
| 1,536 pages (96 MiB) | Exit 1 while importing genuine SciPy stats, `MemoryError: Unable to allocate output buffer`; empty stdout; 2.808 s after compilation, 100,597,760 bytes of guest linear memory on return |

These are return-time Wasm linear-memory lengths, not host process RSS or an LX deployment limit measurement. Both calls kept the host callback closed; the guest made zero host calls. The native donor is not a drop-in LX command module, and the higher diagnostic limit is not a proposal to raise the production limit.

The separate data-free prewarm experiment measured 128,843,776 bytes for the full Statsmodels API image and 105,381,888 bytes for the scoped 0.14.5 image. Neither image fits that donor's 96 MiB guard. A separate scoped call slightly above the image size failed allocating OpenBLAS workspace. These attempts are preserved rather than counted as numerical results. Work on genuine SciPy target archives and their measured LX budget profile remains open.

## Read back the evidence

`python3 -IB verify_saved.py` verifies matching source/artifact identities, the successful numerical output, and the distinct memory refusal. It never starts a guest or contacts L1.

For a deliberately authorized local reproduction, read [the exact-file preparation recipe](../legacy-statsmodels-ols-exact-subset/README.md) and provide the pinned public donor and existing authorized v71 source/shim. The captured adapter lives in `probe-as-executed.js.txt` and was called with Node v24.24.0 using `timeout 45s node --wasm-max-mem-pages=PAGES --input-type=module -e SCRIPT WORK_ROOT V71_SOURCE_TREE V71_SHIM_FILE`. `WORK_ROOT` contains `wasi/wasi_python/artifacts` from the verified donor and `lx-exact-ols-preflight` from the immutable preparation; `V71_SOURCE_TREE` is a local checkout containing the exact wrapper commit, not an inferred public source. The adapter checks component hashes, limits capturing stdout/stderr, maps only fixed in-memory read-only inputs, and does not provide host callbacks. No runtime compatibility or release claim follows.
