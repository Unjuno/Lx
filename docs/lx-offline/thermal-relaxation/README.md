# Fit single-exponential relaxation

Fit a sensor's return to equilibrium, for example after a small thermal step.
The model is `offset + amplitude * exp(-decay_rate * (time - first_time))`.
Use a time unit consistently; the rate is inverse time in that unit, and
offset, amplitude and residuals use the same unit as the readings.

Start from [example.json](example.json). Supply one case with 6–30 strictly
increasing `[time, reading, sigma]` rows. `sigma` is the known standard
deviation of each reading, not a statistical weight or a fitted number.
The fit assumes independent Gaussian measurement errors, a positive amplitude,
and a single dominant relaxation mode. `decay_span_bounds` bounds
`decay_rate * (last_time - first_time)`, not the rate itself, within [0.05, 20].
The input validator also caps number sizes, minimum time spacing and the overall
JSON size (8 KiB).

## Run as a normal LX project

Use the [same upload, submit and read-only recovery sequence](../integration-project/README.md)
with this workload's preparer and a verified runtime build containing the
documented SciPy components.

```sh
tool=docs/lx-offline/thermal-relaxation/project_tool.py
python3 -IB "$tool" prepare my-measurements.json new-private-fit \
  --request-id YOUR_UNIQUE_STABLE_ID --runtime-build EXPECTED_RUNTIME_BUILD_SHA256
```

Use the generated `dataset-put.args.json` with `runner_dataset_put` and submit
`project-run.args.json` once to `runner_project_run`. Save its authenticated
JSON as `accepted.json`, then retrieve the same job with `runner_result` and
save `result.json`. If submit acknowledgement is lost, use the read-only
receipt flow in the linked guide; do not re-run an unresolved job.

```sh
python3 -IB "$tool" certify new-private-fit accepted.json result.json
```

The reference needs host mpmath (tested with 1.3.0), not host SciPy. The LX
guest does not install anything. Protect observed measurements and saved
receipts; the committed example is synthetic.

## Algorithm, diagnostics and uncertainty

For each candidate rate, the original SciPy/LAPACK
[`lstsq`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.lstsq.html)
solves the weighted linear offset and amplitude. The derivative of the profiled
chi-square identifies an interior minimum bracket on a 49-point grid. The
original SciPy Brent implementation finds the stationary rate and interval
crossings. The compact public WASI core statically registers its native
`scipy.optimize._zeros` extension; this is not the full SciPy Optimize Python
package. A search without one resolvable interior minimum, flat/invalid
amplitude, ill-conditioned Jacobian or exhausted budget fails explicitly.
A finite bracket search is not a general global-optimum guarantee.

The result returns the fitted parameters, residuals (fit minus observed),
standardized residuals, RMSE, chi-square, degrees of freedom and reduced
chi-square. Parameter covariance and local standard errors follow the
absolute-sigma Gauss–Newton approximation (the inverse weighted Jacobian
information, computed by SciPy SVD; no scaling by reduced chi-square).
The separate decay-rate interval uses the profile chi-square crossing at
`Δχ²=3.841458820694124`. It is an approximate 95% model-based interval, not
a guarantee of 95% coverage for correlated or misspecified measurements.
A side that does not cross within the rate limits is `null`, not a bound
reported as a confidence limit.

The independent checker uses high-precision centered weighted sums instead
of LAPACK, golden-section minimization rather than a SciPy derivative root,
bisection for interval endpoints, and an independent matrix inverse for
covariance. It checks the actual retrieved object's build, input and job
alongside all reported values.

## Measured offline result

[One public-v38 WASI job](public-v38-validation/terminal.json) ran through the ordinary repository project route in an in-process worker, with simulated object storage. The same job and attempt returned identical results on two read-only lookups. No hosted Site was used.

The 14-point fit returned decay rate 0.4211448952, local standard error 0.0153005960, RMSE 0.14905736, and an approximate 95% profile interval of [0.3917864489, 0.4520740650]. That interval contains the synthetic generating rate 0.42; a single fixture does not establish statistical coverage. Against the independent reference, maximum absolute errors were 5.34e−13 for parameters, 4.55e−13 for residuals, and 8.72e−17 for interval endpoints.

The guest used SciPy 1.18.1, 308,627,648 of 650,000,000 fuel, and 3.007 s locally. It exited normally with no stderr. The configured guest memory cap was 96 MiB, not measured peak memory. [Separate host evidence](host-reference.json) covers five unit tests and six held-out fits; it does not extend the WASI guarantee.

## Reproduce admission and certify the saved result

Use the [public cold recovery](../scipy-tanhsinh-nsum/README.md#cold-recovery-of-the-verified-public-profile)
to obtain the uncompressed `$work/integration.zip`, `$work/runtime/ode.wasm`,
and the v43 loader with its shim. With Node v24.24.0:

```sh
tool=docs/lx-offline/thermal-relaxation/project_tool.py
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
fixture=docs/lx-offline/thermal-relaxation/example.json
receipt=docs/lx-offline/thermal-relaxation/public-v38-validation/terminal.json
python3 -IB "$tool" prepare "$fixture" "$work/thermal-prepared" \
  --request-id public-v38-thermal-fit-once --runtime-build "$(node "$gate" --runtime-build)"
node "$gate" --thermal-fit "$work/runtime/ode.wasm" "$work/integration.zip" \
  "$work/runtime/loader.mjs" "$work/thermal-prepared"
jq .accepted "$receipt" > "$work/thermal-accepted.json"
jq .result "$receipt" > "$work/thermal-result.json"
python3 -IB "$tool" certify "$work/thermal-prepared" "$work/thermal-accepted.json" "$work/thermal-result.json"
```

These commands do not submit or start a guest. The local harness's runtime
fingerprint is not a hosted deployment ID.
