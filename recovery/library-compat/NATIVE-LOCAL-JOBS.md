# LX native-local-v1: independent scientific execution backend

> **Historical snapshot / 履歴:** This document and its original measurements describe commit `8d461d23630a8856b73ff5fc43b5881d155225c1`. The completed local v1 setup, CLI, bundles, scratch, workflow and lifecycle instructions are in [LX ローカルv1](../../dispatch/NATIVE.md). Read the new runbook for current behavior and evidence; the older measurements below are preserved unchanged.

## Scope

This candidate builds on fc94955bcae695450e74b3f5ed95d5943c781053.
The earlier L1 command-WASI candidate and its Worker build are unchanged.
No production Site, main branch, remote job, credentials, data migration,
or L2–L10 changes are involved.

The full official upstream reactor is now connected to an explicit
**local-only** LX job backend, not a hosted L1 runtime. The caller selects
native-local-v1, the local database's unique origin, and its runtime build.
There is no silent fallback from Site jobs to this backend and no HTTP
listener. Existing remote workflow specs keep their original shape and
tool names.

## 1. Pinned runtime and local resource contract

The preceding native reference experiment established that the official
wasi-python 0.1.7 reactor with Wasmtime 51.0.0 can execute broader native
SciPy, statsmodels and scikit-learn operations. This backend uses the
same official runtime artifacts, and verifies their SHA-256 on
initialization and before executing a job.

The host is a trusted Linux x86_64 CPython environment. The offline
preparation tool checks the two official wheel lengths and SHA-256
against the repository's upstream-reactor-lock.json and fixed pins,
then copies ordinary wheel members into a new private directory. It
does not install or execute those packages. Use only reviewed
hash-verified host packages; the backend does not prove the integrity
of a maliciously modified host Python process or all installed files.

~~~sh
python dispatch/prepare_native_runtime.py --wheel-dir ./reviewed-wheels --output ./native-python
export PYTHONPATH="$PWD/native-python"
python dispatch/native_jobs.py ./native.db init
python dispatch/native_jobs.py ./native.db capabilities
~~~

Fetch the two exact official files in upstream-reactor-lock.json
separately, then supply that directory to the offline preparation
command. It never downloads packages or uses a guest package manager.

| Limit | Local native backend |
|---|---|
| Guest | CPython 3.15.2, wasm32-wasip1 reactor |
| Host engine | wasi-python 0.1.7, Wasmtime 51.0.0 |
| Guest linear memory | 512 MiB maximum |
| Guest deadline | 30 seconds |
| Fuel | 30,000,000,000 Wasmtime instruction fuel, can be lowered |
| Source | 16 KiB |
| Data objects | 16 MiB each, 128 MiB aggregate logical blob bytes |
| Named inputs | Up to 4, 256 KiB selected range each |
| Named outputs | Up to 4, 256 KiB each |
| Human stdout/stderr | 4000/2000 bytes; truncated output fails |
| Local queue | 32 queued jobs, 1 running job per database |
| Retention | 512 job records maximum, no automatic eviction |
| Mounts | Only explicit read-only in-memory input files at /work |
| Network, host callback, tools, host grants, writable root, sessions | Not enabled |

The actual process's memory, compiler time, and storage overhead are
not the guest linear-memory or deadline limit. Wasmtime fuel cannot
be compared to L1's independent function/loop meter. This configuration
does not increase any existing Sites limit. No full security
certification or hosted resource claim is implied.

The local build identity includes the adapter source and pinned
runtime artifact digests; it differs from the L1 Worker build.
One database has an immutable local:<32hex> origin and pinned build.
A source/build mismatch prevents new execution, while completed
records can still be read. The runtime directory and database must
be private and controlled by the local operator.

## 2. Local job API and persistent artifacts

Initialize a new database only once; it is created with mode 0600.
Use a different new database for a different build. The call API is
a Python/CLI interface, not an MCP server or remote endpoint.

~~~sh
python dispatch/native_jobs.py ./native.db put ./input.json
python dispatch/native_jobs.py ./native.db call native_submit request.json
python dispatch/native_jobs.py ./native.db call native_receipt receipt-args.json
python dispatch/native_jobs.py ./native.db call native_continue job-args.json
python dispatch/native_jobs.py ./native.db call native_result job-args.json
python dispatch/native_jobs.py ./native.db call native_output_read output-args.json
~~~

