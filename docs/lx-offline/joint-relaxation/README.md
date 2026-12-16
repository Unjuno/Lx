# Joint thermal relaxation
Fit a common exponential decay rate across two or three sensors, with separately estimated positive amplitudes and offsets. Use one JSON document shaped like [the example](example.json), with 6–18 increasing [time, reading, known sigma] rows per series. Each sensor has its own time origin; rate-span bounds multiply the physical rate by the longest observed span.

Use `python3 -IB docs/lx-offline/joint-relaxation/project_tool.py prepare INPUT NEW_DIRECTORY --request-id CHOSEN_ID --runtime-build VERIFIED_RUNTIME_BUILD`. Submit and recover using the [ordinary project procedure](../integration-project/README.md), then run the same local tool with `certify NEW_DIRECTORY accepted.json result.json` (host mpmath required).

SciPy LAPACK fits conditional linear parameters and native Brent finds the shared rate and profile interval. Local standard errors use the joint Jacobian with known independent Gaussian sigma. Profile endpoints are approximate, not coverage guarantees; null means no crossing within the bounds. Pooling assumes the same physical rate; divergent traces can invalidate the model. A bounded grid is not a global proof.

The independent host reference uses multiprecision weighted centered sums, golden-section minimization, bisection and independent matrix inversion. The pinned public WASI project preflight creates zero instances. No hosted changes.

## When not to trust pooling

[Three independently checked host cases](host-envelope.json) use the same three-sensor geometry:

| Case | Rate SE | Approximate profile interval | Joint minus separate chi-square |
| --- | ---: | --- | ---: |
| Identifiable | 0.0130 | [0.4060, 0.4572] | 0.045 |
| Weak: each supplied sigma multiplied by 50 | 0.6495 | Both endpoints null | 0.000018 |
| Contradictory: actual rates 0.16, 0.42, 0.90 | 0.0178 | [0.5291, 0.6020] | 262.97 |

The contradictory example produces a narrow interval around a compromise, not a reliable physical rate. For three sensors, comparing to separate fits adds two rate parameters; 5.991 is the approximate 95% chi-square cutoff under regular, independent Gaussian errors and well-identified interior fits. Do not apply it mechanically to weak, boundary, correlated, or misspecified data. This comparison is a documented host diagnostic, not an automatic warning from the guest. Neither the input nor the admitted WASI payload changed.
