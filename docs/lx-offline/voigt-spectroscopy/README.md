# Voigt spectral line density

Evaluate line-density samples for an instrument-broadened spectral line without substituting a plain Gaussian in the wings. Frequency offsets and widths are measured in GHz, and output is a normalized density in reciprocal GHz. `sigma_ghz` is the Gaussian standard deviation (not FWHM), and `gamma_ghz` is the Lorentzian half width at half maximum. This adds a bounded special-function calculation in the spirit of legacy powered scientific workflows; it is not an archived Linux fixture or a line fitting or convolution API.

The data-only wrapper calls original `scipy.special.voigt_profile`. A zero Lorentzian or Gaussian width is allowed individually, giving the corresponding exact limiting density; both widths zero describe a delta distribution, not a finite density, and are refused. Mixed/Gaussian cases require `abs(offset)/sigma<=12` and `gamma/sigma<=8`; Lorentz-only offsets are bounded by `10000*gamma`. All inputs must be finite, widths nonnegative, ≤13 samples per case, ≤64 total. No fitted widths, finite bin integrals, multi-line spectra, arbitrary centers/baselines, or arbitrary-frequency extrapolation.

The [independent Decimal-240 oracle](verify_workload.py) uses closed-form Gaussian/Lorentz limits and the power series for a complex complementary error function rather than calling SciPy or floating-point Faddeeva kernels. It verifies evenness, physical GHz rescaling, and relative error in the weak Lorentz wing. Original host SciPy 1.17 agreed at all 34 points across six cases, max relative error 1.729e-14. The weak mixed wing remains about 2.2582e-13 per GHz, not zero. Seven refused inputs include the zero-width delta and unauthorized ranges. Run `python3 -B host_check.py`. See [host evidence](host-reference.json).

The compact public v38 base `scipy/special/__init__.py` imports the original ufunc module and the metered WASM contains the `scipy.special.cython_special.voigt_profile` binding. Those are static checks only; no native build or Sites change.

## Ordinary LX zero-instance admission

```sh
p=docs/lx-offline/voigt-spectroscopy
w=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$w/runtime" --profile integration
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$w/prepared" \
  --request-id public-v38-voigt-spectroscopy-once --runtime-build "$(node "$gate" --scipy-voigt-spectroscopy --runtime-build)"
node "$gate" --scipy-voigt-spectroscopy "$w/runtime/ode.wasm" "$w/runtime/integration-base.zip" "$w/runtime/loader.mjs" "$w/prepared"
```

The [pin gate](preflight.json) accepts the exact 4,887-byte project with zero guests, callbacks, claims and terminal writes. WASM, ZIP, loader and worker are unchanged. Limits are 96 MiB maximum linear memory, 650M fuel and 4,000/2,000 output bytes. The [separate simulated-receipt host certifier](host-project-certifier-smoke.json) verified all 34 host points (1,298 bytes output). It refused a zero Gaussian tail, a zero weak Lorentz wing, and an incorrect scaled-profile core value. The separately executed WASI result is recorded below.

## Verified offline WASI result

The one ordinary LX run used genuine SciPy 1.18.1 on unmodified public v38. The independent Decimal-240 oracle verified all 34 values across six cases, including both zero-width limits, symmetry under offset reversal, inverse-GHz rescaling, and broad and weak Lorentz components. The smallest Gaussian sample was 4.292767471326121e-32 per GHz; the weak mixed wing remained 2.258219115139612e-13 per GHz, within 1.735e-14 relative error, the overall maximum. Guest exit 0, empty stderr, 2.365 seconds and 332,407,739 fuel. The same saved result was read twice without relaunch. See [START](started.json) and [terminal](terminal.json). No hosted Site was contacted.
