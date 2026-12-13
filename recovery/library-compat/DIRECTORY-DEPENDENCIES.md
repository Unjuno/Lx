# L1 read-only directory dependencies (local candidate)

The next named-output and separate native scientific reference candidate is documented in [NAMED-OUTPUTS-NATIVE.md](NAMED-OUTPUTS-NATIVE.md). Evidence below remains for this earlier build.

## Purpose and contract

This candidate extends the named I/O candidate b9ef9199b22897938001c631a4f9582437870080.
It does not modify canonical v68, the deployed L1, other Sites, or private
data/history. It solves package resource access and a subset of bundle-size
limitations without enabling arbitrary installation, native extensions or
filesystem writes.

- Opt in with inputs.directory_dependency_id, the SHA-256 of an immutable
  directory container registered as an ordinary dataset. One directory
  container plus at most two existing dependency ZIPs; three ZIPs without
  a directory still work as before. The old singular project dependency_id
  cannot be mixed with the new directory option. The manifest and request
  fingerprint pin the directory ID.
- The snapshot is mounted read-only at /lx-deps for that job only. The
  normal import bootstrap inserts ZIP paths in their supplied order then
  /lx-deps; the project entry path, when used, retains its existing
  precedence. Avoid ambiguous import roots across base, ZIP and directory
  distributions; the offline resolver verifies the closed wheelhouse,
  not other independently supplied ZIPs. Namespace packages remain
  unsupported by the preparation tool.
- A directory container holds at most 2097152 bytes total, 256 regular
  files, 1048576 bytes per file, 1024 directory/file nodes, a 65536-byte
  manifest, 240-character ASCII relative paths and 12 path components.
  The simple length-delimited LXDIR001 format contains a manifest
  (schema lx.directory/v1, ordered file paths and lengths) and contiguous
  file bytes. No host ZIP decompression, link, executable permission,
  installer hook, arbitrary file write, native extension, .pth or
  bytecode loading is added.
- The loader checks bounded length and full content digest before parsing
  and mounting; names, types, ordering, lengths and collisions are validated.
  The runtime also bounds construction of the in-memory read-only tree.
  Every mount is job-local. Input/output, guest fuel (650M), memory (96 MiB),
  concurrency (1) and previous result-retention limits are unchanged.
- Existing resource extensions plus .dat, .tsv, .g4, .nff and .me are
  admitted in the directory profile. This supports ordinary table/grammar
  files as data, not native modules. Other wheel layouts and unsupported
  resources fail closed. Installer scripts are omitted and explicitly
  reported, just as in the prior import-only resources profile.
- No new upload route. <=256 KiB uses existing dataset put; larger objects
  use the existing segmented/owner-authenticated raw transfer procedures.
  The raw loader expects a finalized ordinary dataset object, not an
  indexed large-dataset manifest. Do not use the directory profile until
  the exact candidate build and directory_dependencies capability are
  verified.

## Prepare dependencies

Use hash-pinned, reviewed official universal wheels; packaging 25.0 is
the local preparation dependency. The offline planner evaluates the
measured CPython 3.15.2/WASI markers and reports the dependency closure and
file hashes. No wheel is installed, imported or executed by preparation.

```sh
python dispatch/prepare_directory.py \
  --require 'textdistance==4.6.3' \
  --wheel VERIFIED_WHEEL_SHA256 textdistance-4.6.3-py3-none-any.whl \
  --output textdistance.lxdir
```

The output must not exist already. The JSON plan identifies the exact
directory_dependency_id. For a package that requires a separately supplied
verified ZIP dependency, explicitly declare its version in --base and
actually provide that ZIP at runtime. For example, the periodictable
canary requires pyparsing 3.2.5 as an additional ZIP. Base package names
are not evidence of full SciPy/sklearn support. The workflow planner and
SQLite journal now preserve and verify the directory dependency ID.

## Reproduce local verification

```sh
bash recovery/restore-v68.sh appgprj_00000000000000000000000000000000 ./restored-directory local-test.chatgpt.site
bash recovery/library-compat/build-directory-candidate.sh ./restored-directory
python recovery/library-compat/prepare_directory_canaries.py --wheel-dir ./directory-wheels --output ./directory-canaries --download
node --expose-gc recovery/library-compat/verify_directory.mjs ./restored-directory ./directory-canaries/directory-cases.json
python recovery/library-compat/prepare_canaries.py --wheel-dir ./wheels --output ./canaries --download
python recovery/library-compat/prepare_named_fixture.py ./canaries/named-project.zip
node --expose-gc recovery/library-compat/verify_wasi.mjs ./restored-directory ./canaries/resources-cases.json
node --expose-gc recovery/library-compat/verify_named_io.mjs ./restored-directory ./canaries/resources-cases.json
```

