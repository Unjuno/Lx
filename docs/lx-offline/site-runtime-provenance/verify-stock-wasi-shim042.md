# Stock WASI shim fixture: verification before packaging

The Site WASI runtime imports `./shim/dist/index.js` and six static names: WASI, File, OpenFile, ConsoleStdout, PreopenDirectory and Directory. The fixture is the unmodified published `@bjorn3/browser_wasi_shim@0.4.2`, upstream commit `4a55f2a519d0ddfa7e4609c42e0c9769c37c9ae8`. This package's distribution, not the upstream TypeScript sources alone, contains its runtime JavaScript. Keep both license notices and the original package.json. Do not replace missing modules with stubs, generated approximations or a newer distribution.

Provenance: [npm registry release metadata](https://registry.npmjs.org/@bjorn3%2fbrowser_wasi_shim/0.4.2), [upstream tag](https://github.com/bjorn3/browser_wasi_shim/tree/v0.4.2), and [immutable published file metadata](https://data.jsdelivr.com/v1/package/npm/@bjorn3/browser_wasi_shim@0.4.2/flat). The official published tarball contains 26 regular members totaling 114,555 B; compressed 31,373 B, SHA-256 `9c0281520d0e99f027ec7c1c79b4036c0f8168ed9bf98aba19db4737a1333782`, registry SHA-1 `7419f414ec01521653f1863b737d1f03e3e94725`. The runtime subset is eight stock JS files (42,896 B) plus original package.json and both notices, 11 files / 56,649 B. The fixture excludes developer metadata, typings and build cache; it is not a claim that the whole npm package is installed.

A bare `dist/` ignore rule also matches this nested vendored distribution. On an authorized repair, stage only the eight enumerated stock JS paths explicitly, not all ignored files, and verify their Git blob IDs and tracked status in the new commit. Leave the global ignore rule and existing notices unchanged. A clean checkout must contain this exact subset before build; verifying only an untracked local copy is insufficient.

Use Node 24 with the `vm.SourceTextModule.moduleRequests`, `linkRequests` and `instantiate` API (the actual prior link-only observation used Node 24.24.0). The exact existing fixture directory is sufficient; do not install packages or run their scripts:

```sh
node --experimental-vm-modules docs/lx-offline/site-runtime-provenance/verify-stock-wasi-shim042.mjs fixtures/site-wasi/shim
node --experimental-vm-modules --test docs/lx-offline/site-runtime-provenance/verify-stock-wasi-shim042.test.mjs
```

After the ordinary official Site build, separately verify the generated copy before packaging:

```sh
node --experimental-vm-modules docs/lx-offline/site-runtime-provenance/verify-stock-wasi-shim042.mjs dist/server/wasi/shim
```

The verifier expects the exact subset namespace, checks size/SHA-256 for every leaf and Git blob ID for every JS leaf, and constructs and links the static ESM graph without evaluating any stock module. It checks the 14 stock relative requests and six required bindings via an additional probe module. Output counts are metadata and link-only evidence; no Wasm module starts. The tests also check missing, modified and extra members in memory without changing the fixture. A missing fixture or absent generated directory is a failure, not a skip. These checks do not prove host WASI behavior, package installation, a scientific calculation, a retained result or a formal Site PASS. Preserve the existing official build, archive manifest, independent archive readback and owner-only live regression gates separately.
