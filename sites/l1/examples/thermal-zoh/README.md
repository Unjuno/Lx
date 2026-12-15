# Bounded zero-order hold for a two-zone thermal cascade

This is a limited, dependency-free **calculation**, not the Python
Control Systems Library and not a substitute for general control design.
It discretizes a two-state, one-input linear thermal system under a
constant input over each sample, and computes two-step scalar
observability/reachability determinants for a fixed measured output.

## Fixed result, independent oracle, and limits

The normalized temperatures obey `dx/dt=A x+B u`, with
`A=[[-1,1],[0,-2]]`, `B=[1,1]`, output `y=x[0]`, and
`dt=ln(2)`. Direct integration gives
`Ad=[[1/2,1/4],[0,1/4]]` and `Bd=[5/8,3/8]`.
For zero initial state and held unit input the first three states are
`(5/8,3/8)`, `(33/32,15/32)`, and `(161/128,63/128)`.
The observability determinant for `C=[1,0]` is `1/4`; the
reachability determinant for `[Bd, Ad*Bd]` is `-3/32`.
These are exact dyadic references, not output copied from the solver.

The implementation takes the upper block of
`exp([[A,B],[0,0]]*dt)` by 32 bounded Taylor terms. It uses
finite real coefficients up to 1,000,000 in magnitude, dt in
`[1e-6,1]`, and augmented scaled infinity norm at most 3.
The exact-arithmetic matrix remainder is bounded by
`exp(3)*3^33/33! < 1.4e-20`; roundoff is separate. The fixed oracle
uses absolute tolerance `2e-13` before rounding any output. Linear
stationarity or thermal-model validity does not follow for other A/B.
The nilpotent, singular-A fixture uses exact polynomial terms and checks
two-step composition without inverting A.

```sh
python3 -B -m unittest -v test_thermal_zoh
python3 -B wasi_thermal_zoh.py
```

Host tests: **4/4 PASS**. Independent host checks against SciPy `expm`
cover 113 fixed small matrices and reach maximum absolute difference
`7.11e-15`. Archived local CPython 3.15.2/WASI with the exact standalone
fixture returned all results in **37,766,596 fuel** (cap 160 million),
exit 0, no stderr and no dependency ZIP. The 189-byte stdout has SHA-256
`9668416bcece600009da187a00ec76c94869ebdfd3c64fed49576da70574143f`.
The initial 35 million budget stopped with exit 124 and no output;
it is a distinct negative resource observation, not a successful run.
Do not infer any hosted resource requirements from these observations.

Optional standalone replay with a separately reviewed legacy runtime
folder containing its loader, shim and the pinned `.wasm.gz`/stdlib ZIP:

```sh
timeout 20s node verify_thermal_local.mjs LEGACY_RUNTIME_DIR
```

The runner verifies full local runtime and fixture pins, uses unused
placeholder plot entries solely for this non-plot workload, starts
one true guest, and makes no Sites call.

## Upstream control package boundary

The [legacy matrix][crosswalk] pins the **control 0.10.2** universal
wheel, 578,274 bytes SHA-256
`8f7b5c58f5ccd761a6c070e3dedceca4c53c7a9cf105fcc22caba7a67f99025a`.
It was not acquired or installed here; its compressed size alone
exceeds the optional single-ZIP cap. Wheel universality does not
provide missing SciPy modules.

We obtained unchanged [official control statesp.py][upstream] and the
BSD license from the immutable 0.10.2 commit. The offline builder makes
a **two-member startup diagnostic**, not a control package bundle.
The diagnostic checks the startup import which precedes control-owned
relative imports:

```python
from scipy.signal import StateSpace as signalStateSpace
from scipy.signal import cont2discrete
```

The retained SciPy ZIP's `scipy/signal/__init__.py` imports and exports
only `windows`. This is a static incompatibility at the dependency
boundary, not a live probe of the active deployment. The single archived
real WASI startup attempt hit its 300 million fuel limit with exit 124
and no stdout/stderr. It therefore **did not observe an ImportError**;
nothing passed in that attempt. No automatic or unchanged retry was
made. The startup proof exposes no external backend.

```sh
python3 -B build_control_probe.py PATH_TO_CONTROL_0_10_2_SOURCE control-statesp-0102.zip
```

Only inspect the resulting ZIP unless another diagnostic is expressly
needed. Its SHA-256 is
`6e6c10a74e4aba7676a810fcb5ce74597fa4255803cb0eebffaa1c1dd51cf5a3`
(94,450 bytes). The source lock records every original member's size,
Git blob ID and SHA-256. The committed thermal fixture neither loads
that archive nor requires SciPy. No current Sites capabilities, active
data, or production result were read, changed or inferred.

[crosswalk]: https://github.com/Unjuno/Lx/blob/6de7270/docs/lx-compatibility.json
[upstream]: https://github.com/python-control/python-control/blob/abeb0e46a3d56c98b4534f73202a5a7ef5a0af87/control/statesp.py
