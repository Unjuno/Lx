# L1 reusable dependency environment (local candidate)

Latest operation-specific library evidence for the final bounded L1 candidate: [library catalog](LIBRARY-CATALOG.md).

The subsequent bounded general execution candidate (project + dataset + dependencies, binary/checkpoint output, archive and offline workflow) is documented in [GENERAL-EXECUTION.md](GENERAL-EXECUTION.md). The build/test evidence below remains for the earlier library candidate.

## Status

The canonical deployed baseline remains v68. This branch expands compatible
pure-Python library use without arbitrary pip installation or native extension
loading. No Site, stored data, job history, production job, or L2-L10 was changed.
The resource + dataset candidate has passed **local restored CPython/WASI**
acceptance. Hosted acceptance, production build parity, and a hosted performance
non-inferiority gate are still pending.

## Use an existing v68 Site: prepare a pinned environment

On a local development machine, use Python 3.10+ and the wheel tool dependency
`packaging==25.0` (see `dispatch/requirements-wheel-tools.txt`). Supply reviewed
official wheels, each with its independently verified SHA-256. These tools
read and repack data; they never install or execute the supplied wheels.

For one or more wheels without dependency resolution:

```sh
python dispatch/prepare_wheels.py --wheel WHEEL_SHA256 package-1.0-py3-none-any.whl --output dependency.zip
```

For transitive requirements from a closed wheelhouse:

```sh
python dispatch/resolve_wheels.py \
  --require 'pydot==4.0.1' \
  --wheel PYDOT_SHA256 pydot-4.0.1-py3-none-any.whl \
  --wheel PYPARSING_SHA256 pyparsing-3.2.5-py3-none-any.whl \
  --output dependency-plan
```

The planner selects the transitive closure, evaluates Requires-Python and
environment markers/extras against the actual measured CPython 3.15.2 WASI
environment, validates pins, and packs complete distributions into at most
three ZIPs. It reports the ordered dataset IDs, each wheel's upstream SHA-256,
version, dependencies, output bytes and profile in plan.json. Existing ZIP
limits (256 KiB compressed, 128 entries, 2 MiB expanded per ZIP) still apply.
The packing search is bounded; a wheel that cannot fit individually, a
conflicting version, unresolved requirement, overlapping import root, or
unsupported namespace package fails closed. One explicitly pinned version
per distribution is allowed. This is an offline closure planner, not an online
PyPI version solver. No network access inside the guest is added.

Optional `--base base.json` accepts only an operator-attested map from base
distribution to exact version, e.g. {"numpy":"2.5.4"}. Native subsets such as
SciPy and scikit-learn must not be assumed fully compatible from a version
number; the base map is a dependency declaration, not a runtime canary.
The planner does not infer all base imports; avoid accidental base shadowing.
The existing v68 profile omits typing-only files and distribution metadata.
It rejects unsupported resources rather than silently removing them.

Register the ZIPs later via the existing authorized private MCP dataset/segmented
transfer path, verifying each content ID. Select the ordered IDs with
`inputs.dependency_ids` on `runner_submit_site_wasi`. Recover a missing
acknowledgment using the original request ID, and recover the terminal result by
job ID. These commands prepare files only; they do not upload or submit jobs.

## Candidate runtime: resources and data + dependencies

The `resources` profile additionally admits a bounded list of package data
extensions (.lark, .toml, .yaml, etc.), METADATA and WHEEL. It retains license
bytes and does not reuse the original wheel RECORD. Native extensions,
installation layouts and .pth are not admitted. The candidate also accepts
the same `inputs.dependency_ids`, `inputs.fuel`, `inputs.artifact` options on
`runner_dataset_run`, retaining the read-only 256 KiB selected dataset range
and the existing ZIP limits. The original dataset call without inputs remains
valid. This uses a single /work mount with the selected dataset and pinned
ZIPs; no additional file writes, network, host shell or physical CPU slots.

Build only in a fresh, disposable restored v68 directory; the canonical
restoration path remains unchanged:

```sh
bash recovery/restore-v68.sh appgprj_00000000000000000000000000000000 ./restored-l1 local-test.chatgpt.site
bash recovery/library-compat/build-candidate.sh ./restored-l1
```

The two source overlays fail on unexpected source fragments; rebuild and
stamp the new artifact. The script does not publish or touch any existing
Site. Require the candidate's reported build, `bundle_resource_profile=resources`
and `dataset_dependencies` contract before routing resource or dataset+ZIP
jobs to it. Never deploy these overlays directly on a running Site.

## Reproduce local acceptance

