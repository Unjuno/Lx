# Original scikit-learn KMeans: LX link blocker

**L1 acceptance: blocked, not passed.** The existing SciPy kmeans2 example
is not used or counted in this check.

## What was pinned and checked

- The [legacy test](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L21)
  runs `sklearn.cluster.KMeans(n_clusters=2, init=[[0,0],[10,10]],
  n_init=1, random_state=3)` on `[[0,0],[0,1],[10,10],[10,11]]`.
  The centers are exactly `[[0,0.5],[10,10.5]]`; the
  [historical native Linux run](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verification.jsonl#L11)
  used scikit-learn 1.6.1 and printed only `ok`. A current native host
  reference using scikit-learn 1.8.0 on the same input produced both centers,
  labels `[0,0,1,1]` and inertia 1. This is not LX execution.
- The [L1 stage lock](https://github.com/Unjuno/Lx/blob/264763f76943dd7d9b805a05a9b2c4278458a63f/sites/l1/stage.lock.json)
  pins the local Wasm at SHA-256
  `03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652`
  (44,926,129 bytes). In this **exact Wasm**, CPython's actual
  `BuiltinImporter.find_spec()` reported all four KMeans native extensions
  absent. Positive controls found the native sklearn tree/OpenMP helper and
  SciPy vq modules. This was a registry-only check with a hash-pinned archived
  boot ZIP, not a test of the production Python overlay or a simulated
  completed estimator job. Probe: 39,919,690 of 100M L1 fuel, exit0,
  empty stderr, 302 verified stdout bytes (see receipt).
- The upstream 1.9.1 `sklearn/cluster/_kmeans.pyc` is 77,408 bytes, SHA-256
  `71c80877dcead403e2eed4dbd925553723b96cf6ccd26f84a18bbb660d5e3d12`
  in the pinned 0.1.7 upstream reactor ZIP. Disassembly
  shows **the smallest proven missing native import** of that estimator
  module is `sklearn.cluster._k_means_common`, followed eagerly by
  `_k_means_elkan`, `_k_means_lloyd`, and `_k_means_minibatch`.
  The upstream public cluster initializer also imports unrelated estimator
  families before KMeans, so stage a narrow initializer that exports just
  the genuine upstream KMeans for this first qualification. This identifies
  the first native failure boundary of the scoped estimator, not the first
  Python exception from loading the entire unmodified cluster initializer.
- The already-recorded broader upstream reference with
  [random_state=4](https://github.com/Unjuno/Lx/blob/264763f76943dd7d9b805a05a9b2c4278458a63f/recovery/library-compat/verify_upstream_reactor.py)
  ran the real package only at 512 MiB / 30B Wasmtime instruction fuel
  (observed 16,007,251,871 instructions). It is not an L1 or exact-seed pass.
  The new seed-3 upstream attempt exceeded its 90 s outer wall limit before
  yielding any report. No phase/guest failure or memory inference is made.
  The included verifier is unqualified for a completed seed-3 run.

## Reproducible next build action

1. Restore the isolated pinned build toolchain. The exact Linux-hosted,
   wasm32-wasip1 upstream build inputs are listed in `build-inputs.json`.
   The matching scikit-learn 1.9.1 source tarball and its prepared L1
   Meson `build.ninja` are absent in the current local assets. Restore the
   official source as a separate artifact and require its locked full
   SHA-256 before configuring; a native manylinux wheel is not a WASI input.
2. Configure the same scoped Meson cross-build used by the
   [previous L1 build](https://github.com/Unjuno/Lx/blob/264763f76943dd7d9b805a05a9b2c4278458a63f/recovery/v47/l1-58-sklearn-linear.sh)
   with the same CPython, NumPy and SciPy declaration inputs.
   Having verified the configure/patched inputs and absence of OpenMP,
   extend the [targeted tree-module recipe](https://github.com/Unjuno/Lx/blob/264763f76943dd7d9b805a05a9b2c4278458a63f/recovery/v49/l1-58-sklearn-tree.sh)
   with these four initial targets:

   ```sh
   for name in _k_means_common _k_means_elkan _k_means_lloyd _k_means_minibatch; do
     ninja -j2 -C "$BUILD" "sklearn/cluster/${name}.cpython-315-wasm32-wasi.so"
   done
   ```

3. Preserve each verified archive and its `.deps`. Extend the current
   CPython `inittab` using the
   [existing static-link recipe](https://github.com/Unjuno/Lx/blob/264763f76943dd7d9b805a05a9b2c4278458a63f/recovery/v49/l1-link-sklearn-tree.sh)
   in an isolated copy, with the existing dependency and duplicate-symbol
   gates. Keep all previously admitted modules. The only new public
   cluster export should be `from ._kmeans import KMeans`; retain the
   actual distro metadata. Resolve any additional imported dependencies
   individually. Four missing registrations are proven; this is not a
   claim that linking four alone makes the whole runtime work.
4. Run `wasi_sklearn_legacy_kmeans.py` on the freshly pinned **actual L1**
   candidate and its matching Python ZIP under 96 MiB / 650M fuel.
   It requires WASI, actual sklearn 1.9.1 package and distribution
   metadata, the native Lloyd module, centers, labels, and inertia.
   Only mark the estimator PASS once the complete terminal receipt,
   including fuel and exact package identity, is captured. Do not raise
   the envelope for this check.

To reproduce just today's native-module blocker against the unmodified
pinned stage, not the post-fix candidate:

```sh
node --max-old-space-size=256 verify_l1_kmeans_builtin.mjs \
  /path/to/archived/fixtures/site-wasi inspect_kmeans_wasi_builtin.py
```
