# Original SciPy causal FIR filtering

Apply a supplied finite impulse response filter to one real channel and carry the unchanged final state across short chunks. This is useful for measured-signal smoothing and streamed processing without loading a whole record. It does not expose IIR, zero-phase filtering, FIR design, or a general native signal backend.

The [source builder](build_fir.py) verifies `_signaltools.py` at SciPy [e4e854ea](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc), extracts the unchanged original `lfilter` and input validator, and layers them onto the [original SOS response closure](../sos-response/README.md). The wrapper admits only finite one-dimensional data, 1–16 taps, 1–256 samples, a nonzero scalar denominator, and an optional correctly sized transposed state. The upstream NumPy-only FIR branch runs; the native IIR path is never called.

The [reference](oracle_fir.py) uses direct rational tap-and-delay indexing, not a convolution implementation or the target state update. Four fixtures verify impulse, nonzero initial state with chunks shorter than the filter memory, single-tap empty state, and a zero-input boundary tail. Both the output and ending state agree exactly on the binary-rational fixtures; a primed example returns `[2,-17/4,37/4,-3,5/2,7/2]` and state `[5/2,11/2,-2]`. The impulse's independent 80-digit DTFT agrees with genuine SciPy SOS response at six frequencies within 1.12e-16. Four invalid requests were rejected, including IIR.

To reproduce, save `_signaltools.py`, `_filter_design.py`, `_polyutils.py`, and `_arraytools.py` from that commit's `scipy/signal` directory under `src`. From a temporary copy of this folder, copy the exact merged `../sos-response/build_sos.py` as `sos_builder.py`, then run:

```sh
python3 -IB build_fir.py src sos_builder.py fhost/scipy/signal
python3 -B host_fir.py
```

[Host receipt](host-reference.json) is SciPy 1.17.0 plus the exact recovered upstream source functions. The host-only vendor alias does not change the numerical algorithm. The host check is distinct from the target measurement below.

## Ordinary offline LX job

```sh
p=docs/lx-offline/fir-filter
work=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile integration
mkdir "$work/src"
rev=e4e854eaa8f18d807cd3496028e257e36caa93cc
for f in _signaltools.py _filter_design.py _polyutils.py _arraytools.py; do
  curl -fLsS "https://raw.githubusercontent.com/scipy/scipy/$rev/scipy/signal/$f" -o "$work/src/$f"
done
python3 -IB "$p/build_fir.py" "$work/src" docs/lx-offline/sos-response/build_sos.py \
  "$work/runtime/integration-base.zip" "$work/fir.zip"
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$work/prepared" \
  --request-id public-v38-fir-once --runtime-build "$(node "$gate" --scipy-fir-filter --runtime-build)"
node "$gate" --scipy-fir-filter "$work/runtime/ode.wasm" "$work/fir.zip" "$work/runtime/loader.mjs" "$work/prepared"
```

Omitting a durable START ID performs [zero-instance admission](preflight.json). The data-only workload compares the unbroken FIR output and final state with the concatenated chunks and their individual boundary states. The 80-digit DTFT reference uses normalized FIR taps independently of the result, and checks both the actual impulse and the recovered SOS frequency response. The data-only job bounds the number of taps, samples and reported states. It accepts only scalar denominators; IIR is unsupported.

## Measured offline acceptance

One actual public WASI guest ran the original SciPy 1.18.1 FIR kernel through repository MCP. The [terminal](terminal.json) records 2.213 s and 279,208,029 of 650,000,000 fuel, one observed normal stop and two identical reads of the saved job. All samples and intermediate/ending states in the four fixtures matched the rational oracle exactly. All six SOS cross-checks matched the independently derived 80-digit DTFT within 1.395e-16. IIR remains unsupported. No replay or hosted Sites changes.
