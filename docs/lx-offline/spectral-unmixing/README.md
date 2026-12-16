# Separate the power of two calibrated spectral lines

Recover how much of a sampled, baseline-corrected spectrum belongs to each of two known overlapping lines. Submit frequency offsets (GHz), nonnegative measured power densities (µW/GHz), and each line's fixed center, Gaussian standard deviation and Lorentzian half-width. Original SciPy `voigt_profile` generates both templates; original SciPy `simpson` normalizes each to unit power over the supplied band and weights the residual fit; original NumPy `eigh` solves the resulting two-parameter Gram system. The data-only job returns integrated powers in µW, observed and recovered power, RMS density residual, and an identifiability ratio. The coefficients represent **power inside the sampled band**, not whole-line areas extrapolated to infinity.

This is a two-template unconstrained fit followed by a physical check, **not** a bounded nonlinear profile fit or NNLS. Identical/nearly identical templates (Gram eigenvalue ratio ≤1e-8) and materially negative estimates do not return line powers. Silent readings and nonzero readings only on a zero-weight endpoint have distinct statuses. Do not use with an unknown baseline or centers/widths, more than two components, even/repeated/non-increasing offsets, or an adjacent-pair panel width ratio above 2. Grid bounds: 5–17 offsets and 80 total samples per project; bounded magnitudes and the [Voigt](../voigt-spectroscopy/README.md) dimensionless profile limits. Tiny rounding-level negative coefficients may be set to zero; no automatic alternative fit. Report the RMS residual and normalize before comparing experiments.

The [independent oracle](verify_workload.py) reuses the pinned Decimal Voigt and rational Lagrange reference implementations, then solves the real 2×2 equations independently by determinant rather than by eigendecomposition. `python3 -B make_example.py` regenerates the supplied synthetic fixture without the guest kernels. The exact donor Simpson closures plus host-native SciPy Voigt and NumPy [passed all six outcomes](host-reference.json); calibrated powers were 2 and 5 µW, irregular sample estimate 2.052511026… and 3.886818112… µW, max scaled deviation 6.901e-16. [A separate host envelope smoke](host-project-certifier-smoke.json) used the ordinary project certifier on simulated storage (1,485-byte stdout), not a hosted or guest result.

## Reproduce the project and admit without executing

```sh
p=docs/lx-offline/spectral-unmixing
w=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$w/runtime" --profile integration
rev=e4e854eaa8f18d807cd3496028e257e36caa93cc
curl -fLsS "https://raw.githubusercontent.com/scipy/scipy/$rev/scipy/integrate/_quadrature.py" -o "$w/quadrature.py"
python3 -IB docs/lx-offline/spectral-moments/build_overlay.py "$w/quadrature.py" "$w/runtime/integration-base.zip" "$w/moments.zip"
python3 -B "$p/host_check.py" "$w/moments.zip"
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$w/prepared" \
 --request-id public-v38-spectral-unmixing-once --runtime-build "$(node "$gate" --scipy-spectral-unmixing --runtime-build)"
node "$gate" --scipy-spectral-unmixing "$w/runtime/ode.wasm" "$w/moments.zip" "$w/runtime/loader.mjs" "$w/prepared"
```

[Admission](preflight.json) pinned the exact 9,024-byte project and the unchanged **previously verified Simpson runtime pair**. It recorded zero instances, callbacks, claims and terminal writes. Caps: maximum linear memory 96 MiB, fuel 650M, stdout/stderr 4,000/2,000 bytes. The new joint target run is recorded below. After an authorized successful run, certify saved output via `python3 -IB "$p/project_tool.py" certify "$w/prepared" accepted.json result.json`; never resubmit a lost or unknown attempt. No native build or Sites change.

## Verified combined offline WASI result

One ordinary LX job called genuine SciPy 1.18.1 Voigt/Simpson and NumPy 2.5.4 eigh together on the exact public spectral-moments runtime. The six-case independent Decimal/rational certificate recovered calibrated line powers of 2 and 5 µW (binary64 rounding), 2.052511026… and 3.886818112… µW on the irregular observations, with maximum scaled discrepancy 9.126e-16. Indistinguishable lines, a negative fit, zero observation and unresolved support each returned distinct statuses without fitted powers. The guest finished normally at 2.321 seconds, 334,578,960 fuel, exit 0 and empty stderr. The second same-job read recovered the identical output without relaunch. See [START](started.json) and [terminal](terminal.json). No hosted Site was contacted.
