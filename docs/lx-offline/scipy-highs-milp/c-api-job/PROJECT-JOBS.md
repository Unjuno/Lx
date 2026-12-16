# Offline project jobs with durable request IDs

Use a local LX checkout to solve a data-only sparse model without creating a separate program for each problem. This is an opt-in **offline** route to the verified HiGHS C API artifact, not a change to the default Python profile, LX MCP catalog, or ChatGPT Sites.

**Requirements:** Python 3.11 or later, Node 24.24.0 and a normal local POSIX filesystem (regular files, exclusive creation, durable directory `fsync`, atomic rename). Do not place the journal on an unverified shared/remote filesystem. Obtain the exact admitted 7,705,461-byte Wasm (SHA-256 `fa1cddafa25f2c610c376f142ad50513520e096dbc80972b6a4ec51720f49d28`; [build evidence](build-terminal.json)). This repository does not install or fetch it. Use the same writable project directory for all four commands:

```sh
J=/path/to/Lx/docs/lx-offline/scipy-highs-milp/c-api-job/project_jobs.py
python3 -BI "$J" --project "$PWD" stage freight-001 model.json --certificate proof.json
python3 -BI "$J" --project "$PWD" run freight-001 /path/to/ADMITTED.wasm
python3 -BI "$J" --project "$PWD" status freight-001
python3 -BI "$J" --project "$PWD" result freight-001
```

Omit `--certificate` if you need only a feasible solution. Use an application-assigned ID no longer than 64 characters (letters, digits, hyphen, underscore; first character alphanumeric). Stage binds that ID to exact JSON, optional proof, canonical input frame, launcher and artifact hashes. Same-ID/same-input staging is idempotent; same ID with different inputs is refused. Data lives in `.lx-offline/highs-c-api/requests/` under the project. Stage copies only the model and certificate after validation, not secrets or runtime credentials. Treat the project directory as private and available to trusted local processes.

Dispatch uses a single exclusive claim, persisted before handing off to the guest runner. Concurrent runs of the same request cannot both dispatch. The wrapper does not retry on lost results or use a different ID automatically. The runner itself retains the existing 20-second deadline, 96 MiB linear-memory maximum, fuel/output limits, no preopens, no environment or filesystem/path imports. Staged dataset/proof integrity is rechecked before dispatch. Run is opt-in; neither stage nor status/result instantiates Wasm.

| State | What it means |
| --- | --- |
| `not_found` | No staged request under that ID. |
| `queued` | Exact inputs recorded; not yet claimed. |
| `optimal_certified` | Returned feasible optimum matches an independent exact certificate. |
| `infeasible_certified` | Legitimate no-solution result matches an independent contradiction/branch proof. |
| `feasible_uncertified` | Feasible primal verified; no proof of optimality was supplied. |
| `failed` | Runner observed a terminal failure, not a certified result. |
| `unknown` | Claim exists without consistent terminal evidence, or inputs/records no longer agree. Poll using the same ID; never infer a retry is safe. This also covers an in-progress run. |

Result readback authenticates saved START against the claim and original inputs, checks output hashes and independently revalidates the mathematical result. It never runs a solver. The wrapper does not implement job execution across different project directories or external hosts.

**Evidence:** Five host-only tests passed: stable stage and conflict refusal; concurrent duplicate dispatch with one observed handoff; missing-terminal refusal to replay; archived-result verification with corruption and terminal failure cases; and artifact mismatch before claims. Tests injected a fake dispatcher without starting a WASI process. The underlying artifact has actual independent LP/MILP/infeasibility acceptance from prior offline runs; the project CLI also dispatched [one independent blending LP](project-acceptance/README.md), then recovered its certified result twice without another solve.

```sh
cd docs/lx-offline/scipy-highs-milp/c-api-job
PYTHONDONTWRITEBYTECODE=1 python3 -B test_project_jobs.py
```
