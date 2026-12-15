# KMeans WASI kernels: source restoration blocked

Status: **first build dependency missing; no compiled artifacts.** Do not
interpret this as a compiler failure, compatibility rejection or L1 pass.

## Observed

- Intended input: scikit-learn `1.9.1` official pinned source archive
  `scikit_learn-1.9.1.tar.gz`, SHA-256
  `629cada3e33e2b9bf376cdc7614a47a4140b8aedc1d836579e359736fbd82977`.
  The exact name and hash are in the existing upstream build download ledger.
- One ordinary HTTPS request to the originally pinned public PyPI file
  returned curl **28**, `Connection timed out after 8003 milliseconds`,
  before writing any archive bytes. No mirrors, retries, modified pins or
  native wheels were substituted. The source archive and prebuilt WASI
  KMeans modules were also not found in the inspected local caches.
- Executed the original step-58 source preflight in a fresh isolated tree
  with only the original scripts, configuration and download ledger:
  `env -i PATH=/usr/bin:/bin HOME=<isolated-home> LC_ALL=C sh scripts/steps/58_sklearn.sh`.
  It returned **1**, printed the following on stderr, and left the build
  directory empty:

  ```text
  ERROR: downloads/scikit_learn-1.9.1.tar.gz is missing: run scripts/00_download.sh
  ```

  The message refers to the upstream downloader. This run did not invoke it.
  No source was extracted, no Meson configure was reached, and no compiler
  errors or archive hashes were observed.

## Exact next action

Bring the **same existing pinned archive** into the isolated build tree by an
approved route and verify it before extraction or execution:

```sh
printf '%s  %s\n' \
  629cada3e33e2b9bf376cdc7614a47a4140b8aedc1d836579e359736fbd82977 \
  downloads/scikit_learn-1.9.1.tar.gz | sha256sum -c
```

In the pinned CPython 3.15.2 / NumPy 2.5.4 / SciPy 1.18.1 / wasi-sdk 34
build prepared with the original scikit-learn patches, stage the SciPy
Cython declarations and use the original cross-file and per-file rename
gates. Configure the matching Meson version with
`--wrap-mode=nodownload --buildtype=release -Db_ndebug=if-release`.
Require version 1.9.1, no OpenMP and the existing SciPy LP64 declaration
check before building. Use the same [scoped WASI approach](https://github.com/Unjuno/Lx/blob/264763f76943dd7d9b805a05a9b2c4278458a63f/recovery/v49/l1-58-sklearn-tree.sh),
but select just the following four initial targets after configuration:

```sh
for name in _k_means_common _k_means_elkan _k_means_lloyd _k_means_minibatch; do
  target="sklearn/cluster/${name}.cpython-315-wasm32-wasi.so"
  ninja -j2 -C "$BUILD" "$target" || exit
  test -s "$BUILD/$target" && test -f "$BUILD/$target.deps" || exit 1
  "$SDK/bin/llvm-ar" t "$BUILD/$target" || exit
  sha256sum "$BUILD/$target" "$BUILD/$target.deps"
done
```

These are statically linked WASI archives despite their `.so` target
suffixes. Archive generation alone will not satisfy the L1 execution gate:
add them and any missing dependencies to a separate candidate, keep the
96 MiB / 650M fuel bounds, and run the exact four-point KMeans acceptance.
The compile command above is a next step, **not executed by this attempt**.
