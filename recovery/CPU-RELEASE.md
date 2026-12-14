# LX CPU research release — fixed completion scope

2026-12-14. GPU is excluded from the required release scope. The user-facing
CPU baseline is the existing four independent local profiles plus the locally
restored lightweight L1 candidate. Do not add more libraries merely to increase
counts. Add a capability only for a concrete scientific requirement.

## Acceptance gates

| Gate | Required evidence | This candidate |
|---|---|---|
| CPU science | Existing pinned runtime/dependency builds preserved; common reviewed-source execution | PASS (local) |
| Single entry | Explicit portable request, actual input and output hashes, pinned origin/build, reviewed target | PASS (local) |
| Shared coordinator | One persistent active reservation across registered stores, common ID collision refusal, no automatic replay | PASS (cooperating local callers) |
| Recovery | Resume existing queued native receipt; collect terminal result; no re-send on missing/ambiguous evidence | PASS (local) |
| Retention | Read-only reuse and export; previous databases unchanged | PASS (local) |
| Regression | Dispatcher and overlay tests, exact restored L1 checks | PASS (recorded local tests) |
| Hosted L1–L10 | Actual site identities/builds, deployment/rollback, data/history, numerical and performance acceptance | BLOCKED |

This is a complete **reviewed-source local CPU v1 contract**, not completion of
hosted L1–L10. The large WASI profile retains its existing restrictions. Linux
profiles remain for reviewed local source only; no unreviewed subagent code,
public service, security certification or aggregate CPU/RSS guarantee. The
single shared slot applies only to callers of one coordinator DB. Direct
backend callers, another coordinator, or another host can bypass that scope;
use the registered stores exclusively through this coordinator for coordinated
work. Its admission snapshot does not reserve physical memory/disk.

## 1. Install existing fixed profiles once

Use the existing installation commands, in separate private directories:

- [native-local-v1 WASI](../dispatch/NATIVE.md) (`native_setup.py`); keep the
  verified runtime on `PYTHONPATH` for native execution.
- [Linux CPU base](linux-cpu/README.md) (`linux_cpu_setup.py`, `linux_cpu.py`).
- [science-plus](linux-cpu/SCIENCE-PLUS.md) (`linux_cpu_science.py`).
- [engineering-v1](linux-cpu/ENGINEERING.md) (`linux_cpu_engineering.py`).

The latter three variants collectively contain 107 distinct distributions,
not one combined package installation or a count of certified APIs. Use the
actual identity from each local DB to make `registry.json` as described in
[LOCAL-INTEGRATION.md](LOCAL-INTEGRATION.md). The coordinator does not install
packages, migrate DBs, change existing runtime builds or transfer data.
Prefer a separate dedicated DB per profile when starting a new workspace.

## 2. One explicit execution entry

`dispatch/lx_cpu_release.py` takes the existing `lx.local_registry/v1` and a
new private coordinator database. The registry, including resolved database
paths, origins and builds, is pinned at initialization. Up to 16 registered
local stores and 4096 retained coordinator request IDs. One active slot.

```sh
python3 dispatch/lx_cpu_release.py registry.json init coordinator.db
```

An example `job.json` (use the matching actual target ID from the registry):

```json
{
  "schema": "lx.cpu_request/v1",
  "target": "wasi",
  "request": {
    "schema": "lx.portable_job/v1",
    "request_id": "sum-001",
    "code": "import numpy as np\nlx_emit('answer',str(int(np.arange(1,4).sum())).encode())",
    "requirements": [{"operation": "numpy.ndarray"}],
    "inputs": [],
    "outputs": [{"name": "answer", "max_bytes": 32}],
    "minimum_guest_memory_bytes": 0,
    "scratch_bytes": 0,
    "allowed_targets": ["wasi"]
  },
  "datasets": [],
  "bundles": [],
  "bindings": [],
  "qualification_refs": []
}
```

