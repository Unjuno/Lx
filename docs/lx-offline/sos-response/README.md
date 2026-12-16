# Original SciPy digital SOS frequency response

Evaluate the complex response of a stable digital filter cascade on an explicit physical-frequency (Hz) grid. Use this for checking passband/stopband gain and phase of supplied filter sections, not for designing filters or filtering a time series.

The [source builder](build_sos.py) selects unchanged functions (including `freqz_sos`, `freqz` and polynomial evaluation) from SciPy [e4e854ea](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc). The three full upstream file SHA-256 values are verified. LX adds a narrow NumPy input guard: explicit vector of 1–64 frequencies within Nyquist, 1–16 finite second-order sections, monic denominators, and strict second-order Jury stability checks. Only the original polynomial evaluation branch is exposed; no FFT backend or broad `scipy.signal` namespace is installed.

The [independent oracle](oracle_sos.py) evaluates positive powers of z at 80 digits and obtains each pole analytically using the quadratic formula. Five cases cover the same cascade at 8 and 48 kHz, reversed section order, reciprocal section gains 2^20 and 2^-20, and a repeated near-unit pole (radius 255/256). The [host receipt](host-reference.json) reports worst complex error 1.935e-12 for the near-unit case and 4.951e-16 for the ordinary cascade variants. This is not a uniform error guarantee arbitrarily near resonance or the unit circle.

For a clean host test, fetch upstream `_filter_design.py`, `_polyutils.py`, and `_arraytools.py` from that commit's `scipy/signal` directory to `src`. Copy this directory's scripts to the working directory and run:

```sh
python3 -IB build_sos.py src host/scipy/signal
python3 -B host_sos.py
```

The host uses SciPy 1.17.0, NumPy and mpmath. A host-only shim aliases the older location of the vendored Array API helper; the target recipe uses the original import path. Five unsupported/unstable cases are checked for refusal. The host check does not use the target WASI runtime.

## Ordinary offline LX job

```sh
p=docs/lx-offline/sos-response
work=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile integration
mkdir "$work/src"
rev=e4e854eaa8f18d807cd3496028e257e36caa93cc
for f in _filter_design.py _polyutils.py _arraytools.py; do
  curl -fLsS "https://raw.githubusercontent.com/scipy/scipy/$rev/scipy/signal/$f" -o "$work/src/$f"
done
python3 -IB "$p/build_sos.py" "$work/src" "$work/runtime/integration-base.zip" "$work/sos.zip"
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$work/prepared" \
  --request-id public-v38-sos-once --runtime-build "$(node "$gate" --scipy-sos-response --runtime-build)"
node "$gate" --scipy-sos-response "$work/runtime/ode.wasm" "$work/sos.zip" "$work/runtime/loader.mjs" "$work/prepared"
```

The last command is [zero-instance admission](preflight.json). The data-only project supports at most five bounded stable cascades and 48 total frequency points. It reports frequency and both signed components of the response. The [independent project oracle](verify_workload.py) validates the complex values and saves separate absolute errors for real and imaginary components, plus analytic pole radii. Stability and input refusals remain in the host test. The selected polynomial branch does not call FFT.

## Measured offline acceptance

One actual public WASI guest used original SciPy 1.18.1 through repository MCP. The [terminal](terminal.json) records 2.272 s and 278,755,357 of 650,000,000 fuel, normal observed stop, and two identical reads of the same job. The independent 80-digit reference certified both signed components at all 45 frequencies. The repeated near-unit pole (radius 0.99609375) had worst real error 6.817e-13 and imaginary error 3.460e-12; ordinary cascade variants had worst complex error 4.475e-16. Reciprocal gain, section order and sampling-rate scaling agreed for this fixture. No replay or hosted Sites changes.
