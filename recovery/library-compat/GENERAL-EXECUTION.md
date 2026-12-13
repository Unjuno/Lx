# L1 general execution candidate — bounded local implementation

The next named-input, larger-output, scientific helper and durable workflow-journal candidate is documented in [NAMED-IO-SCIENCE.md](NAMED-IO-SCIENCE.md). The evidence below is retained for this earlier build.

## Scope and release status

This is a second, local-only candidate layered on the previous library candidate
(`ba0066643ba21f4edfec562453be0b6a53fe7870`). It does not change canonical
v68 restoration, live L1, other Sites, or any existing data/history.
Do not deploy before separately authorized hosted acceptance.

New capabilities are deliberately bounded:

| Capability | Implementation and boundary |
|---|---|
| Multi-module project | Immutable project ZIP, up to 256 KiB, plus up to 3 separately pinned dependency ZIPs and one read-only dataset range (up to 256 KiB). Legacy single-dependency ID still works; cannot combine it with the new list. |
| General artifact | Opt-in inputs.artifact="binary", one nonempty byte stream up to 65536 B via existing L1_ARTIFACT_FD. JSON, CSV, NPY and other opaque bytes; no arbitrary output paths. Existing PNG contract unchanged. |
| Result retention | Opt-in inputs.retain_result=true for new WASI jobs. A write-once job archive is persisted before releasing the slot; receipt, attempt and terminal record are cross-checked on read. Old results are not backfilled. Storage lifetime still depends on Site policy and existing 2048-request admission limit. |
| Binary readback | runner_binary_read(job_id,offset,length), 1–8192 B per call, whole SHA-256 and chunk SHA-256. Result contains dataset_id for the next computation; immutable bytes are revalidated. |
| Checkpoint | Explicit application-level state saved as binary artifact, e.g. NPY with allow_pickle=False; next job reads that dataset. Not transparent process/WASM-memory restoration. |
| Workflow | Offline dispatch/workflow_plan.py validates DAG, deterministic request IDs, pinned origin/build, dependency IDs, dataset range, fuel, stop receipt and complete output. Unresolved/mismatched prior sends block new submissions. Advisory only, no remote calls, no autonomous execution or cross-site caching. |
| Resources | Existing 1 active job, 96 MiB guest memory, 650M fuel, 16 KiB inline source and ZIP/transfer ceilings unchanged. |
| Native dependencies / GPU | Not added. Require separately verified compatible builds and resource design. |

For binary output, a program can write bytes already generated in its bounded
WASI guest, without enabling filesystem writes:

```python
import os, json
payload = json.dumps({"value": 42}).encode("utf-8")
os.write(int(os.environ["L1_ARTIFACT_FD"]), payload)
```

Submit with inputs={"artifact":"binary","retain_result":true}. Verify a
matching terminal receipt and successful result. Use result.binary_artifact
for bytes, sha256 and dataset_id; read bounded ranges and check the full
digest if transferring the bytes outside L1. For reuse on the same Site,
pass the exact dataset ID and byte range to runner_dataset_run. No new job
is created by reading an archived result or artifact. Results not opted into
archival retain the previous policy; never use an expired result as grounds
for automatic replay. Do not archive private data without an explicit
retention policy; the archive is private and has no automatic deletion
mechanism in this change.

Use runner_project_run with optional inputs (as above, or dependency_ids,
fuel) and dataset={"dataset_id":...,"offset":0,"length":...}. The
execution manifest pins project and dependency hashes and the dataset range.
Both legacy and new routes use the same one-slot ledger. This is still a
bounded WASI profile, not a general OS or pip execution environment.

## Local reproduction

Fresh restore only, using the same dummy suffix for comparisons:

```sh
bash recovery/restore-v68.sh appgprj_00000000000000000000000000000000 ./restored-general local-test.chatgpt.site
bash recovery/library-compat/build-general-candidate.sh ./restored-general
(cd dispatch && python -m unittest -v test_prepare_wheels test_resolve_wheels test_workflow_plan)
(cd recovery/library-compat && python -m unittest -v test_apply_resources test_apply_dataset_dependencies)
python recovery/library-compat/prepare_canaries.py --wheel-dir ./wheels --output ./canaries --download
python recovery/library-compat/prepare_general_fixture.py ./canaries/general-project.zip
node --expose-gc recovery/library-compat/verify_wasi.mjs ./restored-general ./canaries/resources-cases.json
node --expose-gc recovery/library-compat/verify_general.mjs ./restored-general ./canaries/resources-cases.json
python recovery/library-compat/prepare_extra_canaries.py --wheel-dir ./extra-wheels --output ./extra-canaries --download
node --expose-gc recovery/library-compat/verify_wasi.mjs ./restored-general ./extra-canaries/extra-cases.json
```