For WASI, `datasets` binds the named input hashes to registered native ranges;
`bundles` uses existing native dependency IDs and `qualification_refs` can
reference an explicit `{"probe":"probe.json","db":"state/jobs.db"}` of the
selected store (see NATIVE-QUALIFICATION.md). Existing qualification and
operation checks apply. Linux uses `bindings` (`[{"name":"x","path":"x.bin"}]`)
matching the exact named input hashes in the common request; the other three
resource arrays must be empty. Linux target variant is fixed by the registry;
requires zero WASI memory/scratch fields. The common per-input/output cap is
256 KiB, 4 inputs/outputs. No change to the larger direct Linux file cap.
Linux operations are review context, not automatically certified.

```sh
python3 dispatch/lx_cpu_release.py registry.json plan job.json
```

Review the complete returned request and compiled action; retain the
`approval_sha256` returned by `plan`. Supply this exact digest in the following
explicit call. The digest binds the request and selected target; it is not a
cryptographic claim that a human reviewed the source.

```sh
PYTHONPATH=PATH_TO_VERIFIED_WASI_RUNTIME python3 dispatch/lx_cpu_release.py registry.json run coordinator.db job.json --reviewed-sha256 REVIEWED_DIGEST
```

For an explicitly selected Linux target, use `--home PATH_TO_SELECTED_RUNTIME`
instead (no WASI PYTHONPATH needed). No GPU, remote execution or automatic
fallback. An existing common request ID cannot switch to a different origin,
build or source even if a different backend is available. Changes in the
request/expected manifest require a new deliberately reviewed request ID.

```sh
python3 dispatch/lx_cpu_release.py registry.json status coordinator.db
python3 dispatch/lx_cpu_release.py registry.json result coordinator.db sum-001
python3 dispatch/lx_cpu_release.py registry.json export coordinator.db sum-001 answer answer.txt
```

The result/status/export path doesn't import the scientific runtime or start a
guest. Original output hashes are rechecked for export, no overwrite. The
read-only `lx_local.py` inventory/operations/recommend/history/key/reuse API
remains available. Cache hits are original retained results, not fabricated
receipts for a new request. Use reviewed deterministic reuse only.

## 3. Stop/recovery rules

Before sending, validate the exact backend manifest, input data and identity;
verify installation/runtime pins; reserve one common ID under `BEGIN IMMEDIATE`
and a partial unique index. A second new request while a reservation is held
is refused. Already queued/running work in registered stores also blocks new
reservation. Existing backend receipt under the proposed ID is not adopted
from outside the coordinator. Existing backend admission constraints apply.

The coordinator records the actual original backend result only after exact
manifest/receipt/stop verification and successful output-byte checks. Failed
stopped jobs are retained and release the slot; ambiguous results do not.

```sh
PYTHONPATH=PATH_TO_VERIFIED_WASI_RUNTIME python3 dispatch/lx_cpu_release.py registry.json resume coordinator.db sum-001
```

Resume is an explicit call for the same common ID. It may continue an already
accepted native queued job only. Linux resume just collects an existing
result; never starts a second process. If a crash happened after intent but
before receipt, or a result is missing/corrupted, the coordinator can remain
held indefinitely. Do not delete its database, blindly release the slot,
create another coordinator, or change request ID to retry unknown execution.
Resolve original evidence with the operator; no automatic override. This is
not a transparent checkpoint of a native process. The existing native_stream
application checkpoint workflow remains available separately.

## 4. Final recorded acceptance

Host Linux x86_64, AMD EPYC 9254, 4 visible logical CPUs, CPython 3.12.3;
actual clock/contention unknown. Existing four verified builds and the same
restored L1 candidate build. Each fixed synthetic case was run once, sequential.

