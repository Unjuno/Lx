# Forecast a calibrated stiff thermal system

Fit the [two-node thermal model](../coupled-ode-calibration/README.md) using measured temperatures through the final calibration time. `forecast_times` must contain 1–6 increasing times strictly after all observations. The [example](example.json) has a fast/slow decay ratio of approximately 103, observations through time 2.8, and four later requested forecasts.

Use `python3 -IB docs/lx-offline/stiff-forecast/project_tool.py prepare INPUT.json NEW_DIRECTORY --request-id UNIQUE_ID --runtime-build VERIFIED_ODE_BUILD`, then the [normal data-only LX project route](../integration-project/README.md). After read-only same-job recovery, use the same local tool with `certify NEW_DIRECTORY accepted.json result.json`. The runtime is the [compact public ODE pair](../scipy-ode-bdf/RECOVERY.md), not the integration overlay.

The result returns forecasts for both nodes, each with a **local parameter-only standard error** propagated using the loss sensitivity. This excludes measurement noise, forcing/initial-state uncertainty, and model discrepancy; it is not a prediction interval. A fit with rate SE greater than half the rate or a rate within two SE of either fitted bound returns no forecast. The solver also refuses if forecast refinement disagrees.

Host evidence: fitted loss 0.469028643 vs analytic 0.469028685. The maximum held-out solver error at the reported parameter was 5.12e−8, while the maximum forecast error versus noise-free values from the generating parameter was 0.0041487. The latter includes estimation error and is not a numerical solver error. Maximum independent parameter-only forecast SE error was 7.51e−9. The noisy weak variant withheld forecasts; a time at or before the last measurement was rejected. [Host evidence](host-reference.json) is separate from [zero-instance admission](preflight.json); no hosted changes.

## Measured offline WASI result

[One actual compact-ODE WASI guest](terminal.json) ran through the normal repository project route using an in-process worker and simulated storage. Two read-only lookups recovered the same job and result. At t=7.5, forecasts were approximately 2.21320 and 2.16987, with local parameter-only SEs 0.03454 and 0.03453. Across all four held-out times, maximum analytic trajectory discrepancy was 5.12e−8 and independently checked SE discrepancy was 7.51e−9.

It used 478,099,201 of 650M fuel and 3.732 s locally, exiting with no stderr. Configured memory cap: 96 MiB, not measured peak. The weak-input and leaked-time rejections were measured on the host only. No hosted Site was changed or tested.
