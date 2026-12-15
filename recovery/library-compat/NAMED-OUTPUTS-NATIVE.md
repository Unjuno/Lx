# L1 named outputs and native scientific reference profile

> 現行の製品・配備対象は本人限定L1 Sitesのみです。以下のローカルWASIや他Siteの記録は検証用であり、導入依存関係・現行配備対象ではありません。

The subsequent explicit local native job and workflow backend is documented in [NATIVE-LOCAL-JOBS.md](NATIVE-LOCAL-JOBS.md). Evidence below remains for the earlier L1 candidate and separate reactor reference.

## Status and scope

This local candidate is layered on the previous directory candidate
27b5f81ef939b8e76bf6c2b2ed08cb169e9d1b51. Canonical v68, live L1–L10,
credentials, existing job histories and data were not changed. This is
not a deployed release.

The work has two separate parts: new features of the existing L1 command
WASI candidate, and a **separate, local-only native scientific reference**
using the official wasi-python reactor. The latter is not routed through
L1 and is not a replacement of the current metered WASM.

## 1. Named binary output streams (L1 candidate)

Opt in through inputs.outputs, an array of 1–4 distinct required outputs
of the form {"name":"summary","max_bytes":65536}. Names use the same
lowercase ASCII convention as named inputs (1–32 characters); each
output allows 1–262144 bytes, total configured capacity <=1048576 bytes.
This is mutually exclusive with inputs.artifact and inputs.artifact_limit.
Legacy binary/PNG semantics and limits are unchanged.

The guest receives L1_OUTPUT_FDS, a JSON object mapping output names to
distinct bounded file descriptors. These are output streams, not
filesystem paths. Every declared output must be nonempty, and a failure
or overflow of any stream fails the job even if the guest catches the
write exception. No arbitrary filesystem writes or network rights added.
For example:

~~~python
import os, json, io
import numpy as np
fds = json.loads(os.environ["L1_OUTPUT_FDS"])
b = io.BytesIO()
np.save(b, np.array([1, 2, 3]), allow_pickle=False)
os.write(fds["state"], b.getvalue())
os.write(fds["summary"], b'{"count":3}')
~~~

Use inputs.outputs=[{"name":"state","max_bytes":262144},
{"name":"summary","max_bytes":65536}], with retain_result=true if the
explicit retention policy permits archival.

A successful stopped result contains result.binary_outputs, ordered by
the declarations, with name, bytes, mime_type, dataset_id and sha256.
The execution manifest pins names and limits. Use runner_output_read
(job_id, name, offset, length) with length 1–8192, verifying the chunk
and whole-object digest. Each read verifies the referenced bounded object
and matching terminal receipt; reading does not start a new job. A later
job may directly use the exact output dataset IDs in inputs.datasets.
If storing one output fails, no successful output list is published.
Previously stored immutable data objects may remain unreferenced: this
is not a transactional deletion or storage lifecycle mechanism.
The previous request/terminal/archival limits remain in force.

The offline DAG planner accepts outputs declarations and named references
{"name":"left","from_step":"parent","output":"state"} in datasets. It
validates output names, sizes, digests, source and predecessor states.
Missing, duplicate or mismatched output metadata blocks the handoff.
The existing SQLite reservation journal uses the same planner and remains
local/advisory; it does not automatically send MCP calls.

## 2. Additional official-wheel behavior probes (same L1 candidate)

Official pins are in extended-wheel-lock.json. All tests ran with the
actual restored CPython 3.15.2 WASI guest and mock R2. No runtime
permissions changed and no package source was patched.

| Primary library | Version | Verified operation | Outcome |
|---|---|---|---|
| xlsxwriter | 3.2.9 | Generate XLSX in BytesIO, values/formula cache verified | PASS |
| openpyxl | 3.1.5 | Read-only parse of XLSX generated in memory, including formula string | PASS (read only) |
| pypdf | 6.1.3 | In-memory blank page writer/reader and page dimensions | PASS |
| construct | 2.10.70 | Binary struct serialization and parse | PASS |
| fastjsonschema | 2.21.2 | JSON Schema accepts valid and rejects invalid object | PASS |
| scikit-opt | 0.6.6 | Small seeded genetic algorithm | PASS |
| platypus-opt | 1.4.1 | Seeded NSGA-II multi-objective optimization | PASS |
| scikit-fuzzy | 0.5.0 | Triangular membership function | PASS |
| openpyxl | 3.1.5 | Write workbook | FAIL (requires temporary file) |
| numdifftools | 0.9.41 | Numerical derivative | FAIL (scipy.ndimage missing) |

