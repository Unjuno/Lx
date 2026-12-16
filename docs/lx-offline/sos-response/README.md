# Original SciPy digital SOS frequency response

Evaluate the complex response of a stable digital filter cascade on an explicit physical-frequency (Hz) grid. Use this for checking passband/stopband gain and phase of supplied filter sections, not for designing filters or filtering a time series.

The [source builder](build_sos.py) selects unchanged functions (including `freqz_sos`, `freqz` and polynomial evaluation) from SciPy [e4e854ea](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc). The three full upstream file SHA-256 values are verified. LX adds a narrow NumPy input guard: explicit vector of 1–64 frequencies within Nyquist, 1–16 finite second-order sections, monic denominators, and strict second-order Jury stability checks. Only the original polynomial evaluation branch is exposed; no FFT backend or broad `scipy.signal` namespace is installed.

The [independent oracle](oracle_sos.py) evaluates positive powers of z at 80 digits and obtains each pole analytically using the quadratic formula. Five cases cover the same cascade at 8 and 48 kHz, reversed section order, reciprocal section gains 2^20 and 2^-20, and a repeated near-unit pole (radius 255/256). The [host receipt](host-reference.json) reports worst complex error 1.935e-12 for the near-unit case and 4.951e-16 for the ordinary cascade variants. This is not a uniform error guarantee arbitrarily near resonance or the unit circle.

For a clean host test, fetch upstream `_filter_design.py`, `_polyutils.py`, and `_arraytools.py` from that commit's `scipy/signal` directory to `src`. Copy this directory's scripts to the working directory and run:

```sh
python3 -IB build_sos.py src host/scipy/signal
python3 -B host_sos.py
```

The host uses SciPy 1.17.0, NumPy and mpmath. A host-only shim aliases the older location of the vendored Array API helper; the target recipe uses the original import path. Five unsupported/unstable cases are checked for refusal. No native build, WASI guest, or hosted change.
