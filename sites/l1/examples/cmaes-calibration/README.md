# Bounded derivative-free response calibration with cmaes

For a small, noisy simulator that exposes scores but not gradients, the
official `cmaes.CMA` ask/tell API reaches a known optimum on a coupled
three-parameter calibration. This fills a gap distinct from the existing
fixed grid search, one-variable `fminbound`, and two-variable LP/QP
fixtures. It is also distinct from the optional **cma** distribution.
There is no new runtime dependency, network, installation or kernel.

## Immutable optional input

[CMA-ES 0.13.1][upstream] source commit
`f86f8b4b2eef8499ddd72ec749d4a4cdfbb37e19` supplies 13 unmodified Python
files in the eager import closure and its MIT license. This is a
source-closure ZIP, not the official wheel, a modified upstream package or
a compatibility claim for all cmaes operations. Optional entry points
outside that closure are not included. The fixed test uses only the
`CMA` API and NumPy. The license is kept in the generated ZIP.

1. Obtain a **local reviewed checkout** at the exact commit through normal
   GitHub access. Verify its revision. Given that checkout, the builder
   verifies SHA-256 and Git blob SHA-1 of every source file and uses stable
   ZIP_STORED entries. It never downloads or imports upstream code.
2. Run `python3 -B build_cmaes_zip.py PATH_TO_CMAES_SOURCE ./cmaes0131.zip`
   next to this document. Output must be exactly **174,235 bytes** with
   SHA-256
   `89b948ca1b70a61411ba35740ab8deb327e0e9e57bec8ced73d3e79db09ad70f`.
   No packaging-tool installation or dependency version substitution.
3. For a future authorized Sites test only, verify that the full ZIP
   digest is the already-registered immutable dataset, and that the
   execution manifest records it via `inputs.dependency_ids`. Select only
   this ZIP and a 450,000,000 fuel ceiling for
   `wasi_cmaes_calibration.py`. The WASI path and package version checks
   are additional provenance, not a substitute for the manifest SHA.
   A missing bundle means the job is not ready; never silently install a
   package, try an alternative backend or resubmit a stop-unknown job.

[upstream]: https://github.com/CyberAgentAILab/cmaes/tree/f86f8b4b2eef8499ddd72ec749d4a4cdfbb37e19

## Independent oracle and work bound

The fixture has four synthetic readings, `b = (-1.4453125, 6.265625,
6.6953125, 3.1640625)`, and three bounded coefficients. It minimizes
`||Ax−b||₂²` with rows `(4,3,-1),(2,-3,2),(3,-1,4),(1,2,3)`.
An independent exact rational normal-equation solve gives
`x*=(1/2,-3/4,5/4)` strictly inside the given box and
`f*=12255/16384 = 0.74798583984375`. The residual
`(-7,-66,71,-53)/128` is perpendicular to every column, and
`AᵀA` is positive definite (leading principal minors 30, 665, 12,255).
The optimizer gets no gradient, no exact minimum and no reference vector;
the separate acceptance tester only checks its scored proposals.

The initial loss is 155.43548583984375. Settings fix seed 23, population
8, up to 48 generations, up to 12 rejection samples then one repaired draw
per ask, and at most **385 objective evaluations** including the starting
point. Every evaluated proposal must be finite and inside the box. The
reported best loss must lie within 1e-5 of the oracle (with 2e-12 rounding
slack below it) and maximum parameter error within .002. The case refuses
an unqualified result; one generation is an explicit rejection check.
These are the fixed workload's bounds, not claims for arbitrary objectives.

## Offline evidence only

| Check | Scope | Result |
| --- | --- | --- |
| Python host | Direct ZIP import, exact rational oracle, two same-seed runs, underbudget and invalid rejection, deterministic ZIP and tamper rejection | 4/4; 385 evaluations, gap 5.16649e-6 |
| Actual older local CPython/WASI | Same pinned ZIP on legacy read-only `/work/project.zip` mount; numerics unchanged, different import-path adapter | 369 evals, gap 4.28741e-7, max error .000139953, 181,160,922 fuel, exit 0, empty stderr |
| v71 Sites optional ZIP route | No published or private Sites call in this validation | **Not run** |

The host and local WASI runs both pass the numerical tolerances but need
not reproduce identical trajectories or output bytes. Local guest stdout
SHA-256 is `de860b90d55a35f0d3c26646841104b418c610453ba5fe391ac023a82794ff4b`
(272 bytes); it is not a mandatory cross-runtime golden value. No CI, Site
deployment, registration, hosted timing or package-wide behavior is
claimed.

Host test, run next to this document with the exact ZIP on PYTHONPATH:

```sh
LX_CMAES_PINNED_SOURCE=PATH_TO_CMAES_SOURCE PYTHONPATH="$PWD/cmaes0131.zip" \
  OPENBLAS_NUM_THREADS=1 python3 -B -m unittest -v test_cmaes_calibration
```

Optional local WASI replay with a separately recovered legacy runtime
(and its normal sibling shim directory): pass the directory containing
`site-wasi-runtime.mjs`, `python315-metered.wasm.gz` and
`research-integrated.zip.gz` to:

```sh
timeout 22s node verify_legacy_wasi.mjs LEGACY_RUNTIME_DIR ./cmaes0131.zip
```

The verifier refuses changed runtime, source or ZIP bytes. It passes
empty, unused plot entries only because this fixed test never plots; it
does not qualify plotting, Sites archive ingress, or the current optional
dependency mount. No third-party source/binary or user receipt is checked
into LX by this example.
