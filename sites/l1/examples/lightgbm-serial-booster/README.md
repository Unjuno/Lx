# LightGBM 4.6.0 serial Booster in LX

This source-only example exercises the **original LightGBM Booster C API** in an archived, unmodified LX WASIp1 loader: create a dataset, set labels, create and train a Booster, predict normal scores and leaf IDs, serialize the trained model, reload it, and compare both predictions again. There is no pre-trained model or substituted learner.

## Observed results

The feature matrix and held-out queries are identical for both cases. Only the eight training labels change. An independent rational-arithmetic oracle enumerates every candidate split and minimizes residual sum of squares.

| Case | Learned feature | Gain | Threshold | Held-out scores (rounded) | Leaves | LX elapsed | Fuel charges |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: |
| Original labels | 0 | 8 | 3.5000000000000004 | 0, 0, 2, 2 | 0, 0, 1, 1 | 96.626 ms | 510,417 |
| Altered labels | 1 | 72 | 15.000000000000002 | 4, −2, 4, −2 | 0, 1, 0, 1 | 280.196 ms | 511,335 |

One fresh, terminally observed job for each case. Both passed the independent oracle and exact score/leaf comparison after in-memory model reload. These two observations are not a latency guarantee. Full model strings exceeded the archived 4,000-byte stdout budget after JSON escaping, so the driver returned the tree text and model byte count, not a persistent model file.

The fitted and scored functions are upstream LightGBM 4.6.0. The only platform adaptation is a WASIp1 single-machine network boundary that reports one machine and rejects distributed calls; it does not implement fake communication or change training math. The command fixes CPU, serial GBDT, one thread, and regression. The example does not claim the Python API, all algorithms or datasets, distributed/GPU features, or production Sites compatibility. No Linux backend or external library service is used at guest runtime. The pinned compiler package is an x86_64 Linux **build-host** tool, not a runtime requirement.

## Reproduction

Use Python 3.12+ and obtain the official [LightGBM 4.6.0 source distribution](https://pypi.org/project/lightgbm/4.6.0/#files) and [WASI SDK 34 release](https://github.com/WebAssembly/wasi-sdk/releases/tag/wasi-sdk-34). The builder pins the archives, every compiled source, compiler, linker, exception runtime, the 32 observed object hashes, and the linked image. Its verify-only mode was run against the real inputs, with the 32 compile commands and final link compared exactly to the observed build. The new clean wrapper was not used to repeat the experiment.

```sh
python3 -B booster_oracle.py | cmp - booster-oracle.json
python3 -B build_booster_release.py lightgbm-4.6.0.tar.gz wasi-sdk-34.0-x86_64-linux.tar.gz
# Explicitly create a fresh local artifact; this does not run any guest:
python3 -B build_booster_release.py lightgbm-4.6.0.tar.gz wasi-sdk-34.0-x86_64-linux.tar.gz --build-once booster-build
```

The linked file is beneath the output folder at `object-v2/booster-relink-20261216T0107Z/booster.wasm`. For metering and the admission check, supply the unchanged archived LX profile (pinned in the scripts) with its original meter, WABT binaries, WASI shim, and Python ZIP. The ZIP is a loader dependency; the guest is a C++ program, not a Python import. Neither the archive nor any compiled binary is included in this change.

```sh
python3 -B meter_booster_archived_lx.py "$LX_ARCHIVE" booster-build/object-v2/booster-relink-20261216T0107Z/booster.wasm booster-meter
node run_booster.mjs preflight "$LX_ARCHIVE" booster-meter/booster.stripped.wasm booster-meter/booster.metered.wasm booster-metered-manifest.json booster-oracle.json . /dev/null
```

Admission checks the unchanged import/export policy, the byte-identical fixture and oracle inputs, 1,536-page limit (96 MiB), and the metered artifact. All 26,043 original function entries and 8,047 loop sites were audited for charges. Fourteen WASI preview 1 function imports, no sockets or threads. The archived loader denies write access except stdout/stderr and remains unchanged.

Only after admission and explicit local execution authorization, invoke the same runner with `run-once` instead of `preflight`, a fresh output directory instead of `/dev/null`, and case index `0` or `1` as the final argument. Use 25,000,000 fuel charges per case from the manifest. Check the first terminal result before launching the second. Do not replay an attempt without a known outcome. This change does not deploy to Sites or merge the offline expansion branch.
