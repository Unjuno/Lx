# Repairable equipment: probability and mean time to first failure

A bounded reliability model for a machine that moves from healthy through progressively degraded states, with local repairs to the previous state. Failure is absorbing: this reports **first** failure, not steady-state availability or repeated service cycles. An original NumPy symmetric eigensolver propagates transient survival; original SciPy banded solving returns mean time to absorption. These original kernels were previously verified in [bounded state occupancy](../reversible-state-population/terminal.json) and [banded solving](../banded-systems/terminal.json) separately.

Input is genuine little-endian signed int16 NPY v1.0 in base64, two columns of progress/repair rates in units of 1/16 h⁻¹. States are ordered healthy to most degraded, followed by an implicit absorbing failure. The initial state is always healthy. Time horizon is in hours, 0–24 (positive ≥1e-8), maximum outgoing rate × horizon 24. Each case has 2–6 transient states, ≤32 total. The first repair rate is zero, other repair rates are positive, and a nonzero progression rate must be at least one quarter of its corresponding repair rate. A zero progression blocks failure exactly; no finite mean or typed triple is reported. No empirical lifetime calibration, time-varying hazards, arbitrary graph, repair after failure, or relative-precision guarantee at exceptionally small probabilities.

The output typed little-endian float64 NPY triple is `[survival_probability, failure_probability, mean_first_failure_hours]` plus explicit status and SHA-256. The [independent oracle](verify_workload.py) decodes input/output with standard-library types, solves the first-passage mean by exact rational increments, and independently computes absorption by Decimal-85 Poisson uniformization (truncation <1e-62). [Host tests](host-reference.json) matched six outcomes, including 5 h and 6 h means, 17/8 h at the rate×time bound, exact zero time and blocked failure, and seven malformed inputs. Worst absolute failure probability difference 4.45e-16. [Host recovery smoke](host-project-certifier-smoke.json) certified and reloaded five float64 triples from a simulated envelope; it is not a guest terminal.

## Reproduce and prepare without executing

```sh
p=docs/lx-offline/repairable-reliability
w=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$w/runtime" --profile integration
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$w/prepared" \
  --request-id public-v38-repairable-reliability-once --runtime-build "$(node "$gate" --scipy-repairable-reliability --runtime-build)"
node "$gate" --scipy-repairable-reliability "$w/runtime/ode.wasm" "$w/runtime/integration-base.zip" "$w/runtime/loader.mjs" "$w/prepared"
# If you already have the original accepted/result pair from a separately authorized run:
python3 -IB "$p/recover_summary.py" "$w/prepared" accepted.json result.json "$w/summaries"
```

The [admission](preflight.json) pins the exact 7,615-byte project and unchanged v38 runtime with zero instances, callbacks or writes. Limits: 96 MiB maximum linear memory, 650M fuel and 4,000/2,000 stdout/stderr bytes. Synthetic input bytes regenerate with `python3 -B make_example.py`. No generated output bytes are tracked; save the original authorized receipt separately for recovery. The separately authorized offline guest is recorded below. No native build or Site change.

## Verified offline first failure

One ordinary offline guest on unchanged public v38 used original NumPy 2.5.4 and SciPy 1.18.1. The independent oracle verified all six results: maximum first-failure probability error 4.470e-16, maximum relative time-to-failure error 1.883e-16. Exact reference means were 5 h, 6 h and 17/8 h; the short-time first-failure probability was about 9.835232632e-5. Time zero returned exact zero failure probability. A blocked path returned exact zero failure probability and no finite mean or typed result. Exit 0, empty stderr, 3.636 s and 309,978,895 fuel; rereading the same job did not relaunch.

[START](started.json) and the [redacted terminal](terminal.json) preserve original stdout/terminal SHA-256, field hashes and independent certificate without publishing either copy of inline binary output. The [host-only recovery witness](recovered-summaries.json) materialized and reloaded five byte-identical float64 triples from the actual original result, not from a replay. The tracked terminal itself cannot be used to recover binary arrays; use your authorized original saved acceptance/result. No hosted Site was contacted.