| Common entry case | Result |
|---|---|
| WASI named input + NumPy | sum 6 |
| Linux base JAX CPU JIT gradient | [2,4,6] |
| science-plus ASE/PySCF RHF | -1.11675931 Hartree (STO-3G, H2 0.74 angstrom) |
| engineering FEM | 289 DOFs, L2 error .00537749 |
| WASI close/reopen after accepted queued receipt | same job ID, same output bytes |
| Known Linux failure | stopped failure retained, slot released |

Six actual jobs, five successes and one expected stopped failure. Duplicate
common ID on another target refused, other target held during queued recovery,
repeated runs/reads no extra jobs. Prior four databases (41 retained records)
SHA-256 unchanged. Separate CLI status/result/export returned exact saved bytes.
225 unit/regression tests: 223 dispatcher + 2 prior overlays (14 new coordinator
cases included); 130 standard-library contract tests are a subset.
Seven restored lightweight L1 checks passed: artifact validation (real PNG),
inline dependencies, start ledger, terminal receipt, request receipt,
ops dashboard, indexed 256 MiB metadata/range. This is local mock-storage
validation, not actual hosted transfer or a new full fleet performance test.

```sh
python3 recovery/check_cpu_release.py
(cd dispatch && python3 -m unittest -v test_lx_cpu_release)
```

Full new local run reproduction (new private state directory, exact verified
runtime homes, old registry for preservation audit):

```sh
PYTHONPATH=PATH_TO_VERIFIED_WASI_RUNTIME python3 recovery/verify_cpu_release.py --base-home BASE_HOME --science-home SCIENCE_HOME --engineering-home ENGINEERING_HOME --old-registry OLD_REGISTRY --state-dir ./cpu-release-acceptance
```

Recorded evidence: `verification-cpu-release.jsonl`, `verification-cpu-release-l1.json`,
`verification-cpu-release-manifest.json`. The checker validates committed files
and fixed outcomes, not current live execution or independent security testing.

## 5. Hosted promotion is a separate blocked gate

Read-only connector capability observations dated 2026-12-14 are in
`verification-cpu-release-hosted.json`. L1 returned build a8db995f... and
256 MiB indexed transfer; L2/4/5/7/9/10 returned a393a872... and 64 MiB.
All seven report site label L1, so these manifests are not proof of actual
endpoint identity. L3/L6/L8 lack the equivalent read capability here.
No Site deployment operation was discovered in available connectors.
No live job or deployment was performed in this acceptance.

Before promoting L1, obtain authorized deployment/rollback access, exact site
identity, rollback artifact, before/after history and data integrity, proof of
no unresolved active job, candidate build acceptance and measured numerical
correctness/non-regression against agreed baseline workload and thresholds.
Then independently accept each replica; never infer the fleet from one Site.
No main merge or production release is asserted while these gates remain held.
`check_cpu_release.py --require-hosted` returns exit code 3 (blocked). GPU is
not a blocker; missing real deployment and acceptance evidence is.

## 6. Analysis extension (CPU v1.1)

The original four-profile acceptance above is historical evidence retained in
`verification-cpu-release.jsonl` and commit 8f5a6c35b1d89905ddd81667ee9f67fcbc59d4bd.
The additive [analysis-v1 variant](linux-cpu/ANALYSIS.md) adds 20 pinned packages
(SHAP, UMAP, HDBSCAN and their dependencies), seven distributions not present
in the previous Linux variants. Union count 114; original runtimes unchanged.
The common explicit reviewed-source coordinator and registry now accept the
fifth local variant. Use a new dedicated coordinator for a changed registry;
never replay an old unresolved request in it. Current gate checks the new
`verification-cpu-release-analysis.jsonl`: five profiles, eight actual jobs,
seven successes and one expected stopped failure, zero repeats, original DBs
unchanged. Full reproduction adds `--analysis-home ANALYSIS_HOME` to the above
acceptance command. New direct analysis probes: 3/3; dispatch 228 + overlay 2
unit/regression tests. GPU remains excluded and hosted promotion remains blocked.