et-xmlfile 2.0.0 was imported as an openpyxl dependency. It is not
independently certified. The scikit-opt import emitted an upstream
invalid-escape SyntaxWarning, not a numerical failure. The eight passing
primary cases do not imply full package compatibility. Earlier 35 distinct
successful official-distribution examples remain recorded; eight new
primary libraries have bounded behavior evidence (43 including the
earlier 35, not counting et-xmlfile as independently tested).
Other candidate downloads were screened: filterpy and pyfinite lacked a
universal wheel among the chosen versions; control exceeded the selected
directory capacity; pyswarms requires a separate dependency closure.
These are not claimed as supported.

## 3. Native scientific stack: separate upstream reactor experiment

The L1 v68 build notes identify wasi-python 0.1.7 as upstream static
linking input. Its official wheel includes a much broader CPython 3.15.2
reactor and standard library. PyPI attests the release from
ClayGendron/wasi-python at commit 7fbabcec286837441dfa7a4ea160ee4bba7777b8.
See https://pypi.org/project/wasi-python/0.1.7/ and
https://github.com/ClayGendron/wasi-python/tree/7fbabcec286837441dfa7a4ea160ee4bba7777b8.

Exact wheel URLs/hashes are in upstream-reactor-lock.json. The pinned
wheel is 129422965 bytes. It provides:

| Asset | Bytes | SHA-256 |
|---|---:|---|
| python.wasm | 111326258 | 47187089c9074e0184b91c79dcd807a79acfa16a62385c499135dfd81baed5c2 |
| python-snapshot.wasm | 118672182 | 2ae99cea5ef4583cfe17a63aaba5eb0f3d9e2964ed6ce4fdedc82be123700e84 |
| python-stdlib.zip | 78559022 | fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4 |
| MANIFEST | 68127 | 61fe074b3295719217753b52809fb4e52e8e0828749dc424aa5b3a6b600bab87 |

The upstream reactor uses a different invocation/host ABI from the L1
command runner, and the unmodified upstream package does not supply the
L1 function/loop meter contract. Do not replace the L1 WASM or route jobs
to it automatically. The artifact size, runtime memory, host adapter,
exception handling, CPU accounting, licensing and hosted quota must be
independently accepted. A separate opt-in runtime profile preserves the
smaller L1 baseline, but this change does not implement that Site profile.

We ran the official wasmtime 51.0.0 host with wasi-python 0.1.7,
plain reactor (snapshot=False), no root, grants, mounts, host callback,
tools or disk cache; 30 s guest deadline, 4000 B output per stream,
256 max open files. These are local fixed synthetic tests only.
Three independent cap configurations were examined:

| Local reference | Memory cap | Wasmtime instruction fuel cap | Cases passed |
|---|---:|---:|---:|
| bounded | 96 MiB | 650000000 | 2/6 |
| reference | 512 MiB | 6000000000 | 3/6 |
| extended reference | 512 MiB | 30000000000 | 6/6 |

At 96 MiB/650M the four numerical imports/operations exhausted fuel.
At 512 MiB/6B only SciPy interpolation/FFT/ndimage passed among the four
numerical cases. At 512 MiB/30B all fixed cases passed:

| Extended reference workload | Observed Wasmtime fuel |
|---|---:|
| SciPy t-test and normal CDF | 9128097933 |
| SciPy cubic spline, FFT, Gaussian filter | 5617236553 |
| statsmodels OLS | 17402532384 |
| sklearn KMeans | 16007251871 |

