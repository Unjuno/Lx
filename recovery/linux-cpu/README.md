# LX Linux CPU v1 — reviewed local scientific execution

This is an independent `linux-cpu-v1` profile. It is not the earlier
`native-local-v1` WASI reactor, a Sites deployment, or a remote MCP service.
It addresses native CPython extension dependencies that the current WASI
profiles cannot satisfy. Existing WASI builds, data, jobs, and Sites stay
unchanged. No runtime selection or fallback from those profiles is added.

## Trusted boundary and measured configuration

Only an explicit local operator may launch source they have reviewed and
hash-pinned. Do not use this adapter for unreviewed agent-generated programs,
public uploads, hostile code, or multi-tenant execution. Bubblewrap namespace
separation and resource limits are defense in depth, not a sandbox security
certification. This adapter has no remote listener or privileged service.
The operator controls the Linux OS, interpreter, system libraries, package
installation, private ledger and source. System libraries/kernel are not fully
content-attested; no package vulnerability audit or license audit is asserted.

Measured: Linux x86_64 Ubuntu host, glibc 2.39, CPython 3.12.3,
AMD EPYC 9254, 4 visible logical CPUs, unknown clock and other load.
Requires compatible Linux x86_64 CPython 3.12 and the installed
`/usr/bin/bwrap`, `/usr/bin/prlimit`, `/usr/bin/python3.12`, `/usr/lib`,
`/usr/lib64`. Namespace setup must succeed; never fall back to an
unsandboxed process. Guest uses `-I -S -B` and verified `/packages`.
Only trusted system libraries, the interpreter, a verified read-only package
mount and selected read-only source/input files are mounted; there is no
host home, host workspace, host credentials, host temp, or GPU device mount.
The PID and network namespaces are separate. Fresh tmpfs per invocation.
The fixed synthetic probes confirmed read-only input, absent home/workspace,
loopback-only interface view, differing network namespace and scratch isolation.

| Contract | Value |
|---|---|
| Source | 16 KiB UTF-8, exact SHA-256 |
| Inputs | 0–4 named files, each 16 MiB, exact SHA-256 |
| Outputs | 0–4 named nonempty byte arrays, each 256 KiB, `lx_emit` |
| Scratch | 64 MiB tmpfs; per-file size cap 2 MiB |
| Process limits | 4 GiB virtual address space per process, 60 s soft/62 s hard CPU seconds per process, 256 FDs, no core |
| Wall deadline | 90 s for synchronous child call; on timeout hold ledger |
| Threads | BLAS/OMP environment set to 1, JAX CPU configuration, library-specific settings in probes; not a hard global thread limit |
| Text | stdout 4000 B, stderr 2000 B; truncated text fails, bounded capture files 2 MiB each |
| Ledger | 1 active claim per DB, 512 retained jobs, no automatic eviction or release |

Per-process address space is not an RSS cap and is not an aggregate
process/cgroup limit. `--tmpfs` and file size limits are not whole-system quotas.
The limits are not the existing WASI fuel/memory metrics. Actual native CPU/GPU
or system library capabilities beyond tested operations are not implied.

## Reproducible package preparation

The 19 direct scientific requirements are recorded in `requested.txt`.
`wheel-lock.json` pins the resolved 51 distributions (including a CPU-only
PyTorch wheel from its official download host), exact filenames, URLs, sizes
and SHA-256. All are wheels, not sdists. The separate pip 25.0.1 bootstrap
wheel is pinned in `pip-lock.json`. These versions were selected as a compatible
reference set, not a claim to the latest or security-certified releases.

From the repository root, use new private paths; the host operator must
review the exact pins before installation. Download explicitly, then install
from the verified wheelhouse without a network index. `fetch` checks existing
files instead of replacing them. `prepare` refuses an existing destination.

```sh
python3 dispatch/linux_cpu_setup.py fetch --wheel-dir ./cpu-wheels --bootstrap-dir ./cpu-bootstrap
python3 dispatch/linux_cpu_setup.py prepare --wheel-dir ./cpu-wheels --bootstrap-dir ./cpu-bootstrap --home ./cpu-runtime
python3 dispatch/linux_cpu_setup.py verify --home ./cpu-runtime
```

The installer uses pinned pip, `--no-index --require-hashes --only-binary=:all:
--no-compile`, checks the installed distribution set and hashes every installed
regular file. The observed environment contains 24,094 files, 1,994,818,714 B;
51 wheels total 570,955,191 B (plus pip bootstrap 1,841,526 B).
Tree digest `4731d810c702c4d99f36fc640e04c1f1d856963ccc96e601fe6dc1b07573e841`.
Lock digest `e51aa51beff4189a134c150fbb944d98df6ac67120858f07c7a9f79e5a0268b0`.
Installation artifacts may differ with host paths/installer-generated metadata;
no byte-identical cross-machine claim. A changed tree or adapter build cannot
use the existing ledger for new execution. A failed prepare leaves an
unaccepted directory, not an executable installation. Keep the installation
private and immutable during use.

## Explicit local run and recovery

```sh
python3 dispatch/linux_cpu.py --home ./cpu-runtime --db ./cpu-runtime/jobs.db init > ./cpu-runtime/identity.json
```

For a reviewed local source `./cpu-runtime/example.py`, create an exact request
using the returned origin and runtime_build. Use `lx_emit` only if outputs are
declared. Input files, if supplied, are presented as `/work/input-NAME.bin`.