Use the exact origin and runtime_build returned by capabilities in
request.json, together with execution_profile="native-local-v1",
request_id, code, and optional inputs. The shape of inputs.datasets
is the same as the named L1 ranges: name, dataset_id, offset, length,
and selected-range sha256. The selected bytes must verify before
acceptance and again before the committed start. They appear under
/work/input-NAME.bin. A legacy dataset_id/offset/length request uses
/work/dataset.bin instead. These modes are exclusive.

For output, native-local-v1 uses the injected guest function
lx_emit(name, bytes) when the request explicitly declares outputs.
It does NOT pretend to have L1_OUTPUT_FDS or L1_ARTIFACT_FD.
For example:

~~~python
import io, json
import numpy as np
with open("/work/input-data.bin") as f:
    x = np.array(json.load(f))
b = io.BytesIO()
np.save(b, x, allow_pickle=False)
lx_emit("state", b.getvalue())
lx_emit("summary", json.dumps({"count": int(x.size)}).encode())
~~~

Declare inputs.outputs=[{"name":"state","max_bytes":262144},
{"name":"summary","max_bytes":8192}]. Each declared output must
be present and nonempty. Single binary artifact mode is also available
using lx_emit("artifact", data), inputs.artifact="binary" and optional
artifact_limit (65536 default, maximum 262144). PNG-specific mode
and extra wheel/ZIP/directory dependencies are not implemented for
this profile; use the separately verified L1 candidate for its
corresponding supported operations. There is no runtime pip, native
dynamic loading, writable temporary directory, or project bundle
execution in this backend.

The guest wrapper emits a bounded base64 footer after ordinary return.
The host validates the required names, sizes, base64 and unique
footer; it computes every artifact SHA-256 independently. This
is a data exchange protocol, not an authentication mechanism.
Guest source is responsible for the scientific correctness of its
outputs. Ordinary log text and encoded outputs are separated; log
text is UTF-8-decoded with replacement, while artifact bytes are
preserved exactly. Output capture includes the bounded base64 envelope;
it is not the 4000-byte human log alone.

Successful result.binary_outputs (or binary_artifact) contains
content-addressed dataset_id, sha256, bytes and MIME type; a subsequent
job can use those IDs directly. Read up to 8192 bytes using
native_output_read(job_id, name, offset, length), omitting name for a
single binary artifact. Every read verifies the referenced whole
object and returns the chunk digest. It launches no guest.

The SQLite backend uses FULL synchronous transactions. A committed
running claim and attempt ID exist before calling the engine. A FIFO
queue permits one running guest per database; requests with the same
request ID and exact canonical payload return the same job. Conflicting
payloads fail. Artifacts and terminal result are saved in a single
transaction; a known blob capacity failure rolls back partial outputs
and records a failed stopped result. Unexpected host failures or
terminal commit failures hold the running row rather than replay.
There is not yet an operator-confirmed recovery/release protocol for
that held row. Neither wall-clock timeout nor process restart is
positive stop evidence. No automatic cleanup or history eviction
has been added. The logical blob quota is not a limit on total
SQLite file size. The local host/DB is trusted, not a cryptographically
authenticated remote service.

## 3. Explicit local workflow integration

The existing workflow planner and SQLite journal accept an optional
execution_profile="native-local-v1" only with a local origin. A
native workflow spec also pins the exact runtime_build. Native and
remote tool names and result manifests are intentionally distinct.

For a local spec, use the previous stage format with named outputs
and datasets from predecessors. In particular:

~~~json
{"name":"coef","from_step":"fit","output":"coeffs"}
~~~

The workflow journal commits intent with the expected canonical
request fingerprint before submission. On an unresolved intent it
looks up the same request/receipt; it never resubmits simply because
a receipt is missing. Cross-origin or cross-build responses and
mismatched fingerprints are rejected. No existing remote workflow
is routed to this engine by default.

~~~sh
python dispatch/native_workflow_step.py ./workflow.json ./native.db ./workflow.db
~~~

