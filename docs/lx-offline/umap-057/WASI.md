# Earlier bounded UMAP and HDBSCAN source design

**Historical source checkpoint.** Use the [verified fresh recipe](README.md)
for the subsequent strict WASI run.

The fixed historical 96×6 fixture uses UMAP 0.5.7's small dense graph
and verified serial two-dimensional layout, then the genuine contrib
HDBSCAN 0.8.40 generic fit verified in [PR #52](https://github.com/Unjuno/Lx/pull/52).
The guest never imports host SciPy curve fitting, Numba, PyNNDescent,
or a full Linux wheel. It pins the host-validated curve coefficients for
the single historical min_dist/spread case and shares only the scikit-learn
distance, scoring and estimator support used by the original density lane.

[Builder](build_wasi.py) reuses the exact [HDBSCAN recipe](../sklearn-161/build_hdbscan.py),
appends one Cython kernel and retains the existing import signatures,
memory ceilings and complete metering audit. It requires the verified
classical native artifacts and 192 MiB free scratch. Start with a dry
check; only an allocated native build may append `--build`.

```sh
python3 -IB build_wasi.py "$LX_BUILD" link "$HDBSCAN_SOURCE" "$RECIPES/cvxpy-osqp" ./forest_marks umap-work umap-link
node run_wasi.mjs "$LX_REPO" "$PAIR_A_DIR" umap-link umap-work classical/project.zip classical/dependencies.zip umap-result wasi-job.json "$HDBSCAN_SOURCE" "$SKLEARN_SOURCE" "$UMAP_SOURCE"
```

The second command defaults to project-only checks. The native and
project SHAs must subsequently be set independently in
`LX_UMAP_LINK_SHA` and `LX_UMAP_PROJECT_SHA` before `--admit`. Save the
no-instance admission JSON. Only an allocated one-shot run may use
`--run` with that receipt in `LX_UMAP_ADMISSION` and a fresh result
directory. Do not repeat an unresolved start. Enforced limits: less
than 32 MiB module, at most 96 MiB linear memory, 650,000,000 fuel,
and under 4,000 bytes output. These are caps, not a measured result.

The verifier consumes only the output and fixture: it recomputes
five-neighbor trustworthiness from the 96×2 witness and checks all
4,560 pairs, three labels/groups, ARI 1 and membership strength bounds.
Its host control was 2,322 bytes and rejected five distinct corrupt
outputs. These were checks on a host witness, not on WASI. Arbitrary
UMAP configuration and new input data are intentionally out of scope
for this first measured composition.