```python
import json
import numpy as np
from scipy.linalg import solve
x = solve([[3., 1.], [1., 2.]], [9., 8.])
assert np.allclose(x, [2., 3.])
lx_emit('answer', json.dumps(x.tolist()).encode())
```

```sh
python3 - <<'PY'
import json,hashlib
from pathlib import Path
p=Path('cpu-runtime')
i=json.loads((p/'identity.json').read_text())
source=p/'example.py'
r=dict(execution_profile='linux-cpu-v1', origin=i['origin'], runtime_build=i['runtime_build'],
       request_id='example-001',source=source.name,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
       inputs=[],outputs=[dict(name='answer',max_bytes=128)])
with (p/'request.json').open('x') as f:json.dump(r,f)
PY
python3 dispatch/linux_cpu.py --home ./cpu-runtime --db ./cpu-runtime/jobs.db run ./cpu-runtime/request.json --reviewed-local-source
```

Use the returned `job_id` (not a new request) to retrieve results without
loading the scientific runtime or launching a process:

```sh
python3 dispatch/linux_cpu.py --db ./cpu-runtime/jobs.db result JOB_ID
python3 dispatch/linux_cpu.py --db ./cpu-runtime/jobs.db export JOB_ID answer ./cpu-runtime/answer.json
```

Ledger 0600, FULL synchronous SQLite. The manifest binds the source bytes,
selected input hashes/lengths, outputs, origin, build, request and attempt.
Commit the running claim before launch; save all output bytes and the terminal
record transactionally. Repeating an identical request on the same DB returns
its existing record; conflicting content is rejected. Read-only result/export
validates stored hashes, even without the runtime. Export does not overwrite.
One DB is the idempotency boundary; creating another ledger is not safe replay.
Unexpected host outcome, wall timeout, or terminal persistence error holds the
slot; no automatic reconciliation, release or replay is implemented. A known
nonzero stopped process is recorded as failed. There is no lifecycle/GC API yet
and the 512-job admission limit is not a disk quota. Source and inputs must be
available and identical to repeat `run`; use `result` after removing them.
The common Portable Job interface currently does not route to this profile.

## Actual local acceptance

Final build `288271775a95193fd399ac203d6635f90a989f6846cf09bf3c9844e1b38e8af0`.
`verification.jsonl` records exact build, manifest, receipts, outputs, timing
and outcomes. 17/17 expected outcomes (14 science cases spanning the 19 direct
packages, two containment/fixture cases, one expected stopped failure).
The tested operations include:

| Packages | Fixed behavior |
|---|---|
| NumPy 2.2.6 / SciPy 1.15.3 / pandas 2.2.3 | dense solve, grouping |
| CVXPY 1.6.5 / OSQP 1.0.4 | constrained quadratic solve |
| HiGHS 1.10.0 / SciPy | simple LP optimum |
| PyWavelets 1.8.0 | wavelet analysis/synthesis |
| h5py 3.13.0 | gzip HDF5 write and read |
| JAX 0.5.3 / jaxlib 0.5.3 | CPU JIT and gradient |
| PyTorch 2.7.1+cpu | tensor autograd, CPU-only wheel |
| PyArrow 20.0.0 / Polars 1.30.0 / DuckDB 1.3.0 | Arrow → Parquet → grouping/SQL |
| scikit-image 0.25.2 | connected component region area |
| scikit-learn 1.6.1 | seeded KMeans |
| SymPy 1.14.0 | exact symbolic integration |
| Optuna 4.3.0 | deterministic finite-grid search |
| xgboost-cpu 3.0.2 / LightGBM 4.6.0 | small CPU tree model fit and prediction |

Observed call seconds (one trial per case, not performance guarantees): JAX
1.921, PyTorch 2.425, CVXPY/OSQP 1.870, Arrow/Polars/DuckDB 1.519; cold
Python process for each, sequential one slot, actual frequency/other load
unknown. The full set and package tree are not a blanket claim about all APIs.
No PyMC, NumPyro, FEniCSx, GPU, distributed scheduling or large-scale workload
acceptance was performed. All inputs are synthetic.

Repeated `run` and read-only CLI result/export returned the same record and
bytes; final job count remained 17. 182 dispatcher unit/regression tests and
2 older source-overlay tests passed (10 new Linux CPU unit tests included;
89 standard-library contract tests are a subset). Existing L1 catalog unchanged.

```sh
python3 recovery/linux-cpu/verify_linux_cpu.py --home ./cpu-runtime --state-dir ./new-cpu-acceptance
(cd dispatch && python3 -m unittest -v test_linux_cpu)
```

Only the locally executed reference and local reviewed-source contract are
accepted. No existing Site, main branch, historical data, or L1–L10 job was
changed. A distinct, stronger isolation/resource policy and explicit authorized
integration are required before accepting arbitrary code from subagents or
adding a remotely reachable execution backend.

## Additive science-plus variant

See [SCIENCE-PLUS.md](SCIENCE-PLUS.md) for a separate 85-distribution
installation and reviewed Portable Job bridge. The original pins and CPU
adapter are unchanged; do not reuse an existing ledger across builds.

## Independent engineering variant

See [ENGINEERING.md](ENGINEERING.md) for a 45-distribution engineering
profile with fixed FEM, sparse solver, control, arbitrary precision, data,
and sensitivity-analysis probes. The existing base/science-plus builds
remain distinct. The reviewed Portable Job bridge supports an explicit
engineering-v1 variant; automatic or unreviewed execution is not enabled.