Each explicitly invoked step submits one ready stage OR executes
one already accepted queued stage, or performs read-only recovery.
There is no background scheduler, remote connection or automatic
loop. A running/ambiguous stage blocks progress. The journal and
job database can be reopened independently. CLI execution in a new
process may incur cold compilation again; the reference integration
test retains a single engine process and reopens the databases.

## 4. Verification evidence

Measured 2026-12-13 UTC / 2026-12-14 JST on Linux x86_64 AMD EPYC 9254,
4 visible logical CPUs, clock/contention unknown, host Python 3.12.3,
guest CPython 3.15.2, Wasmtime 51.0.0, sequential single slot,
512 MiB guest linear memory, 30 s guest deadline, 30B instruction fuel
unless explicitly lowered. No hosted job was used.

Local adapter build:
0a2c653f49a9fd22aad594f27c193e6829632b855c36a9163101049eee0612ae.
The previous L1 Worker remains byte-unmodified by this change:
a9b87adf13bd40c6cfded8b5fdfd5b3a53d0f691b58d48713952fc47b1f99ffa.

- Offline runtime preparation succeeded from the exact official
  wheel pair: 204 ordinary files, 345503670 expanded bytes. The
  prepared runtime's artifact hashes and versions verified.
- 49/49 selected Python unit tests (47 dispatch + 2 source overlays);
  11 new native tests cover FIFO, deduplication, concurrent start,
  corrupt input, cross-origin/build mismatch, storage rollback,
  uncertain host stop, commit failure, receipt identity and output
  footer validation. Prior workflow and wheel/science tests pass.
- Actual native job acceptance: 3/3 sequential science workflow stages,
  10/10 direct contract cases including expected failures, 13 guest
  invocations. The job and journal databases were reopened between
  workflow actions. Readbacks start zero guests.
- statsmodels OLS fitted coefficients [1,2] and saved NPY/JSON;
  SciPy verified coefficients, normal CDF and cubic spline and
  saved the next NPY; sklearn KMeans verified expected centers.
  Measured fuel and total call elapsed (one trial each):

| Job | Instruction fuel | Total call seconds |
|---|---:|---:|
| OLS | 17408178571 | 38.715 |
| SciPy | 9128422338 | 2.096 |
| KMeans | 16006260447 | 4.211 |

The first call includes cold compilation; it is not a guest-only
wall-clock measurement or a hosted speed claim.

- Four 256 KiB outputs, 1 MiB total, 128 full readback chunks verified
  byte-for-byte, then consumed as four inputs of another actual job.
  Read-only input, absent root write, no next-job input leak, and
  legacy single binary data mode passed.
- Missing output, caught overflow, log truncation, fuel exhaustion
  (400M instruction fuel), memory overflow and input digest mismatch
  failed as expected; invalid digest caused zero guest starts.
- Independent Python process without the native runtime on its
  PYTHONPATH read the previously stored complete result identically.
- The entire official upstream stack is not certified. Only these
  specific workloads and contract cases are tested. This change
  does not rerun every older L1 WASI acceptance suite or establish
  performance non-inferiority on hosted L1.

Reproduce actual local integration in a fresh directory:

~~~sh
PYTHONPATH="$PWD/native-python" python recovery/library-compat/verify_native_jobs.py --state-dir ./native-acceptance
(cd dispatch && python -m unittest -v test_native_jobs test_workflow_plan test_workflow_journal)
~~~

See verification-native-jobs.jsonl and native-runtime-preparation.json
for synthetic local receipts, hashes and fixed workload evidence.
The separate official-wheel hashes are in upstream-reactor-lock.json.
No actual user's data or credentials are included.

## 5. Remaining gates

A metered hosted Site adapter for the native reactor, compatible ABI,
artifact packaging, host CPU/memory/quota acceptance and rollback
are still unresolved. The current L1 remains the lightweight profile.
The native backend is useful locally with the reviewed runtime but
is not a distributed worker or deployed service. Next work should
address extra pinned dependencies/project support, controlled scratch
space for libraries that require temporary files, retained-job
reconciliation, storage lifecycle and a verified resource-aware
dispatcher without implicit cross-profile migration. Do not merge
or deploy solely on these local tests.
