# Legacy first-order step response, 101 samples

This reproduces the **same fixed numerical workload** as the locked
[engineering acceptance test][oldcase]: a unit step into
`H(s)=1/(s+1)` with zero initial state, on `linspace(0,5,101)`.
The earlier Linux run used **control 0.10.2** and called
`control.step_response(control.tf([1],[1,1]), T=t)`.
Its [recorded metrics][oldrecord] contain 101 samples, maximum deviation
`3.3306690738754696e-16` from `1-exp(-t)`, and endpoint
`0.9932620530009145`. The historical artifact retains metrics,
not the raw response vector; the new vector is checked against the
**same independent formula** at all 101 time values, not claimed
bit-identical to the old solver's unpublished raw vector.

## Same model and time grid; different calculation route

For `dy/dt + y = 1` on a held unit input and interval `dt=5/100`,
the scalar state update is
`y[k+1]=y[k]+(1-exp(-dt))*(1-y[k])`, with `y[0]=0`.
The source uses `expm1` for the single step weight and advances
100 intervals. It does not compute the reference formula at each
absolute time. Time points use binary64 index-times-step plus the
exact endpoint; this is the [NumPy 2.2.6 implementation][grid]
for these inputs, independently cross-checked with actual NumPy 2.3.5
on the host.

The fixture uses no optional dependency and does **not** import
the official `control` package. The original API ran in the old Linux
record only; it was **not run in this WASI reproduction**. The earlier
[control startup diagnostic](../thermal-zoh/README.md) was not retried
and is not evidence of official WASI support. This is one
first-order system and is not a general transfer-function package.

## Verified evidence

- Host tests: 3/3. All samples, unchanged-grid/monotonic checks,
  full JSON and a perturbed internal sample negative control.
- One actual **archived local** CPython 3.15.2/WASI guest passed. The
  external verifier independently read each emitted `t,y` pair,
  evaluated the old analytic reference and checked absolute error
  strictly below `1e-10` at **every** point.
- JavaScript binary64 maximum `1.1102230246251565e-16`;
  a 75-digit Decimal audit of the same captured vector gives
  `1.165034055475176e-16` (index 12). Endpoint
  `0.9932620530009145`, exit 0, empty stderr and **37,007,845 fuel**
  under a 160 million test cap.
- Complete stdout (both arrays) is 2,917 bytes, SHA-256
  `ce63e7743a04f19474ff4bbe9d8cb18138f63ceffab76af1b62e65be1ef9d8e0`.
  Source SHA-256
  `fc59c2cdf56ceb20c4144b667987ed6d4fdf87f2a046ed677dc3884234bb8a61`.
- No Sites call or deployment. Current hosted fuel, current build
  compatibility, and broader control APIs are unverified.

```sh
python3 -B -m unittest -v test_legacy_step
python3 -B wasi_legacy_step.py
timeout 20s node verify_step_local.mjs LEGACY_RUNTIME_DIR
```

The optional local runner expects an already reviewed legacy loader and
its shim, plus pinned WASM and Python gzip assets. All are checked
before one guest starts. Only unused placeholder plot entries are
provided, as this workload never plots. No dependency download or
external job is part of this procedure.

[oldcase]: https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L57-L61
[oldrecord]: https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verification-engineering.jsonl#L5
[grid]: https://github.com/numpy/numpy/blob/v2.2.6/numpy/_core/function_base.py#L127-L176
