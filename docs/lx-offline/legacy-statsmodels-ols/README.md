# Legacy Statsmodels OLS: what actually ran

The legacy Linux test uses the original public API `statsmodels.api.OLS(y, sm.add_constant(x)).fit()` with six points from `y = 1 + 2x`. Its archived acceptance is [at legacy commit eb36f74e](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verification-engineering.jsonl#L10). The second fixed case varies only the response values, so a constant or canned regression cannot pass. The independent arithmetic uses rational centered sums and check tolerances independent of Statsmodels, SciPy and NumPy.

| Evidence | Actual environment | Result |
|---|---|---|
| HOSTA | Local CPython 3.12.16, genuine Statsmodels 0.14.5, pandas 2.2.3 | Original API, both cases, 8 exact-reference checks, max error 2.67e−15; no guest |
| WASIA–D | Public wasi-python 0.1.7 donor via Wasmtime 51; no LX Worker | 650M/96 MiB, 1.6B/192 MiB, and instrumented full/narrow imports at 6.4B/192 MiB exhausted Wasmtime fuel before producing numbers. Phase-marked runs completed NumPy, pandas, and the dependency imports, not the regression entry. |
| WASIE | Same upstream donor, true built-in native modules, Statsmodels **0.15.0**; CPython 3.15.2/Pandas 3.1.0 | Original `statsmodels.api` calls on the same rows: 8 independent checks, max error 2.67e−15, 6.473 s, exit 0 and 17,124,514,274 engine fuel units under a separate 24B/192 MiB diagnostic limit. stdout is complete; stderr contains the six expected phase marks only. |

This is an exact-version **host** check and a **different-version, standalone donor WASI** check of a limited original workflow. It is not proof of the 0.14.5 WASI package, the LX metered runtime, the LX project API, existing owner-only L1, or retained result recovery there. Wasmtime engine fuel is not a measured conversion to LX's custom meter. The compatible-looking donor has a reactor `run` export and `host` import namespace; the v71 command module has `_start` and no host namespace. Do not swap those binaries.

There is a separate source-version issue for an exact old port: [Statsmodels 0.14.6](https://github.com/statsmodels/statsmodels/releases/tag/v0.14.6) fixes pandas 3 import compatibility. For example, original [0.14.5 stattools](https://github.com/statsmodels/statsmodels/blob/1107ea567121b80f90562d6c72085eed7e882113/statsmodels/tsa/stattools.py#L395) applies the decorator with two arguments; [pandas 3.1.0](https://github.com/pandas-dev/pandas/blob/v3.1.0/pandas/util/_decorators.py#L103-L109) requires a warning class argument as well. Fixing matching native link alone does not make the old top-level namespace work under newer pandas.

## Read the saved result, without running anything

From this directory, run `python3 -IB verify_saved.py`. It reads original captured stdout from disk; checks code, fixture, result and environment pins; verifies both numeric outputs; and exercises receipt refusals in memory. It needs only the host standard library. It does not start a guest, install packages or use a network.

The source drivers used for the fixture accept the JSON fixture as their one argument. The instrumented and narrow files are retained separately; each produces its own recorded source SHA. [The official wasi-python release](https://github.com/ClayGendron/wasi-python/releases/tag/v0.1.7) supplies the separately pinned donor. A new numerical trial, if needed, must have its own attempt and limits; do not reuse a started attempt with an unknown outcome. Hosting or enabling any scientific workload is outside this local evidence.