The last command intentionally reports the unresolved upstream library
failures (exit 1); do not reinterpret them as passes. Exact wheel hashes are
in extra-wheel-lock.json; no wheel is installed by preparation. The import-only
resources converter now explicitly lists omitted installer CLI scripts
(.data/scripts), without executing them or admitting other installation
layouts. This enables import use of PyPNG and JSON Patch.

Offline workflow spec: workflow_id, origin (exact HTTPS MCP endpoint),
runtime_build, steps with id/code/needs/dependency_ids and optional
fuel/artifact/dataset. For downstream binary output set dataset={"from_step":
"parent"} and explicitly list parent in needs. The planner outputs ready,
blocked, waiting_for_slot_evidence, completed, failed, incomplete, mismatched,
or unresolved. Supply a private records JSON map (stage ID to origin,
request_id, receipt and result). Save sending intent before submitting.
The planner does not itself prove remote authenticity or verify binary bytes;
collect and validate them through the authenticated connector. It never
submits, retries, schedules, or bypasses the one active slot.

```sh
python dispatch/workflow_plan.py workflow.json --records records.json
```

## Evidence from local restored execution, 2026-12-13 UTC

- General candidate Worker digest:
  ee6d00471b1436212c02e41862bc0ff0de3d7a655cfe00bb119c063d0e0ff207.
  A fresh second build reproduced index.js and site-wasi-runtime.mjs exactly.
  Same fixed CPython ZIP 7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3
  and WASM 03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652.
- 20/20 Python unit tests. Existing candidate build and new general build
  regression tests passed: compiled Worker, PNG, inline dependency IDs,
  start ledger, terminal and request receipts, dashboard, indexed boundary.
- 26/26 previous resource/dataset integration cases passed on the new
  candidate (verification-general-regression.jsonl).
- 9/9 general integration assertions, including three expected failure
  cases (verification-general.jsonl): two-module project+Patsy+CSV input,
  JSON->NPY checkpoint->sum 21, exact 64 KiB output, overflow rejected,
  legacy project/single dependency, CSV output, fuel exhaustion, memory
  exhaustion. 25 extra actual local WASI jobs evicted older entries;
  archived results and binary bytes remained readable with zero extra
  starts. An injected archive write fault recovered the same job exactly
  once. Corrupted artifact/archive data failed closed. All storage is
  synthetic mock R2, not production. The clock-age check is simulated.
- Extra library behavior cases: 11/13 passed, plus 3/3 base precision
  checks (FP32/FP64/complex128, exact SymPy, 80-digit mpmath).
  Thirteen additional pinned distributions succeeded: munkres, hilbertcurve,
  pyquaternion, multipledispatch, pypng, jsonpatch, jsonpointer,
  markdown-it-py, mdurl, natsort, asteval, affine, geojson. Combined with
  the prior sixteen validated pinned distributions, 29 distinct extra
  distributions have demonstrated bounded local WASI behavior.
- Two real failures: textdistance 4.6.3 expects ordinary filesystem paths
  inside its installed package; zipimport does not provide that layout.
  pyDOE3 1.0.4 imports unavailable scipy.stats. Four preparation failures
  are separately recorded in extra-preparation-screen.json: cma exceeds
  individual ZIP capacity; periodictable has unsupported .dat resources;
  SALib member exceeds limit; pygad has unresolved cloudpickle dependency.
  None is advertised as supported. Do not add fake native modules or
  weaken isolation to force compatibility.
- Baseline numeric output unchanged for 3 repeats per workload compared
  with previous library candidate. Fuel median 309116572 -> 309047745
  (-0.0223%) and 435593101 -> 435522303 (-0.0163%). Guest elapsed ranges
  1193.5–1316.5 -> 1221.4–1315.5 ms and 1647.4–1688.0 -> 1807.6–1964.1 ms.
  The second workload had increased observed elapsed time; no statistical
  non-inferiority or hosted performance claim. Environment: Linux x86_64
  AMD EPYC 9254, 4 visible logical CPUs, unknown clock/host contention,
  Node v24.21.0, CPython guest 3.15.2/WASI, sequential single slot,
  650M fuel and 96 MiB linear memory.

## Next gates, by generality rather than library count

1. Hosted acceptance for this exact candidate: preserve existing Site data,
   validate current production build and rollback, then verify actual private
   MCP transfer, archive readback, binary result, and numerical performance.
2. Native scientific coverage: scipy.stats/interpolate/fft, PyWavelets,
   statsmodels, sklearn APIs. Test native WASI ABI, memory and fuel; no
   wheel-name-only certification.
3. File-like package resources, larger data/checkpoint streaming, multiple
   inputs/outputs, durable history beyond 2048 receipts and retention policy.
4. Durable workflow runner and fair queue, explicit checkpoint contracts and
   exact-input deterministic reuse. Do not confuse offline plan with an
   autonomous or parallel scheduler.
5. Separate validated larger CPU/long-running/GPU runtime profile if needed.
   Keep private Site identities and history; clone only a tested L1 build
   after L7 non-inferiority and history acceptance.

No deployments, production jobs, changes to main or L2-L10 were performed.