```sh
(cd dispatch && python -m unittest -v test_prepare_wheels test_resolve_wheels)
(cd recovery/library-compat && python -m unittest -v test_apply_resources test_apply_dataset_dependencies)
python recovery/library-compat/prepare_canaries.py --wheel-dir ./wheels --output ./canaries --download
node --expose-gc recovery/library-compat/verify_wasi.mjs ./restored-v68 ./canaries/v68-cases.json
node --expose-gc recovery/library-compat/verify_wasi.mjs ./restored-l1 ./canaries/resources-cases.json
```

Restore the baseline separately into restored-v68 with the same dummy suffix.
The `--download` flag fetches only the pinned official URLs in wheel-lock.json;
omit it to use already-downloaded, hash-checked wheels. The harness imports the
compiled Worker researchCall with the same local Node adaptations as the
existing artifact validator, uses mock R2 and the actual pinned WebAssembly
CPython runtime and archive, checks source and dependency fingerprints, reads
the receipt, runs the guest exactly once and reads the terminal result twice.
It does not exercise hosted MCP transport/auth or hosted quotas.

## Observed local verification, 2026-12-13 UTC

- Baseline source checkout: 83289dc27d930e5f7aec0971fb7ccbf29682087b (original
  draft PR); canonical main base 8a0c9cac9a3ba1dc04c8455957f19355f18f9c0e.
- Full restore script completed, including its existing smoke, ledger,
  receipt, artifact, dashboard and transfer checks. The locally restored v68
  Worker build is 1499adc252d4a0f796f059f5b2786f78c4cd2f8b953dfde78a0db3995cc5f1f3.
  This is not the deployed L1 build: dummy dashboard suffix was used.
- Candidate Worker build 7505ea26339b6d08e5a7fda336b0473adcb8bad3d0d5b60ea9c59e58bfd731f7;
  a second build from the restored baseline matched the Worker and runtime
  file byte for byte and passed the candidate build script's regression checks.
- Both use Python ZIP SHA-256 7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3
  and WASM SHA-256 03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652.
- Local environment Linux x86_64, AMD EPYC 9254, 4 visible logical CPUs,
  unknown clock/host contention, Node v24.21.0, Python 3.12.3 (builder),
  zlib 1.3, Zstandard CLI 1.5.7; guest CPython 3.15.2, one job at a time,
  650M fuel and 96 MiB guest memory.
- 13 Python unit tests passed (11 wheel/planner + 2 source overlays).
- 23/23 baseline and 26/26 candidate local integration cases passed.
  The baseline includes a successful negative control rejecting resource ZIPs.
  Fifteen official wheel distributions executed a behavior assertion via
  the v68-compatible path: six, decorator, iniconfig, more-itertools, attrs,
  toolz, packaging, pyparsing, simpy, pydot, quantities, tomlkit,
  typing-extensions, patsy, emcee. Candidate also passed Lark 1.3.1 with its
  upstream grammar resource and importlib.metadata; the 10-library case
  used three distinct ZIPs (260051, 261748, 54422 bytes). Dataset+Patsy and
  dataset+Lark, as well as the legacy dataset route, passed.
- An initial quantities 0.16.2 test failed on the NumPy 2.5.4 ndarray.ptp
  API (upstream wheel SHA-256 bd5b1ed422770b7cd8952ccfccaf67a89024ae0ecb31b1eacbc7ff966899ab34).
  Its unchanged official replacement 0.17.0 passed both profiles. Do not
  infer compatibility of all versions from the passing version.
- Existing legacy test-dataset.mjs invoked createWasiRunner without the now
  required plotting asset arguments and failed with invalid_plot_data; it
  was not counted as a pass or modified. The new real-runtime harness verifies
  the legacy data route on both builds and the candidate's new route.
- The two original baseline numerical workloads ran 3 times per build,
  with byte-identical stdout across all repeats. Median fuel:
  linear_and_attention 309039548 -> 309116572 (+0.0249%);
  fft_root_ode 435594130 -> 435593101 (-0.0002%).
  Local guest elapsed ranges respectively 1401.5-1501.3 -> 1193.5-1316.5 ms,
  1998.6-2024.5 -> 1647.4-1688.0 ms. Sequential runs, small n, not hosted
  latency or a speedup claim. Profile resources may add import overhead
  (e.g. SimPy); use the v68 profile where metadata/resources are not needed.
- Raw synthetic local job records, source and bundle hashes, request
  fingerprints, observed stop, exit, stdout/stderr and fuel:
  verification-v68.jsonl and verification-candidate.jsonl.

This tests only the pinned versions and specific operations. It does not
establish arbitrary pip installs, full SciPy/sklearn, native ABI support,
GPU, long jobs, unbounded library count, production job retention, or hosted
performance parity. Before promotion, run authorized L1 hosted acceptance and
verify existing data/history and baseline performance; only then consider
non-destructive L7 replica acceptance.
