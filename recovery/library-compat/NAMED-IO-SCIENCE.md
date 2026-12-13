# L1 named I/O and scientific workflow candidate

The next read-only directory dependency candidate is documented in [DIRECTORY-DEPENDENCIES.md](DIRECTORY-DEPENDENCIES.md). This file retains the evidence for the earlier build.

## Scope and status

Third local candidate layered on the general execution candidate at
08196231e838a9da108bac99fd79a3c9cead7713. Canonical v68, live Sites,
credentials, data and history remain unchanged. This is not a deployed release.

### Named inputs and binary output

- Inline WASI and project runs accept inputs.datasets: 1–4 distinct names.
  Each item must contain name, dataset_id, offset, length and sha256 of the
  selected byte range. Names are lower-case ASCII alphanumeric plus _ and -,
  1–32 characters, starting with an alphanumeric. Each is exposed read-only
  at /work/input-NAME.bin. One range is at most 262144 B; aggregate at most
  1048576 B. Every selected byte range is verified before invoking the guest.
  Missing data, invalid bounds and digest mismatches fail closed. Existing
  single dataset and named input modes are mutually exclusive.
- Binary artifact opt-in remains inputs.artifact="binary", default 65536 B.
  inputs.artifact_limit explicitly selects 1–262144 B. The PNG limit and
  validation remain unchanged. The effective limit is in the execution
  manifest. Read by runner_binary_read in chunks up to 8192 B; whole-object
  and chunk hashes are checked. The next job can consume the result directly
  as a dataset; this still provides one byte stream per job, not arbitrary
  file writes. Each chunk read revalidates the complete bounded object.
- The existing maximum 650M fuel, 96 MiB guest linear memory, one active
  execution slot, 16 KiB inline code and 3 dependency ZIPs remain unchanged.
  Existing result-archive policy, admission cap (2048 receipts), transfer
  ceilings and legacy requests are preserved.

Example input options (placeholders are not valid hashes):

```json
{
  "datasets": [
    {"name":"left","dataset_id":"FULL_DATASET_SHA256","offset":0,"length":32,"sha256":"SELECTED_RANGE_SHA256"},
    {"name":"right","dataset_id":"OTHER_DATASET_SHA256","offset":0,"length":32,"sha256":"OTHER_RANGE_SHA256"}
  ],
  "artifact":"binary",
  "artifact_limit":262144,
  "retain_result":true
}
```

For full-object ranges, sha256 equals dataset_id. For partial ranges, compute
the actual selected-byte digest before submission. Do not guess it.
Do not archive sensitive results without an explicit retention policy.

### Scientific helpers: lxscience 0.1.0

A small original pure-Python dependency, using the already bundled NumPy
and mpmath. It is intentionally a separate namespace, **not scipy.stats
or an implementation of the complete SciPy API**. No native wheels are
loaded and no upstream library is patched.

| Function | Scope |
|---|---|
| welch_ttest | Two-sided independent-sample unequal-variance t statistic, p-value, degrees of freedom |
| pearsonr | Pearson correlation and two-sided normal-null p-value (n>=3) |
| rank_average | One-based average ranks, stable sorting and exact FP64 ties |
| spearmanr | Spearman correlation and asymptotic two-sided t p-value, not exact permutation inference |
| linear_interp | 1-D piecewise linear interpolation, strictly increasing x, no extrapolation |
| rfft_spectrum | NumPy real FFT, frequency axis and complex coefficients |
| latin_hypercube | Seeded PCG64 randomized design, one sample in each stratum per dimension |

