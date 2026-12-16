# Calibrate a driven two-node thermal model

Given two measured temperature rises, known coupling and constant power into node 1, estimate a common ambient-loss rate. The model uses normalized heat capacity: dT1/dt = power − loss*T1 − coupling*(T1−T2); dT2/dt = −loss*T2 + coupling*(T1−T2). Use consistent time and temperature units. Each of the 6–16 increasing measurement rows is [time, T1, T2, sigma1, sigma2], with known independent measurement deviations. Use [the example](example.json).

Use the [normal project route](../integration-project/README.md), with `python3 -IB docs/lx-offline/coupled-ode-calibration/project_tool.py prepare INPUT.json NEW_DIRECTORY --request-id UNIQUE_ID --runtime-build VERIFIED_ODE_BUILD` and the same local tool's `certify NEW_DIRECTORY accepted.json result.json` after read-only same-job recovery. This needs the [compact ODE profile](../scipy-ode-bdf/RECOVERY.md), not the separate tanh–sinh overlay. The independent local checker uses mpmath.

Original SciPy BDF solves temperatures and rate sensitivities; native Brent fits a bracketed stationary point. Temperatures are re-integrated at tighter tolerances, and the reference checks both integrations using closed-form symmetric modes. The rate SE is a local linearization with supplied sigma, not a coverage claim. The fit rejects unbracketed or unresolved cases; endpoint comparisons do not constitute a general global optimum proof.

Host evidence yielded rate 0.469195106 against closed-form fit 0.469195205 (absolute error 9.87e−8), maximal trajectory error 6.47e−7, and refined error 6.07e−8. The synthetic generating rate was 0.47. [Host evidence](host-reference.json) is distinct from [public WASI admission](preflight.json), which created no instance.

## Measured offline WASI result

[One actual compact-ODE WASI run](terminal.json) used SciPy 1.18.1 on the ordinary in-process LX project route. Two read-only lookups recovered the same job without replay. Fitted loss was 0.469195106 versus independent analytic fit 0.469195205. The largest trajectory error was 6.47e−7, reduced to 6.07e−8 by tightening solver tolerances. The local rate SE was 0.003924595.

It completed in 3.444 s locally, using 454,812,754 of 650M fuel, with no stderr. The configured memory cap was 96 MiB, not measured peak. This is the exact compact ODE overlay, not the separate integration overlay or a hosted deployment.
