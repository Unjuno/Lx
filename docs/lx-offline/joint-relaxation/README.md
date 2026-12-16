# Joint thermal relaxation
Fit a common exponential decay rate across two or three sensors, with separately estimated positive amplitudes and offsets. Use one JSON document shaped like [the example](example.json), with 6–18 increasing [time, reading, known sigma] rows per series. Each sensor has its own time origin; rate-span bounds multiply the physical rate by the longest observed span.

Use `python3 -IB docs/lx-offline/joint-relaxation/project_tool.py prepare INPUT NEW_DIRECTORY --request-id CHOSEN_ID --runtime-build VERIFIED_RUNTIME_BUILD`. Submit and recover using the [ordinary project procedure](../integration-project/README.md), then run the same local tool with `certify NEW_DIRECTORY accepted.json result.json` (host mpmath required).

SciPy LAPACK fits conditional linear parameters and native Brent finds the shared rate and profile interval. Local standard errors use the joint Jacobian with known independent Gaussian sigma. Profile endpoints are approximate, not coverage guarantees; null means no crossing within the bounds. Pooling assumes the same physical rate; divergent traces can invalidate the model. A bounded grid is not a global proof.

The independent host reference uses multiprecision weighted centered sums, golden-section minimization, bisection and independent matrix inversion. The pinned public WASI project preflight creates zero instances. No hosted changes.
