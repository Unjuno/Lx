# LX CPU research release — fixed completion scope

2026-12-15 update: the hosted target is L1 only. L2–L10 are out of scope.
GPU is excluded from the required release scope. The user-facing
CPU baseline is the existing five independent local profiles (large WASI and four Linux variants) plus the locally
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
| Current L1 WASI | Identify the running owner-only build; agent-facing actual calculation, readback and duplicate request behavior | PASS (limited to the reported workloads below) |
| Hosted CPU v1.1 promotion | L1 candidate identity, deployment/rollback, history and data preservation, numerical and operational acceptance for the requested profiles | BLOCKED |

This is a complete **reviewed-source local CPU v1 contract**, not completion of
hosted CPU v1.1 on L1. The large WASI profile retains its existing restrictions. Linux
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

The December 14 read-only fleet observations in
`verification-cpu-release-hosted.json` are historical; the release checker
still validates that file as recorded. Those manifests do not establish
endpoint identity or the current L1 acceptance. Do not deploy or test
replicas for this release.

The existing owner-only L1 v68 identifies its WASI build as
`a8db995fed08c4f0b9e81fa763e44b929080354c929ce404053160c78712caaf`.
Agent-facing production checks on that build observed:

- Fixed numerical regression output matched the pinned expected output
  byte-for-byte (88 bytes), including linear algebra, least-squares
  fitting, root finding and automatic differentiation. See
  [the parity check](parity/README.md).
- An independent linear-fit request returned coefficients 2 and 3 with
  residual sum of squares 0. The repeated request retained the same job
  and attempt and the stored response was read back byte-for-byte.
- A linear P1 finite-element solve of `-u''=2` with zero endpoints used
  NumPy and the SciPy sparse subset. Refining 8 to 16 cells reduced the
  L2 error from 0.00285272 to 0.00071318, matching the expected factor 4.
  An independent native execution of the same fixed source matched the 316 output bytes. This is not a production scikit-fem or Linux-profile test.

These are existing production checks, not a newly deployed Linux or large
WASI runtime, a backup/restore of all history, or a qualification of every
library and workload. The local acceptance build in
`verification-cpu-release-l1.json` is separately identified as
`a9b87adf...`; local checks on it do not certify the existing v68.

Before promotion, require authorized deployment and rollback access, the
exact L1 candidate identity and rollback artifact, before/after history
and data integrity, proof of no unresolved active job, and measured
acceptance for the required workloads. The reviewed Linux profiles also
need a separate approved isolated CPU execution environment. No unreviewed
agent code, automatic external execution or blind retries are authorized.
On an operator-approved host, run
`python3 -I -S -B recovery/check_linux_cpu_host.py` first. The command verifies
the recorded Linux environment and installation identity without installing or
importing packages. Supply a private selected runtime directory with
`--home VARIANT=PATH` per profile; opt into the fixed no-job namespace check
with `--probe-namespace` only where authorized. A positive result covers
prerequisites and isolation startup only, not installation, science accuracy,
aggregate resources, or permission to deploy. A nonmatching host needs a
separate qualification, not disabled isolation or copied old results.

The archived checker `check_cpu_release.py --require-hosted` still returns
exit code 3; no main merge or full production acceptance is asserted.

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
