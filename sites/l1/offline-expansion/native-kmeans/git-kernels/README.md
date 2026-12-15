# KMeans kernels recovered from the official Git release

**4/4 standalone wasm32-wasip1 archives compiled and validated.** They
are not linked into L1, and no estimator was run.

## Source identity

The official [scikit-learn 1.9.1 release tag](https://github.com/scikit-learn/scikit-learn/tree/1.9.1)
is annotated object `f0668270731746c1b4517f0e9e2cd5b8c2ba3784` and
peels to commit
[`866c0f51e7560ef0303cbcc5f159df5382ea9e3f`](https://github.com/scikit-learn/scikit-learn/commit/866c0f51e7560ef0303cbcc5f159df5382ea9e3f).
Official Git ref advertisement and GitHub commit lookup agreed. A full
shallow fetch exceeded its 110-second limit. Instead, the immutable
GitHub commit API supplied the required files. All 13 retrieved source
and recipe blobs matched their exact Git blob SHA-1 on local bytes;
`official-git-source-closure.json` also records SHA-256 for each.

This is **Git source**, not the unavailable pinned PyPI sdist. No bytes
from `scikit_learn-1.9.1.tar.gz` were obtained or verified.

## What was built

Pinned available CPython 3.15.2 headers, Cython 3.3.0, WASI SDK 34,
NumPy 2.5.4 headers, scoped Cython sources and the existing WASI
compiler/archiver wrapper. The recipe uses the Cython directives from
the Git Meson file and no OpenMP build flags. This was an isolated
targeted build, not a full upstream Meson build or a distribution package.

| Kernel | Static archive size | SHA-256 prefix |
| --- | ---: | --- |
| `_k_means_common` | 212,692 B | `2aaaea0a` |
| `_k_means_elkan` | 196,788 B | `9447f86f` |
| `_k_means_lloyd` | 129,852 B | `0f953573` |
| `_k_means_minibatch` | 87,806 B | `bbdd6a86` |

Each archive has one real Wasm object with a matching archive readback
and the expected defined `PyInit__k_means_*` initializer. The
`.cpython-315-wasm32-wasi.so` filename is the L1 build convention;
these files are static LLVM archives, not native Linux shared objects.
Separately recorded `.deps` each contain `-lm\n`.
`native-archives.sha256` holds the full hashes.

The first build successfully produced `_common` before stopping at a
missing optional LLVM inspection utility. The next step validated the
unchanged original archive using Wasm header, LLVM ar member comparison
and LLVM nm, then compiled and checked the remaining three. No
compilation error was hidden. Independent deterministic rebuild was not
performed.

## Reproduce and next gate

Place the exact Git source closure into an isolated directory, preserving
the recorded paths. Require all source digests before running the recipe
with the existing pinned offline build inputs:

```sh
(cd "$VERIFIED_GIT_SOURCE" && sha256sum -c "$STAGE/official-git-source.sha256")
mkdir "$NEW_ARCHIVES"
sh "$STAGE/build_git_wasi_kernels.sh" "$UPSTREAM_TOOLCHAIN" "$VERIFIED_GIT_SOURCE" "$NEW_ARCHIVES"
```

Relink in a separate L1 candidate using its existing static-inittab
process, then test the original four points under 96 MiB/650M L1 fuel.
A further known dependency is `sklearn.utils._cython_blas`: the exact
Lloyd source cimports its BLAS capsule and the baseline Stage Wasm has
no NUL-terminated module name marker for it, while its `sklearn._cyutility`
and OpenMP helper markers are present. This is a static dependency
finding, not an observed candidate import error or a claim that linking
those five modules suffices. Preserve the package metadata and qualify
the actual KMeans API, not an alternate clustering implementation.
