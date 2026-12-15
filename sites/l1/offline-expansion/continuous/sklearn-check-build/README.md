# scikit-learn 1.6.1 isolated _check_build evidence

Scope: offline object compilation, relink, metering and loader admission only.
Public scikit-learn startup, BaseEstimator and UMAP.fit are not demonstrated.
No Sites deployment. The admission step creates no WebAssembly instance.
The isolated import fixture deliberately does not import the top-level
sklearn package; its result must be separately evidenced by a terminal record.

The original BSD-licensed _check_build.pyx and COPYING from scikit-learn
1.6.1 are included. Upstream Git blobs:
- _check_build.pyx: 0409e73f5e96dc3a4c27889fa44eda8a17d36ef9
- COPYING: e1cd01d5845788ea1db826d10d37bb24e71d1bbb
- base.py (not built or loaded): 3343caa05ca02cc5de1b807a466ddbca54da0343
- validation.py: 7b227be44b77d810ffb647294f4e68f5245c94d5
  (retains deprecated force_all_finite, used by UMAP 0.5.7)

The pinned build gate compiles only the original Cython extension to
relocatable WASM. Defined symbol: `00000001 T PyInit__check_build`.
- generated C: 0f3ab1cd9f3d6037b9516bffc0817cfaeac46f13872a001d9e8f6a62075ae148
- object: f48bed8d78777984e9efe83d6c847c47f73bd12f518180a477343bc5f5341ad7

The link/meter recipe is an offline reconstruction tool that references the
previously verified sparse CPython link recipe and WABT metering helpers
from the OSQP lane. It requires those helpers plus the exact sparse archive
objects, CPython/SDK tools, WABT and Pair A runtime artifacts. This text
bundle does not include large or generated executables. The terminal link
receipt records hashes; compact and metered artifacts are not package builds.

The one-shot import runner accepts four arguments: metered WASM, Pair A
runtime directory, probe.py, and a new absolute journal directory.
It checks all runtime and source hashes, writes an exclusive start record
before executing, and has an upper limit of one guest, 150M fuel and 96 MiB
linear memory. No inbound data or writable workspace is supplied.
