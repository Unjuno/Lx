# Original SciPy causal FIR filtering

Apply a supplied finite impulse response filter to one real channel and carry the unchanged final state across short chunks. This is useful for measured-signal smoothing and streamed processing without loading a whole record. It does not expose IIR, zero-phase filtering, FIR design, or a general native signal backend.

The [source builder](build_fir.py) verifies `_signaltools.py` at SciPy [e4e854ea](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc), extracts the unchanged original `lfilter` and input validator, and layers them onto the [original SOS response closure](../sos-response/README.md). The wrapper admits only finite one-dimensional data, 1–16 taps, 1–256 samples, a nonzero scalar denominator, and an optional correctly sized transposed state. The upstream NumPy-only FIR branch runs; the native IIR path is never called.

The [reference](oracle_fir.py) uses direct rational tap-and-delay indexing, not a convolution implementation or the target state update. Four fixtures verify impulse, nonzero initial state with chunks shorter than the filter memory, single-tap empty state, and a zero-input boundary tail. Both the output and ending state agree exactly on the binary-rational fixtures; a primed example returns `[2,-17/4,37/4,-3,5/2,7/2]` and state `[5/2,11/2,-2]`. The impulse's independent 80-digit DTFT agrees with genuine SciPy SOS response at six frequencies within 1.12e-16. Four invalid requests were rejected, including IIR.

To reproduce, save `_signaltools.py`, `_filter_design.py`, `_polyutils.py`, and `_arraytools.py` from that commit's `scipy/signal` directory under `src`. From a temporary copy of this folder, copy the exact merged `../sos-response/build_sos.py` as `sos_builder.py`, then run:

```sh
python3 -IB build_fir.py src sos_builder.py fhost/scipy/signal
python3 -B host_fir.py
```

[Host receipt](host-reference.json) is SciPy 1.17.0 plus the exact recovered upstream source functions. The host-only vendor alias does not change the numerical algorithm. No native build, target WASI guest or Hosted Sites changes.
