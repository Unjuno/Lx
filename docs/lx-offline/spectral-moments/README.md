# Integrated power and centroid of a sampled spectrum

Integrate a measured, baseline-corrected **nonnegative** spectrum on a bounded frequency window. This complements the [analytic Voigt profile](../voigt-spectroscopy/README.md), which predicts point densities; this profile computes band power, centroid offset and RMS spectral width from your calibrated samples. It uses original SciPy `simpson` on irregular grids, without introducing a fit or assuming an analytic line.

Input density is µW/GHz, offsets and carrier frequency are GHz; output area is µW. The odd grid has 3–25 strictly increasing offsets, with each adjacent pair of panel widths differing by at most 2× to keep Simpson weights nonnegative. A zero spectrum has no centroid or RMS width. Exactly 2× spacing may give one endpoint zero quadrature weight: if measured power exists only at such endpoints, return `unresolved-support` rather than call it physically zero. Negative baseline-corrected data, nonfinite values, duplicated/even/too-unbalanced sampling are refused. This reports discrete quadrature moments for the supplied band only, not power outside the band, FWHM, uncertainty, or guaranteed peak resolution.

The [Fraction oracle](verify_workload.py) independently integrates each exact Lagrange basis and checks band power, centroid and squared spread. A manufactured quadratic has exact area 32/3 µW and zero centroid offset; a 3× amplitude leaves offset and variance unchanged. [Host evidence](host-reference.json): actual extracted SciPy 1.18.1 Python and its donor helpers with native NumPy, six workflows passed (four numerical, two explicit undefined) with max scaled error 1.662e-16; six invalid inputs refused.

## Cold ordinary LX candidate

```sh
p=docs/lx-offline/spectral-moments
w=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$w/runtime" --profile integration
rev=e4e854eaa8f18d807cd3496028e257e36caa93cc
curl -fLsS "https://raw.githubusercontent.com/scipy/scipy/$rev/scipy/integrate/_quadrature.py" -o "$w/_quadrature.py"
python3 -IB "$p/build_overlay.py" "$w/_quadrature.py" "$w/runtime/integration-base.zip" "$w/moments.zip"
python3 -B "$p/host_donor.py" "$w/moments.zip"
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$w/prepared" \
  --request-id public-v38-spectral-moments-once --runtime-build "$(node "$gate" --scipy-spectral-moments --runtime-build)"
node "$gate" --scipy-spectral-moments "$w/runtime/ode.wasm" "$w/moments.zip" "$w/runtime/loader.mjs" "$w/prepared"
```

The donor lacks the integrate namespace; the recipe adds only a narrow initializer and the exact unmodified upstream Simpson, `_basic_simpson` and `tupleset` definitions with their original array helpers. No native build or independent port of the algorithm. Original source Git blob `352cf1375ad13a048618800b105cc88648d92b0a`, SHA-256 `350828fd4e972e0d291ae252ce9fcb6c77dd70dae6989e9a80247be4e03091a0`. The [zero-instance gate](preflight.json) pins the exact two-record overlay and 5,842-byte ordinary project. WASM, loader and prior profiles are unchanged. The actual guest was separately authorized and is recorded below. No Site change.

## Verified offline WASI result

The genuine SciPy 1.18.1 Simpson kernel ran in one ordinary LX project and passed all six cases. Four numerical cases matched the exact quadrature reference to 1.855e-16 maximum scaled error. The quadratic band integrated to 32/3 µW with zero centroid offset, and tripling the asymmetric amplitude tripled band power without moving centroid or variance. The zero-power and unresolved-grid cases each preserve undefined moments while reporting different statuses. The guest stopped normally with exit 0 and empty stderr at 2.249 seconds and 281,638,794 fuel. Repeating the result read did not launch another guest. See [START](started.json) and [terminal](terminal.json). No hosted Site was contacted.
