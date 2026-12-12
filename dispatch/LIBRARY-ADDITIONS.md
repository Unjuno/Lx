# L1 library additions

The [machine-readable list](l1-added-libraries.json) gives agents dependency IDs and verified scope for this L1 build. It is supplementary to live `runner_capabilities`, not proof of another build or site.

## SciPy 1.18.1: opt-in one-dimensional binned statistics (2026-12-13 JST)

[Official implementation](https://github.com/scipy/scipy/blob/v1.18.1/scipy/stats/_binned_statistic.py) packaged unchanged under a separate name, with the upstream SciPy license. This adds one usable function, not the `scipy.stats` package. No L1 runtime replacement; no other Lx site changed.

- Verified L1 WASI build: `a8db995fed08c4f0b9e81fa763e44b929080354c929ce404053160c78712caaf`.
- Dependency ZIP: 8945 bytes; SHA-256 / dependency ID `8bef14a04167b3d4ac2521334dfa505d07ccc32275c5c58337a83c667f4346a2`.
- Upstream source SHA-256: `52d2b449707ad0dd590e50b795c845d9e94fddbf95214aaa2af6064c10246433`. License SHA-256: `221e59f5e910fd7f94e44f0dac77436a11338c285c6346232e4a850a50da0e94`.
- ZIP entries in order: original source as `lx_binned_statistic/__init__.py`, then upstream `LICENSE.txt` as `lx_binned_statistic/LICENSE.scipy.txt`. UTF-8, ZIP_DEFLATED level 9, entry timestamp `1980-01-01 00:00:00`. SHA is a content pin, not a signature.

Pass the dependency ID in `runner_submit_site_wasi` using `inputs.dependency_ids`, then:

```python
from lx_binned_statistic import binned_statistic
result = binned_statistic([0, .25, 2.5, 3], [2, 4, 8, 10],
                          statistic="mean", bins=[0, 1, 2, 3])
```

The L1 fixture checked count `[2,0,2]`, sum `[6,0,18]`, mean `[3,NaN,9]`, bin numbers `[1,1,3,3]`. Empty bins and the rightmost endpoint were included. Results matched independent arithmetic and the cloud reference SciPy 1.17.0. L1 completed the job in 282,002,552 fuel, with no truncated output. Import initialization is substantial; do not assume room for arbitrary additional work in the same job.

Only one-dimensional count, sum, and mean were verified. Other statistics, multidimensional APIs, the complete `scipy.stats` namespace, and replica access to this ZIP are not established.

## Existing joblib: serial mode verified (2026-12-13 JST)

The regular L1 capability manifest did not list joblib, but the pinned L1 build already contained joblib 1.6.0. A real import and an ordered `Parallel(n_jobs=1)` calculation returned `[0,1,4,9]` with `JOBLIB_MULTIPROCESSING=0` set before import. This documents existing support; no new archive was installed for joblib. Threads, multiple processes, pickle and memory mapping were not tested or enabled by this check.

## PyYAML 6.0.4: opt-in YAML experiment configuration (2026-12-13 JST)

Built from [PyYAML's official tag commit](https://github.com/yaml/pyyaml/commit/575f0e87bcc3b95f4df8da4aaddb0bef4e4553fc). Original pure-Python files from `lib/yaml/` were packaged as `yaml/*.py` with the upstream LICENSE copied unchanged to `yaml/LICENSE.txt`. All 18 files were checked against their Git blob identifiers; deflate level 9 and normalized ZIP timestamps as above. No binary extensions were included.

- Dependency ZIP: 41573 bytes, ID / SHA-256 `065b31f574db09ef51b2ba3ea5fe27d83cbc75923aaf94050f0de4f7b5e66915`.
- Pass this ID in `inputs.dependency_ids` with `runner_submit_site_wasi`. Use `yaml.safe_load` and `yaml.safe_dump` for data-only configuration.
- Fixed L1 test parsed nested configuration with list, boolean and numeric settings, serialized and parsed back the same values, and rejected an unknown tag. The receiver identified PyYAML 6.0.4 with LibYAML disabled. Fuel: 94,696,904. This is not a general untrusted-content hardening claim.
- An early candidate with an extensionless license filename was rejected by the dependency ZIP policy before user code ran. The verified ZIP uses the supported text filename and preserves the full license.

## Munkres 1.1.4: opt-in minimum-cost assignment (2026-12-13 JST)

The [author's tagged release](https://github.com/bmc/munkres/tree/ac8af9e3b6093e4be8e3935829bc7d7fc45a84d2) was used, not another package-index release. Packaged the unchanged single Python module with the original copyright/license notice and the complete Apache-2.0 license. No runtime replacement.

- Dependency ZIP: 31682 bytes; ID/SHA-256 `a05654febe0e36b7c231763b4354c7d4d3a7369af71819616152f8c07a30878d`. Source SHA-256 `5653f10006d833bbe29f298bd673bf5b32a4eef0b179df5ae28f97a2d21ca551`.
- Use the ID in `inputs.dependency_ids`; `from munkres import Munkres` then `Munkres().compute(cost_matrix)`.
- In L1 the 3-by-4 matrix `[[9,2,7,8],[6,4,3,7],[5,8,1,8]]` gave `[(0,1),(1,0),(2,2)]`, total 9. A separate brute-force enumeration of the 24 possible column choices gave the same minimum. No claim of performance at scale or parity with SciPy's whole optimization package.

## Patsy scope check

[Patsy 1.0.2 is already recorded as a restored pinned dependency](https://github.com/Unjuno/Lx/commit/159d3e21160a17c20c44940e234596c06c24ed5f). Do not count it as newly added. The official 1.0.3 is a separate optional upgrade; it has not been added or verified on L1.
