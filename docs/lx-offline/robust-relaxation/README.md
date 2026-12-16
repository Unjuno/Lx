# Robust thermal relaxation fit

Supply one [thermal measurement case](../thermal-relaxation/README.md). This workflow compares ordinary weighted least squares with Huber loss at 1.345 standardized residual units. It retains every observation and identifies which zero-based indices are downweighted. The bounded profiler uses genuine SciPy LAPACK and native Brent. A nonconvergent fit reports a failure, not a fallback estimate.

Use `python3 -IB docs/lx-offline/robust-relaxation/project_tool.py prepare INPUT.json NEW_DIRECTORY --request-id UNIQUE_ID --runtime-build VERIFIED_RUNTIME_BUILD`, then follow the [normal project route](../integration-project/README.md), and invoke the same tool with `certify NEW_DIRECTORY accepted.json result.json`.

On the 14-point synthetic host fixture with two injected outliers, the known generating rate was 0.42. Ordinary fitting gave 0.405658; Huber gave 0.418583 and downweighted indices 2 and 9. The local Huber sandwich SE was 0.012039. The independent multiprecision score-root and sandwich calculation agreed. The SE describes local first-order uncertainty, not coverage or protection from arbitrary contamination, especially with small samples. The two loss values use different units of objective and should not be compared directly.

This fixture's dimensionless rate-span bounds are [3.5,7]. A wider scan on the same outlier data exposed profile nonconvergence; no full-domain robustness is claimed. [Host evidence](host-reference.json) is distinct from [WASI admission](preflight.json), which creates no guest.

## Measured offline WASI result

[One actual public WASI run](terminal.json) through the ordinary repository project route recovered the same job result in two read-only lookups. The Huber rate was 0.4185832 versus ordinary 0.4056577 on the contaminated fixture (generating rate 0.42). Indices 2 and 9 were downweighted, and the local sandwich standard error was 0.01203894. Independent maximum standardized residual errors were 4.31e−11 for Huber and 3.84e−12 for ordinary fitting; the sandwich standard error agreed within 1.17e−13.

The guest completed in 2.919 s locally using 318,958,299 of 650M fuel with no stderr. The configured memory cap was 96 MiB, not measured peak. This is one bounded offline fixture; hosted Sites were not changed or tested.
