# Correlated Gaussian exceedance risk

Estimate the chance that **both** or **either** of two uncertain quantities cross
their limits. For example, use a Gaussian model for two components whose load
margins move together. The calculation is about that model, not about whether the
Gaussian or correlation assumptions fit the equipment.

- `a` and `b` are thresholds in standard deviations above each quantity's mean:
  `(limit - mean) / standard_deviation`. Both must be in `[0, 5]`.
- `rho` is the correlation in `[-0.9, 0.9]`. Each file can have 1–6 cases;
  use unique IDs, at most 8 KiB of UTF-8 JSON, and no executable input.
- Output carries both marginals, the probability of simultaneous exceedance,
  its natural logarithm, and the probability of at least one exceedance.
  A failed numerical case has an explicit reason, not a plausible-looking value.

Start from [example.json](example.json). Changing correlation without changing
the individual margins makes the shared-load and opposing-load cases useful
for checking how dependence changes the simultaneous risk.

## Prepare, submit once, and recover

Use the same [normal LX project workflow](../integration-project/README.md).
Select a `runtime_build` whose installed integration overlay has been verified;
a hosted build cannot be inferred from an offline fingerprint.

```sh
tool=docs/lx-offline/gaussian-uncertainty/project_tool.py
python3 -IB "$tool" prepare my-risk-cases.json new-private-project \
  --request-id YOUR_UNIQUE_STABLE_REQUEST_ID --runtime-build EXPECTED_RUNTIME_BUILD_SHA256
```

Upload `dataset-put.args.json` using `runner_dataset_put`, then submit
`project-run.args.json` once through `runner_project_run`. Save its authenticated
JSON as `accepted.json`. Read `runner_result` on the same job ID, save that
output as `result.json`, and verify it locally:

```sh
python3 -IB "$tool" certify new-private-project accepted.json result.json
```

Certification needs host mpmath (tested with 1.3.0), not host SciPy. The job
itself needs only the verified WASI SciPy overlay; it never downloads
dependencies. The verifier checks the input digest, build, job identity,
terminal stop and numerical reference. If the initial response goes missing,
follow the read-only receipt procedure rather than submitting another guest.
Keep private input bundles and receipts local.

## Method and acceptance

For standard-normal variables with correlation \(r\), condition the joint
event on the first variable. The guest evaluates
`integral(a..infinity, normal_pdf(x) * Phi((rho*x-b)/sqrt(1-rho^2)) dx)`.
It uses SciPy's original
[log-domain tanh–sinh quadrature](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.tanhsinh.html)
and [log Gaussian CDF](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.log_ndtr.html).
It does not call `scipy.stats` or use sampling.

The independent reference integrates [Plackett's correlation derivative](https://doi.org/10.1093/biomet/41.3-4.351)
starting from zero joint exceedance at correlation −1. The change of variable
`r = (t^2-1)/(t^2+1)` removes the square-root factor. Scaling the positive kernel
before Gauss–Legendre integration avoids premature absolute-error convergence
on tiny probabilities. If `a+b <= 0.1`, the reference instead integrates
from independence, where the joint event remains well-conditioned. This
avoids a thin boundary layer at −1 when both thresholds are almost zero. Independent references at 55 and 85 decimal digits
must agree; product and arcsine checks cover the zero-correlation and zero-threshold
closed forms. Acceptance is 2e−9 relative joint error, 2e−9 absolute log error,
and 2e−11 absolute error for the union and marginals. The multiprecision
agreement is a numerical cross-check, not a formal enclosure.

### Measured result

[One offline public-v38 WASI run](public-v38-validation/terminal.json) passed
six cases through the repository's normal `/mcp` project path. Two read-only
retrievals returned the same job and result without replay. This used an
in-process worker and simulated object storage, not hosted Sites.

| Measurement | Result |
| --- | --- |
| Public runtime | WASI CPython 3.15.2 / SciPy 1.18.1 |
| Shared versus opposing correlation | (8.0370520e−3) versus (3.4303207e−7) joint probability at the same margins |
| Rare simultaneous exceedance | (3.8748064e−113); natural log about −258.838 |
| Largest joint relative / log absolute error | 1.83e−13 / 1.88e−13 against the independent reference |
| Guest | 3.138 s locally, exit 0, no stderr or trap |
| Fuel / configured memory cap | 339,159,961 of 650,000,000 / 96 MiB (not peak) |

[Separate host checks](host-reference.json) passed all six sample cases, all
24 additional boundary cases, and six unit tests. An earlier near-zero
reference failure led to the well-conditioned independence calculation
described above. The revised oracle [recertified the original saved result](public-v38-validation/recertified.json)
with the same job ID and output SHA-256, without another guest. The original
start and terminal record the exact then-verified oracle and gate.

### Reproduce admission and certify the saved result

Use the [public recovery recipe](../scipy-tanhsinh-nsum/README.md#cold-recovery-of-the-verified-public-profile)
to obtain `$work/runtime/ode.wasm`, its v43 loader/shim, and
`$work/integration.zip`. With host mpmath 1.3.0 and Node v24.24.0:

```sh
tool=docs/lx-offline/gaussian-uncertainty/project_tool.py
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
fixture=docs/lx-offline/gaussian-uncertainty/example.json
receipt=docs/lx-offline/gaussian-uncertainty/public-v38-validation/terminal.json
python3 -IB "$tool" prepare "$fixture" "$work/risk-prepared" \
  --request-id public-v38-gaussian-risk-once --runtime-build "$(node "$gate" --runtime-build)"
node "$gate" --gaussian-risk "$work/runtime/ode.wasm" "$work/integration.zip" \
  "$work/runtime/loader.mjs" "$work/risk-prepared"
jq .accepted "$receipt" > "$work/risk-accepted.json"
jq .result "$receipt" > "$work/risk-result.json"
python3 -IB "$tool" certify "$work/risk-prepared" "$work/risk-accepted.json" "$work/risk-result.json"
```

These commands do not submit or rerun a guest. The documented overlay must
already be verified on an intended deployment before making a hosted claim.
