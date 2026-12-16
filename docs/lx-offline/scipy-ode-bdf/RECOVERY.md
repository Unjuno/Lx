# Recover and verify the compact SciPy ODE profile

[BDF](guest-receipt.json) and [ZVODE](../scipy-zvode-adams/guest-receipt.json) used the same WASI module and standard library, in separate guests. The exact assets were rehashed from retained cloud build output on December 16. They are **not distributed by this repository**: a clean public checkout cannot recover the full pair. Do not substitute a different Site release or SciPy profile.

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| `l1-scipy-ode.metered.wasm` | 27,543,386 | `fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096` |
| `research-integrated-scipy-ode.zip.gz` | 14,928,238 | `c622ee6fe715d95c58afef1e8a7126603395396cdc53f38614c69f50a1f752d8` |
| Decoded stdlib ZIP (2,011 unique members, CRC clean) | 15,114,028 | `ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db` |

Use the [v43 loader](https://github.com/Unjuno/Lx/blob/4aa60ed9b9130aa4cfe37cc33377918485ef6d5b/recovery/v43/source/fixtures/site-wasi/site-wasi-runtime.mjs), SHA-256 `4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5`. Put the browser WASI shim alongside it as `shim/package.json` and `shim/dist/`. The [official browser_wasi_shim 0.4.2 tarball](https://registry.npmjs.org/@bjorn3/browser_wasi_shim/-/browser_wasi_shim-0.4.2.tgz), 31,373 bytes, SHA-256 `9c0281520d0e99f027ec7c1c79b4036c0f8168ed9bf98aba19db4737a1333782`, was verified to contain the exact package metadata and nine dist files. Verify before extraction; extract only regular files from these known paths, without installing or running npm. The pinned package SHA is `4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c`. The runner verifies the sorted dist inventory pin `699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9`.

From the repository root with Node v24.24.0, set `ODE_WASM`, `ODE_GZIP` and absolute `LOADER` to the verified files, and `FRESH_PARENT` to a fresh local directory:

```sh
for profile in scipy-ode-bdf scipy-zvode-adams; do
  d="docs/lx-offline/$profile"
  timeout --signal=TERM --kill-after=2s 20s node "$d/run_once.mjs" \
    "$ODE_WASM" "$ODE_GZIP" "$d/fixture.py" "$d/oracle.py" \
    "$LOADER" "$FRESH_PARENT/absent-$profile" verify
done
```

Both `verify` paths were separately checked with `admitted:true,instances:0` against the exact retained pair. This does not run a guest, create a start journal, repeat a numerical test or update Sites. Keep the final argument `verify` for this check. Do not replay a prior attempt with unresolved state.
