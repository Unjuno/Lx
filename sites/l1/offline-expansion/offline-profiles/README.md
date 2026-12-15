# Offline LX profile identity gate

This allowlist links nine **fixed** native workloads to exact archived WASI artifacts, at [the reviewed evidence commit](https://github.com/Unjuno/Lx/tree/8b799f88ef2001baf7cfcf63fcc9d6b44758a4eb). See the [compatibility matrix](../continuous/EXACT-RUNTIME-MATRIX.md) for the broader evidence and exact pair boundaries. This tool selects/validates identity only: **it never loads candidate JavaScript, compiles WebAssembly, starts a guest, sends a job, or deploys**.

| Workload ID | Profile | Exact source and scope |
| --- | --- | --- |
| `sklearn-kmeans-4point-fit-predict` | K | [Four-point fit and predict, not general sklearn](../native-kmeans/reviewed-fit/wasi-kmeans-legacy-v59-reviewed.py) |
| `scipy-highs-legacy-lp` | S | [Original fixed linear program](../native-linprog/fft-acceptance/legacy_linprog.py) |
| `scipy-duccfft-fixed-suite` | S | [Fixed complex/real transforms and inverse](../native-linprog/fft-probe/fft_guest.py) |
| `scipy-highs-status-suite` | S | [Optimal/infeasible/unbounded cases](../native-linprog/status-probe/highs_status_guest.py) |
| `scipy-ckdtree-3d-topk` | T | [Distinct 3D kNN with boundary ties](../native-scipy/ckdtree-new-3d/knn_3d_guest.py) |
| `scipy-combined-lp-fft-ckdtree` | T | [LP, FFT, cKDTree in one guest](../native-scipy/combined-native/combined_guest.py) |
| `scipy-interp1d-linear` | I | [Unsorted fixed linear interpolation with defined bounds](../scipy-interp/metered-linear-acceptance/verify_narrow_interp_guest.py) |
| `scipy-interp1d-compact-axis1` | C | [Two-series 2×9 axis-1 interpolation with boundary cases](../scipy-interp/compact-linear-acceptance/fixture_axis1.py) |
| `scipy-sparse-consume-interp-handoff` | H | [Sparse trapezoid integration of the exact saved C output](../continuous/profile-handoff/sparse_consume.py); requires the dataset |

`T` uses `S`'s WASM but a different ZIP. The combined `T` case is real; it does not move `S`'s three standalone tests onto `T`. `K` requires the reviewed metrics overlay ZIP, not unmodified v59. `I` requires the specific metered binary, not the unmetered artifact or another build with similar outputs. `C` is a separately enrolled compact build (`d78784c3…`, 33,461,406 B) with its own exact fixture and receipt; it shares the Python ZIP with `I`, not the WASM. The measured WASM size is 93,026 bytes below 32 MiB; it is not a claim that a package or deployment fits.

## Use

Requires Node.js and the POSIX no-follow/nonblocking file flags; use a trusted local Git checkout and caller-authorized ordinary local files. No external dependencies.

```sh
node verify-profile.mjs list
node verify-profile.mjs describe scipy-combined-lp-fft-ckdtree
node verify-profile.mjs verify scipy-combined-lp-fft-ckdtree \
  "$RAW_METERED_WASM" "$RAW_PYTHON_ZIP" "$EXACT_RUNNER_MJS" "$SHIM_DIRECTORY" \
  ../native-scipy/combined-native/combined_guest.py
node --test test-profile.mjs test-extension.mjs
```

The artifact inputs are raw/decompressed byte streams, not `.gz` containers; the shim directory contains `package.json` and `dist/`. The gate checks the selected profile's WASM and Python ZIP size and SHA-256, exact runner and fixture source, and nine named shim files. The separate workload record includes the immutable acceptance receipt SHA-256. An unknown workload or wrong artifact set has no fallback. Verification exits 0 with `verified_artifact_identities_only` or exits 2 with a structured reason and no success JSON.

Do not accept paths from an untrusted remote caller or expose this as an execution service. This check is not launch authorization; a later executor must consume the original verified bytes or independently reverify the exact files at its use boundary. Runtime limits listed in the manifest are configured caps for the historical runs, not new utilization measurements.


## Verify the saved handoff

```sh
node verify-profile.mjs describe-handoff compact-interp-axis1-to-sparse-trapezoid
node verify-profile.mjs verify-handoff compact-interp-axis1-to-sparse-trapezoid \
  ../continuous/profile-handoff/handoff.bin \
  ../scipy-interp/compact-linear-acceptance/guest-terminal.json \
  ../continuous/profile-handoff/consumer-terminal.json
node verify-profile.mjs verify scipy-sparse-consume-interp-handoff \
  "$RAW_SPARSE_WASM" "$RAW_SPARSE_ZIP" "$EXACT_RUNNER_MJS" "$SHIM_DIRECTORY" \
  ../continuous/profile-handoff/sparse_consume.py ../continuous/profile-handoff/handoff.bin
```

The first verification hashes only the saved 225 bytes (`de613806…`) and the two exact terminal records. Those bytes exactly equal the [compact producer's verified output](../scipy-interp/compact-linear-acceptance/guest-terminal.json). The [distinct archived sparse consumer](../continuous/profile-handoff/consumer-terminal.json) used a read-only `/work/dataset.bin` mount, with totals 44 and −72; the recorded handoff did not rerun the producer. This is not a one-guest test or a hosted transfer. The last command verifies the separate consumer runtime, source and required dataset identities; it **does not run the consumer or create a mount**.

## Validation and unsupported routes

- Source-only suite: 10 tests, including the original 7 (fixed workload mapping; wrong-archive boundary; unknown/non-string/prototype-like keys; reject before artifact access; missing/extra/getter paths; actual temporary-file hash, size, link and directory checks; no success result on CLI rejection).
- [V1 verification receipt](./offline-validation.json): all seven original workload instances accepted, with 13 artifact identities per instance and zero new guest starts. Actual S ZIP refused by T; one-byte mutation of the actual T ZIP at the same size refused by SHA-256.
- [V2 extension receipt](./offline-extension-validation.json): all seven original `describe` outputs are byte-identical; real compact, sparse consumer and saved handoff lookups accepted, seven wrong input/role/source/runtime/receipt cases refused, zero guest starts.
- **Not selectable:** other archived workflow evidence that is not explicitly enrolled, arbitrary Python or data, automatic resume of unknown jobs, old unoverlaid KMeans, old 2D cKDTree, unmetered interpolation or untested variants, MILP/standalone highspy/scipy.stats, generic library compatibility, hosted/Sites routes. Exact identity is necessary for the fixed evidence lookup, not a new scientific correctness result; see the pinned historical receipts for that.
