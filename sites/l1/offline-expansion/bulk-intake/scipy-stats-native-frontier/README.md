# SciPy stats: pinned native and public dependency frontier

**Still blocked.** The archived LX WASI executable has SciPy **1.18.1**,
NumPy **2.5.4** and CPython **3.15.2**. The prior bounded diagnostics
reached missing `scipy.spatial`, then missing public
`scipy.optimize.milp` after genuine `cdist` succeeded. This separate
experiment does not rerun either prior stats-overlay case.

This time the isolated 43,467 B project ZIP contains unmodified release
source from the pinned sdist
`52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307`
([SciPy release source](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc)).
It appends the archived `scipy.optimize` package's path only for the
diagnostic; it does not rewrite its public exports. The archived
executable and Python ZIP are not modified.

| Genuine control or import | Result in the archived WASI guest |
| --- | --- |
| Existing sparse `vstack` | passed, sum 17; sparse and linalg native controls registered |
| Upstream `_constraints.LinearConstraint` | passed, residuals `[[4],[3]]` |
| Upstream `elementwise.find_root` | passed, roots `[3,4]` |
| Upstream `_milp.milp` import | **blocked**: real `_milp.py:7` reaches `_highs_wrapper.py:4`, then `ModuleNotFoundError: scipy.optimize._highspy._core` |
| `_highspy._highs_options`, `stats._stats`, eight other stats initializers | not registered in the archived executable; not executed |

The public `milp` and `LinearConstraint` exports are absent from the
curated optimize initializer. These direct controls do not claim that
those public exports, HiGHS, or the stats CI now work. Full synthetic
receipt: [evidence-optimize.json](evidence-optimize.json). It recorded
1,193 stdout bytes, SHA-256
`df08924dd3069002ae724644b10ca07c88225ea5edaa79b7870b893d29986d7c`,
exit 0, empty stderr and 389,036,106 fuel; exit 0 means the diagnostic
observed the native import failure as expected.

## Minimal next build, not yet performed

1. **Stage the real Python code.** Keep the SciPy 1.18.1 source pin.
   Preserve the existing spatial and sparse controls. Stage the upstream
   `_milp`, `_constraints`, `_linprog_highs`, `_highspy` wrappers and
   the measured elementwise closure. Connect the genuine public
   `milp`, `LinearConstraint` and `OptimizeWarning` from those real
   modules in the curated optimize initializer; do not replace functions
   or suppress imports. Use the existing Python iteration support already
   present in the base archive.
2. **Relink the genuine HiGHS frontier.** The retained WASI SDK 34 static
   inputs really export `PyInit__core` and `PyInit__highs_options`.
   Register them under `scipy.optimize._highspy._core` and
   `scipy.optimize._highspy._highs_options` in the metered CPython native
   table. The `.so`-suffixed inputs are **static ar archives**, not
   extensions that this runner can dynamically load from a ZIP.
   The HiGHS **1.12.0** `libhighs.a` index is thin: use the verified
   **176 WASM objects, 8,249,402 B**, with ordered-object manifest SHA
   `9c62c581c36a8ddd8dfeafa69d878ba04f0f47d5fa1e3d1fb89e9a278391c810`.
   The index SHA alone cannot authenticate the object bytes. Retain the
   C++/WASI version and link flags from this exact build. Reject unresolved
   symbols and initializer collisions; re-meter and validate without
   relaxing execution limits. First verify that the real bindings
   register and that a small public `milp` case returns its known optimum.
3. **Advance the unchanged stats import one boundary at a time.** Stage
   the upstream stats entry/source and genuine `PyInit__stats`, then
   qualify the additional eager modules against actual import traces.
   The [native inventory](native-inputs.json) gives all 11 candidate
   archives and initializers, not a proof all are required for this
   workload or a proven complete closure. Also preserve upstream support
   data when required; for example the 589,334 B Sobol direction-number
   resource is part of the upstream QMC path. All 65 non-test stats Python
   files alone were 777,754 B compressed in a local inventory, exceeding
   the archived 256 KiB single dependency limit. Plan measured runtime
   archive staging, not silent disregard of the per-job cap.
4. **Qualify the original API.** Require unmodified
   `from scipy.stats import sem,t`, then run the 95% mean interval on
   `[2,4,5,7]` and compare against the independent analytic bounds
   `[1.1876048655821463,7.812395134417853]` (maximum error 5e-12).
   Recheck the previous sparse, cdist and elementwise controls and resource
   limits on the same candidate. Until that passes mark stats **blocked**.

## Reproduce the observed frontier and verify native inputs

```sh
python3 -I -S -B prepare_optimize_prefix.py "$PINNED_SCIPY_SDIST" "$NEW_PREFIX_ZIP" &&
node verify.mjs "$ARCHIVED_LEGACY_RUNTIME" "$NEW_PREFIX_ZIP"

python3 -I -S -B verify_native_inputs.py "$PINNED_SCIPY_MESON_BUILD" "$PINNED_WASI_SDK_BIN" > checked-native-inputs.json &&
cmp native-inputs.json checked-native-inputs.json
```

There was no new native linking, no alternate implementation, no live
site call and no deployment.