Startup and simple no-root write-denial probes also passed in every
configuration. This demonstrates a working upstream native numerical
stack with those explicit reference limits, not minimum required memory,
minimum required fuel, full library compatibility, or L1 execution.
Wasmtime instruction fuel and L1 function/loop fuel are different metrics
and **must not be converted or directly compared**. The caps above did
not change L1. Cold first-call compile time (~36–38 s total wall time)
is also distinct from the guest deadline and subsequent calls. Neither
full sandbox certification nor hosted performance has been established.
PyWavelets, PyTorch, JAX and SALib were not tested on this reactor.

## 4. Reproduction and regression evidence

Use a fresh disposable canonical v68 restore with the same dummy suffix.
The full named-output candidate build is reproducible via:

~~~sh
bash recovery/restore-v68.sh appgprj_00000000000000000000000000000000 ./restored-outputs local-test.chatgpt.site
bash recovery/library-compat/build-named-outputs-candidate.sh ./restored-outputs
python recovery/library-compat/prepare_extended_canaries.py --wheel-dir ./extended-wheels --output ./extended-canaries --download
node --expose-gc recovery/library-compat/verify_directory.mjs ./restored-outputs ./extended-canaries/directory-cases.json
node --expose-gc recovery/library-compat/verify_named_outputs.mjs ./restored-outputs ./extended-canaries/directory-cases.json
~~~

The extended library harness intentionally exits nonzero for the two
documented failures. For the separate upstream reference, use the
hash-verified official wheel pair from upstream-reactor-lock.json in
a disposable Python 3.12 Linux x86_64 environment, without installing
anything into L1. Run:

~~~sh
python recovery/library-compat/verify_upstream_reactor.py
python recovery/library-compat/verify_upstream_reactor.py --extended
~~~

The script checks all four native artifact SHA-256 values and uses only
fixed canaries, no live endpoints. See pinned earlier test procedures
for the host reference scientific packages and existing fixtures.

Observed local candidate build:
a9b87adf13bd40c6cfded8b5fdfd5b3a53d0f691b58d48713952fc47b1f99ffa.
Second fresh copy of restored v68 reproduced Worker and WASI runtime
source byte-for-byte. Same Python ZIP
7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3
and same L1 metered WASM
03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652.

- 38/38 host unit tests. Existing build artifact, PNG, ledger, receipts,
  dashboard and indexed transfer checks passed.
- 6/6 named-output contract cases including three expected failure cases;
  four 256 KiB outputs (1 MiB total), all 128 readback chunks and full
  byte contents verified; next guest directly consumed all four.
  Six invalid declarations rejected, no new descriptors in legacy
  jobs, previous output references readable after 25 additional local
  jobs with zero replay. Corrupt output and failed second storage write
  rejected; no partial successful metadata. Storage is synthetic mock R2.
- 58/58 preceding integration assertions: 26 resource/dataset, 7 named
  input, 9 general execution, 5 lxscience, 6 directory library and 5
  directory contract cases. General execution includes 25 additional
  local eviction jobs and archive write-failure recovery.
- 8/10 extended primary-library cases passed, 2 real failures documented,
  plus 5/5 directory contract assertions. The official native reactor
  is a separate experiment (11/18 across three caps, 6/6 at extended cap).
- Same numeric stdout on two fixed workloads, three repetitions each:
  previous -> new fuel median 309127005 -> 309093502 (-0.0108%),
  435644413 -> 435605373 (-0.0090%). Guest elapsed ranges in ms:
  1288.5–1353.9 -> 1206.7–1353.1, 1730.3–1840.6 -> 1645.6–1682.7.
  Environment Linux x86_64 AMD EPYC 9254, four visible logical CPUs,
  unknown clock/contention, Node v24.21.0, guest CPython 3.15.2/WASI,
  sequential one slot, 650M L1 fuel and 96 MiB guest memory.
  Local reference reactor uses Python host 3.12.3 and Wasmtime 51.0.0;
  cold compilation is included in first elapsed_s. No statistical or
  hosted non-inferiority claim.

Raw JSONL evidence records synthetic job IDs, manifests, results and
observed stops. The extended run is not a real Sites job. Keep the
current PR draft. Next gates: a genuine metered native Site profile
adapter and capacity plan, immutable artifact verification, hosted
acceptance/rollback/history preservation, authenticated durable scheduler
and bounded retention. No production deployment or live data change.
