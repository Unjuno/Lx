# Data-only sparse LP and MILP jobs in LX

Pass a JSON **data file**, not generated Python, to the [fixed job source](job.py). It builds a SciPy CSC matrix and calls the original `scipy.optimize.milp` in the verified compact HiGHS profile. Activation/assignment/planning problems and their continuous relaxations share the same data shape.

**Verified:** the [one offline WASI MILP run](guest-receipt.json) mounted the exact 1,963-byte freight JSON as read-only `/work/dataset.bin`. The job recovered the 60-variable, 120-nonzero allocation and objective **898** with genuine SciPy 1.18.1 HiGHS. The independent verifier checked the original file's hash, solver-output shape, every bound and row, integrality, objective and all eight rational branch bounds. Exit 0, no stderr or trap; **3.726 s**, **382,560,427 / 650,000,000** fuel, one solver thread, 96 MiB memory cap. The all-continuous data example was verified on native host SciPy 1.17.0 only through this adapter; the [same mathematical relaxation](../sparse-transport/guest-receipt.json) was already verified with the prior fixed WASI fixture. No hosted Site run or deployment is implied.

## Use the ordinary LX request and read back the result

These commands only render tool arguments. They do not access a Site or start a job.

```sh
python3 -BI prepare_request.py upload freight-milp.json
python3 -BI prepare_request.py submit freight-milp.json \
  --dataset-id DATASET_SHA_FROM_LX --request-id UNIQUE_REQUEST_ID
python3 -BI prepare_request.py receipt --request-id UNIQUE_REQUEST_ID
python3 -BI prepare_request.py result --job-id JOB_ID
```

Use `runner_capabilities` first. Run the argument JSON through the named LX tool only on an authorized runtime that **already provides** the verified `scipy.optimize.milp` HiGHS profile; do not assume a deployed LX version includes it. `runner_dataset_put` returns the immutable SHA-256; `runner_dataset_run` receives that exact ID plus the full file range and the fixed job source. If the submit reply is lost, look up the original request with `runner_request_receipt`, then recover with `runner_result`. Do not submit again when the start or result is unknown. Save the returned result JSON while available; an unavailable/expired result is not a successful verification.

```sh
python3 -BI verify_result.py freight-milp.json --lx-result saved-result.json \
  --job-id JOB_ID --certificate freight-milp.certificate.json
```

The original stdout must be one bounded JSON record. Use `--stdout saved-stdout.json` for a direct offline output. If you omit the certificate, the checker verifies feasibility and the reported objective but **does not certify optimality**. An ordinary solver status alone is not an independent proof. Files whose SHA-256 differs, failures, unknown statuses, and external-provider results are not promoted to verified results.

## Data and certificate contract

- Schema `lx.highs.sparse.v1`: integer `objective`, `lower`, `upper` and 0/1 `integrality` vectors; bounded rows `[lower, upper]` (one side may be JSON `null`); sorted unique nonzero `[row, column, coefficient]` triples, zero-indexed. Variable bounds are finite. No expressions, identifiers, or user solver options.
- Bounded to 32 KiB, 64 rows, 64 columns and 512 nonzero entries; integer magnitude at most 100,000. Keep one printed result below 3,500 bytes. See [LP](freight-lp.json) and [MILP](freight-milp.json) examples.
- The certificate can verify an exact rational global lower bound or a complete cover of up to 128 assignments over selected integer columns. Unselected integrality conditions may be relaxed safely for a lower bound. Branch infeasibility must be proved independently; otherwise treat it as unknown. The fraction-based checker has no SciPy dependency. See [LP bound](freight-lp.certificate.json) and [MILP proof](freight-milp.certificate.json).

## Offline verification without replay

Recover the [exact HiGHS pair](../COLD-PUBLIC.md) and archived loader/shim. To admit the pinned example without starting work:

```sh
node --wasm-max-mem-pages=1536 run_data_job_once.mjs \
  METERED.wasm STDLIB.zip ARCHIVED_LOADER.mjs ABSENT_JOURNAL verify \
  freight-milp.json freight-milp.certificate.json
```

Node 24.24.0 and Python 3 required. Only for a deliberately authorized fresh offline run, use `run` instead of `verify` and a 20-second outer timeout with a two-second termination grace. An existing journal, including a started record with unknown outcome, must not be replayed. The accepted run is already captured in [its start](guest-started.json) and [terminal](guest-receipt.json) records. The cold native rebuild from completely public fresh sources is still unverified; the retained-workbench rebuild was reproduced exactly.