Input conversion to real FP64 is explicit; rejects non-finite, complex,
non-1-D, out-of-bound or degenerate samples. Integer distinctions beyond
FP64 precision are not guaranteed; extreme scales, subnormal values,
near-constant inputs and very small p-values are not certified. The bounded
incomplete-beta calculation uses mpmath at 40 decimal places but returns
FP64, including possible underflow. Welch assumes independent observations;
Pearson's p-value assumes the usual normal null, and Spearman's p-value is
asymptotic. Limits: at most 16384 elements per input vector; design n<=2048,
dimensions<=32 and n*dimensions<=16384. These are validation bounds,
not guarantees that every permitted input fits the guest fuel budget.
No SciPy.stats, full scipy.interpolate, native scipy.fft, statsmodels,
PyWavelets, or pyDOE3 compatibility is claimed.

```sh
python dispatch/build_lxscience.py ./lxscience.zip
```

The build reads the repository source only and produces the dependency ZIP
and hash manifest; it does not require NumPy/SciPy on the client. In the
measured environment the ZIP is 2381 bytes with SHA-256
6bbc83e03fa9e85ba889162a5255a5742553e31e9cac9c8ef7c793976a9660f9.
Register the exact ZIP on a verified private Site using its existing data
transfer route, verify dataset_id and include it in inputs.dependency_ids.
This step has NOT been performed on live L1.

### Durable single-workflow client journal

dispatch/workflow_plan.py now accepts named inputs from multiple
predecessors, pins each complete artifact hash and effective output
limit, and checks the returned execution manifest. Explicit dependencies
must identify every upstream stage. The old single-dataset plan is unchanged.

dispatch/workflow_journal.py stores the exact workflow spec and records in
SQLite using FULL synchronous transactions and BEGIN IMMEDIATE. Reserve
writes an intent before returning one submit action. An unresolved intent
survives a process restart and returns a read-only receipt/result lookup
instead of another submission. Duplicate/concurrent local reservations
are blocked. Terminal results are checked against the receipt, build,
source, dependencies, dataset ranges, output mode/limit and stopped state.
No network client or automatic retry/dispatch is added. The caller must
actually use an authenticated pinned Site and verify the returned identity;
the journal is not proof of remote authenticity. It does not coordinate
different database files or separate workflows, bypass a remote busy slot,
or verify artifact bytes itself. Store the database privately.

```sh
python dispatch/workflow_journal.py workflow.json workflow.db inspect
python dispatch/workflow_journal.py workflow.json workflow.db reserve
python dispatch/workflow_journal.py workflow.json workflow.db receipt stage-id https://VERIFIED-SITE/mcp receipt.json
python dispatch/workflow_journal.py workflow.json workflow.db result stage-id https://VERIFIED-SITE/mcp result.json
```

After reserve, send the returned exact request via the authenticated
connector only when authorized. If the submit response is lost, use the
suggested receipt lookup. A receipt-not-found response does not authorize
a new submit. Use the same job ID to resume a queued job only when permitted.

## Reproduction

Use a fresh disposable canonical v68 restoration, same dummy dashboard
suffix as earlier local evidence, and a new empty output directory.

```sh
bash recovery/restore-v68.sh appgprj_00000000000000000000000000000000 ./restored-named local-test.chatgpt.site
bash recovery/library-compat/build-named-io-candidate.sh ./restored-named
python recovery/library-compat/prepare_canaries.py --wheel-dir ./wheels --output ./canaries --download
python recovery/library-compat/prepare_general_fixture.py ./canaries/general-project.zip
python recovery/library-compat/prepare_named_fixture.py ./canaries/named-project.zip
node --expose-gc recovery/library-compat/verify_wasi.mjs ./restored-named ./canaries/resources-cases.json
node --expose-gc recovery/library-compat/verify_general.mjs ./restored-named ./canaries/resources-cases.json
node --expose-gc recovery/library-compat/verify_named_io.mjs ./restored-named ./canaries/resources-cases.json
```

Reference comparisons use official CPython 3.12 Linux wheels of NumPy 2.2.6,
SciPy 1.15.3 and mpmath 1.3.0, pinned in science-reference-lock.json.
They are host-only references, not the guest ABI. Use those hash-verified
packages in a disposable host environment (the pinned packaging 25.0 is
also needed for the existing wheel tools). With these on the Python import
path, generate the exact seeded cases and test:

