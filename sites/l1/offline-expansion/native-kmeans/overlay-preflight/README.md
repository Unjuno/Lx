# Fail-closed KMeans metrics-overlay artifact preflight

This verifies the reviewed local artifacts, **not estimator fit**. It does not build, compile, instantiate or execute a guest or contact Sites. Run it offline on Node 24.24 (only Node built-ins):

~~~sh
node verify-kmeans-overlay-pair.mjs "$OVERLAY_ZIP" "$METERED_WASM"
~~~

| Required artifact | Exact bytes | SHA-256 |
|---|---:|---|
| Reviewed metrics-overlay ZIP | 33,429,007 | `12b6144deae974f6a89187b250455fdf76fb45093639d92ce83692579246decf` |
| Exact independently pinned metered Wasm | 57,189,096 | `0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819` |

The old unoverlaid v59 ZIP, the transport gzip, a stripped-but-unmetered build and a same-size byte substitution are not valid inputs. Errors exit 2 and do not emit success evidence.

The reviewed ZIP came from the exact v59 baseline `7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3` using the [published closure builder](https://github.com/Unjuno/Lx/tree/dbcffc312a621ca90e512f462f0bb46f1f6f3151/sites/l1/offline-expansion/native-kmeans/python-closure). Two independent builder processes gave identical bytes. Wasm provenance and metering are separate; see the [published static candidate stage](https://github.com/Unjuno/Lx/tree/c6d51e9f04dfc941bccdabcb1bf5cd4424285cc5/sites/l1/offline-expansion/native-kmeans/metered-candidate).

## Use it inside a later approved runner

~~~js
import { readVerifiedKMeansOverlayPair } from "./verify-kmeans-overlay-pair.mjs";
const { pythonZip, wasm } = readVerifiedKMeansOverlayPair(overlayPath, meteredPath);
// Keep the archived runner and scoped fit fixture pins separately.
// Use these already-verified buffers if the later approved replay proceeds;
// do not reopen the paths or treat standalone preflight as permission to fit.
~~~

The gate reads only regular files, enforces both lengths and SHA-256 values, checks that the open file does not change while reading, and returns the exact hashed buffers only after both succeed. No loader or compiler is imported by this module.

## No-guest validation

~~~sh
node test-kmeans-overlay-preflight.mjs "$OVERLAY_ZIP" "$UNOVERLAID_V59_ZIP"
# Also check the valid full pair once the exact metered Wasm is available:
node test-kmeans-overlay-preflight.mjs "$OVERLAY_ZIP" "$UNOVERLAID_V59_ZIP" "$METERED_WASM"
~~~

[Three negative controls](preflight-negative-controls.json) passed: wrong same-size ZIP rejected on SHA, wrong same-size Wasm rejected on SHA after accepting the genuine overlay's hash, and original v59 rejected on length. The admission path was never reached for those cases. A full-pair test, when run with the third argument, tests returned exact buffers and still never starts or compiles Wasm.
