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

[The host reference](host-reference.json) fitted 14 synthetic measurements
and passed all five tests. [Public-WASI admission](public-v38-validation/preflight.json)
made no instance and no Site changes. Deployments and actual guest arithmetic
are separate from admission.
