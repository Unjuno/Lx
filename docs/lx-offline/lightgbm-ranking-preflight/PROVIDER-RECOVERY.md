# Recovering or reproducing the exact native LightGBM providers

No native objects were recovered from the current mount. The CPU ranking candidate requires precisely the 31 objects that the already verified binary/regression bindings used, with the same object SHA-256 values and consumer link order. The previous standalone command's smoke-probe object is not linked into Python and is omitted. No learner, tree, metric, serializer or approved platform adapter is changed.

- Source: [official LightGBM 4.6.0 sdist](https://pypi.org/project/lightgbm/4.6.0/#files), 1,703,705 bytes, SHA-256 `cb1c59720eb569389c0ba74d14f52351b573af489f230032a1c9f314f8bab7fe`. This is the earlier byte-identical source archive, including the pinned third-party headers. The rank objective and public C API headers matched the original v4.6.0 Git objects, and all 30 upstream translation units matched the prior source digests.
- WASI SDK 34 official archive: 192,383,077 bytes, SHA-256 `b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4`. Compiler, linker and libunwind from the archive verified. The platform adapter remains exact prior source `9731f2b8d91634854cd99d707ac153b1ff89f92e28f6d2079808ebc2d0976e67`.
- Reproduced the current baseline CPython dependency closure by actual readback: 263 original link input objects/libraries, canonical aggregate `970adf88a2f6df54abe13473b0dd8ac17d80511fe65ec28938a4a8b5eb3e59cd`. Original link command, baseline WASM, inittab, public Python header and target config also matched the existing ranking recipe.
- `build_booster_release.py` and `serial_network_wasip1.cc` here are exact copies of the historical serial recipe and adapter for reproducible preflight provenance. The provider planner loads recipe data only; it never starts a compiler or guest. If old exact artifacts are found, verify them rather than rebuilding.

```sh
python3 -B provider-plan.py plan LIGHTGBM_SDIST WASI_SDK_ARCHIVE > regenerated.json
cmp provider-object-manifest.json regenerated.json
python3 -B provider-plan.py verify-objects provider-object-manifest.json \
  7a2c37d0fa37294e1c66f2b81a9b65d3be9411e22ceb13a4d0cdb8172430e896 PROVIDER_ROOT
```

The plan pins byte-identical archive/toolchain/source inputs and predicts no runtime success. Its manifest enumerates source digest, recorded exact object digest, working-directory layout and compiler argument vector for every provider. Rebuild only if separately authorized, in 8/8/8/7 bounded sequential groups with fresh started/terminal evidence and readback of private artifacts after each successful group. Do not rename paths or change driver flags to force compatibility. Each produced object must match its exact historical digest; a mismatch, missing output, existing unresolved start or transport loss blocks promotion. The approved ranking link recipe ultimately consumes all 31 exact files in order; link admission and any WASI fit/reload are separate.

The missing-input negative control failed closed on the first absent provider, as expected. No recovery of actual object bytes, native compile, linker, WASI run, new compatibility claim or deployed change occurred.