```sh
(cd dispatch && OPENBLAS_NUM_THREADS=1 python -m unittest -v test_prepare_wheels test_resolve_wheels test_workflow_plan test_workflow_journal test_lxscience)
(cd recovery/library-compat && python -m unittest -v test_apply_resources test_apply_dataset_dependencies)
python dispatch/test_lxscience.py --generate ./science-canaries
node --expose-gc recovery/library-compat/verify_wasi.mjs ./restored-named ./science-canaries/science-cases.json
```

## Observed local evidence (2026-12-13 UTC)

- Build 9cf1cf728a84a4b280d968d2280b0a6673220d83184ac36e8318458050123931.
  A second build from the canonical restored baseline reproduced Worker
  and WASI runtime source byte-for-byte. Python ZIP hash unchanged:
  7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3;
  WASM hash unchanged:
  03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652.
- 31/31 Python unit tests (29 dispatch and 2 earlier source overlays).
  Five journal tests include eight concurrent reservations with exactly one
  intent, restart/receipt recovery, mismatch rejection and a two-parent join.
  Six numerical host comparison test methods cover seeded vectors, ties,
  Welch samples of lengths up to 16384, interpolation, FFT and design
  constraints. The SciPy reference emitted its usual precision-loss
  warning for a deliberately constant sample; comparisons passed.
- Five real local WASI science cases passed. Welch 146740039 fuel,
  correlation/rank 145707308, interpolation/FFT 132468123, design 137636231,
  degeneracy rejection 132167215. Guest Welch/correlation cases use small
  reference vectors; large-size host testing is not guest load acceptance.
- Seven named I/O assertions passed (including expected rejection cases):
  four 256 KiB inputs, correct numeric sum 2621440, exact 256 KiB output,
  all 32 readback chunks checked; partial range and read-only guard;
  digest mismatch failed with zero guest starts; max and legacy output
  overflow rejected; multiple project inputs+Patsy; no cross-job input leak.
  Ten invalid submission variants were rejected before any guest launch.
- All 26 prior resource/dataset cases and 9 general-execution assertions
  passed, including 25 additional local jobs to exercise eviction,
  archived result recovery and injected archive-write failure without replay.
- Two unchanged numeric workloads compared to the previous general
  candidate, three repetitions each, identical stdout. Median fuel
  309047745 -> 309116266 (+0.0222%) and 435522303 -> 435582361 (+0.0138%).
  Local guest elapsed ranges 1221.4–1315.5 -> 1251.1–1368.7 ms and
  1807.6–1964.1 -> 1682.5–1918.3 ms. This is not a speedup or a hosted
  non-inferiority claim. Environment: Linux x86_64, AMD EPYC 9254, 4 visible
  logical CPUs, unknown clock/contention, Node v24.21.0, guest CPython
  3.15.2/WASI, sequential single slot, 650M fuel and 96 MiB memory.
- The earlier 29 additional official-distribution canaries remain
  separately recorded, not re-certified in their entirety here.
  No prior known library incompatibility is silently reclassified.

Evidence: verification-named-io.jsonl, verification-lxscience.jsonl,
verification-named-regression.jsonl, verification-named-general-regression.jsonl.
These contain synthetic local job IDs and test outputs only. Storage is
mock R2 with real compiled Worker researchCall and WASI guest. Network,
hosted transfer limits, actual authentication, production data/history,
storage cost and hosted performance remain unverified. No deployment,
main merge or production job submission was performed.

## Remaining gates

Native scientific WASI ABI and missing SciPy submodules; multiple outputs
and more than 1 MiB guest snapshots; safe resource filesystem semantics;
bounded history/retention policy beyond the 2048 receipt cap; durable
authenticated scheduler and deterministic cache reuse; larger CPU/GPU
profiles; separately authorized L1 acceptance followed by non-destructive
L7 replica and fleet performance tests. Do not promote the candidate
merely because local tests passed.