With the pinned local packaging and earlier host reference
NumPy/SciPy/mpmath packages on the Python path:

```sh
(cd dispatch && OPENBLAS_NUM_THREADS=1 python -m unittest -v test_prepare_wheels test_resolve_wheels test_prepare_directory test_workflow_plan test_workflow_journal test_lxscience)
(cd recovery/library-compat && python -m unittest -v test_apply_resources test_apply_dataset_dependencies)
```

## Observed evidence (2026-12-13 UTC)

- Candidate build f3973264591d1f9ec09cdad2d459a777743e483b9f5c7a6db479bac13e7bf2e6
  reproduced from a second fresh copy of the canonical restored v68
  baseline, with identical Worker and WASI runtime bytes. Same Python ZIP
  7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3
  and metered WASM 03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652.
- 37/37 Python unit tests, including directory preparation/determinism,
  resource support, size constraints, wheel and workflow manifest checks.
  Build regression scripts passed.
- Six official pinned distribution behavior tests succeeded using the
  real CPython/WASI guest and compiled researchCall, with synthetic local
  R2. Exact official wheel URLs, SHA-256 and lengths are in
  directory-wheel-lock.json. The larger three containers (CMA, periodictable
  and PyGAD) were registered using the existing local raw stream start,
  raw PUT and finish implementation with mock storage, and all registered
  bytes were compared. No hosted transfer or real Site job was performed.

| Distribution | Tested behavior | Directory bytes | Observed fuel |
|---|---|---:|---:|
| textdistance 4.6.3 | Levenshtein and its normal resource file | 103658 | 148007229 |
| periodictable 2.0.2 | Copper mass, loaded X-ray scattering table, 8 keV factors; pyparsing 3.2.5 separate ZIP | 2033360 | 203732974 |
| cma 4.4.0 | Three CMA-ES ask/tell iterations, logging disabled | 1085776 | 543028833 |
| pygad 3.4.0 | Two generations, finite fitness; cloudpickle supplied in same directory | 596301 | 176453338 |
| cloudpickle 3.1.2 | Serialize a local test callable only | 68814 | 127976534 |
| importlib-resources 6.5.2 | Read package resource using files API | 105063 | 112386655 |

The first four address earlier documented failures (resource path, data
resource types/size, ZIP compressed capacity, missing cloudpickle dependency).
Do not infer complete library support or untrusted deserialization safety.
CMA has little fuel margin; larger workloads require separate measurement.
The previous 29 successful official distribution canaries plus these six
constitute 35 distinct verified distribution examples across local builds,
not 35 newly bundled packages. SALib remains over the per-file limit;
pyDOE3 still needs scipy.stats. Native SciPy, PyWavelets, statsmodels,
PyTorch and JAX are not added by this change.

- Five contract cases passed: regular resource read and write denial,
  directory plus named input, no cross-job directory visibility, malformed
  container and digest mismatch both stopped before guest start. Three
  invalid admission combinations rejected without a guest launch.
- 26/26 prior resource/dataset integration cases and 7/7 named I/O cases
  passed on the rebuilt candidate. Existing artifact and ledger scripts
  passed; the previous full general-execution and lxscience suites were
  not rerun in their entirety in this turn.
- Numeric output identical across the two unchanged benchmark workloads,
  three repeats per build. Median fuel 309116266 -> 309127005 (+0.0035%)
  and 435582361 -> 435644413 (+0.0142%). Local elapsed ranges
  1251.1–1368.7 -> 1288.5–1353.9 ms and 1682.5–1918.3 -> 1730.3–1840.6 ms.
  Linux x86_64, AMD EPYC 9254, four visible logical CPUs, unknown clock
  and contention, Node v24.21.0, guest CPython 3.15.2/WASI, sequential
  single slot, 650M fuel, 96 MiB linear memory. This is not statistical
  or hosted performance non-inferiority.

Raw records: verification-directory.jsonl, verification-directory-regression.jsonl,
verification-directory-named-regression.jsonl. IDs are synthetic local
records; no credentials or private input data. Hosted rollout/rollback,
real transport, quota, storage lifecycle, history, resource consumption
and hosted performance still require authorized acceptance. No main merge,
deployment or L2–L10 changes.
