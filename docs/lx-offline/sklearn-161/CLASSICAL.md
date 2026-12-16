# scikit-learn 1.6.1 through the LX project entry point

**Offline only.** This is a new candidate using the original GaussianNB and
Lloyd KMeans APIs. It neither changes a Site nor establishes compatibility
with other scikit-learn estimators. A build or a ZIP inspection is not an
estimator result.

## Observed results

Both independent guest processes exited 0 with empty stderr on the same
[metered link](link-result.json) and [verified loader](admission.json).
The 33,417,843-byte module fits under the 32 MiB limit by 136,589 bytes.
Both [strict project ZIPs](project-admission.json) were built twice, byte-identically.
The candidate is a new build, not a bitwise reproduction of the historical
native objects. Host elapsed times below include module compilation.

| LX WASI guest | Result | Fuel / 650,000,000 | Time | Start / terminal |
|---|---|---:|---:|---|
| Weighted GaussianNB | 8 predictions and posteriors matched | 542,243,174 | 4.739 s | [start](gaussian-receipt/started.json) / [pass](gaussian-receipt/terminal.json) |
| Dense Lloyd KMeans | two fits, 18 predictions and all distances matched | 544,577,224 | 4.896 s | [start](kmeans-receipt/started.json) / [pass](kmeans-receipt/terminal.json) |

These are deterministic fixture checks, **not** accuracy or throughput
benchmarks. The guest does not call host Python for model fitting or any
external service. Neither a public release nor a Site update has occurred.

## Scope and reference answers

- Weighted GaussianNB: the [original fit fixture](gaussian_fixture.py) and its
  [independent exact-moment oracle](gaussian_oracle.py). The eight queries
  include a prediction that changes when the sample weights are removed.
- Dense Lloyd KMeans: the [original Linux case](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L21)
  keeps four points, explicit initial centers, one initialization, and seed 3.
  The target centers are `[[0,0.5],[10,10.5]]`, labels `[0,0,1,1]`,
  inertia 1, and two iterations. Ten new held-out points include a tie and
  points on both sides of the boundary.
- Weighted Lloyd KMeans: nine 3-D inputs, three clusters, eight new held-out
  points, expected inertia 83/4. Both cases test `predict` and compare
  `transform` distances against direct squared distances.
  The [fixture](kmeans_fixture.py) and [rational Lloyd oracle](kmeans_oracle.py)
  are separate. Reference answers are not a guest result.

## Reproduce the offline candidate

Start with the [raw preflight](README.md) input ZIPs, Python 3.12.16 and
zlib 1.4. Keep the original paths for the CPU/WASI toolchain, recipe support,
WABT and archived runtime. `LX_REPO` denotes the [pinned LX checkout](https://github.com/Unjuno/Lx/tree/4dc75da89dade6f1db636a8d52b55b6fcc14a08a) with `project-bundle.mjs` and `transfer-session.mjs` at its root, not a default checkout of main. The toolchain, archived runtime and input ZIPs are prerequisites, **not** included here.
`SKLEARN_SOURCE` denotes an upstream scikit-learn 1.6.1 checkout.
The default commands below prepare archives and perform static checks.
Choose a new output directory for every build and execution.

```sh
python3 -IB pack_classical.py "$SKLEARN_SOURCE" gaussian-nb.zip serial.zip classical
python3 -IB kmeans_oracle.py
python3 -IB gaussian_oracle.py
python3 -IB build_helpers.py "$LX_BUILD" "$SKLEARN_SOURCE" "$WABT_BIN" link --support "$RECIPES/cvxpy-osqp" --lloyd
node run_classical.mjs gaussian "$LX_REPO" "$PAIR_A_DIR" link classical/project.zip classical/dependencies.zip my-gaussian-run
node run_classical.mjs kmeans "$LX_REPO" "$PAIR_A_DIR" link classical/project.zip classical/dependencies.zip my-kmeans-run
```

The `--lloyd` option includes all eight native helpers in a **single**
WASM candidate. Add `--build` only to the build command for actual
cross-compilation, linking, instrumentation, validation and a link receipt.
The Node checks use the repository’s `l1LoadBundle` on an in-memory store,
generate the real `l1ProjectProgram` entry point and run its unmodified
ZIP validator on the host. Add `--run` only to a named Node invocation
after admitting the built module with `node admit_native.mjs "$PAIR_A_DIR" link`. No run should be repeated with unresolved
receipt status.

## What is different from upstream?

- The [original startup adjustments](STARTUP.md) and deferred discrete
  classifier imports from the [GaussianNB preflight](README.md) are retained.
- The strict project format requires supported filename extensions and an
  entry module. License texts, CSS and two metadata files are preserved
  byte-for-byte as `.txt` resources. They are not installation records.
  The CSS lookup uses the new filename; neither ZIP contains a native
  binary or precompiled user bytecode.
- The cluster and metrics initializers expose their selected imports only.
  Five upstream Euclidean-distance functions are included, retaining their
  original decorators and implementations. Only Elkan and minibatch kernel
  imports are delayed until use: neither kernel is included. The original
  KMeans and GaussianNB class bodies, Lloyd loop, labels and inertia logic
  are unchanged. See [source checks](project-admission.json).
- The threadpoolctl 3.6.0 controller does not enumerate shared libraries on
  this statically linked WASI target. The estimator decorators and controller
  remain intact. The guest requires disabled OpenMP, one KMeans thread and
  real compiled Cython BLAS / Lloyd helpers. This is not a general
  threadpoolctl or dynamic-loader implementation.
- The runner has no real plotting assets. Both cases are numeric only. The
  memory ceiling is 1,536 WASM pages (96 MiB), not measured memory usage.
  Each attempt uses at most 650 million fuel units. Fuel is not seconds.
