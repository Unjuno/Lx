# LX legacy operation crosswalk

This candidate ledger is separate from the immutable 114-distribution audit. The fixed four original Linux acceptance logs record 41 cases: 38 science or composed scientific workflows and three base isolation/expected-failure checks. The 38 v70 catalog entries are a **different set**, not a denominator or a replacement for the original 38.

- `legacy_execution_ledger.json`: original source and receipt paths/blob pins/line numbers, and reviewed evidence joins. Historic v70, local WASI, simulated storage and current L1 end-to-end are separate; missing joins are review tasks, not outages.
- `validate_legacy_ledger.py`: read-only schema/label verification. Optionally pass `--repo PATH` to independently resolve the original and reviewed main Git blobs locally (clone must already have the exact commits). This starts no guest, sends no requests, and never claims live hosting.
- Treat results with changed APIs, changed fixtures, or selected subsets separately. For a real Sites claim retain the exact serving and runtime pairing, one original request, observed successful terminal and independent oracle, same-job/attempt content digest from distinct reads, and no replay. Store actual user records privately.

Baseline main `30cf6fb154bb734a7587e5e155e3683c0fd720cc`; historical audit `6642c8e79d1040a3f85d75f7da77ebdff7ca397c`. At the pinned main snapshot above, the new SymPy candidate is workspace-only. In the integration batch, see [its saved terminal](../legacy-sympy-interval/wasi-terminal.json); that local WASI and simulated-retention result is not hosted Sites evidence.

## Evidence added after the pinned crosswalk

The fixed JSON remains a snapshot, not a current hosted coverage counter. The
following repository receipts were added afterward; no current L1
end-to-end evidence was added in this batch.

| Original case | New evidence | Still not established |
| --- | --- | --- |
| Dask synchronous sum | [Same Dask 2025.5.1 API and case](../legacy-dask-sync/README.md): real local WASI, NumPy 2.5.4, 100,000 elements, 13 chunks, sum 4,999,950,000. The original result read back after a simulated +24 h in mock storage without replay. | Deployed L1 admission, physical R2 or hosted retrieval. |
| PyWavelets db2 | [Exact upstream 1.8.0 C kernels](../legacy-db2-c-kernel/README.md) in standalone WebAssembly; 40 fixed coefficients matched the native reference. Pure-Python project transport is separate. | The original Python `pywt` package on LX, a compatible static link, or a hosted job. |
| Statsmodels OLS | [Original 0.14.5 source subset](../legacy-statsmodels-ols-exact-subset/README.md) passed eight comparisons on a separate public WASI donor through the individual OLS module. The v71 directory parser also accepted the pinned fixture in a mock. | Original top-level `statsmodels.api` on WASI, the current LX SciPy.stats closure, or formal hosted execution and retrieval. |

Later scoped receipts:

- [NetCDF4 fixed 3×4 data and format](../legacy-netcdf-grid-recovery/README.md):
  one real local WASI guest writes the exact values 0–11 as compressed Int32.
  A native reader checked all cells and an independent read on the mock R2
  path recovered the saved bytes. This is not the old `netCDF4.Dataset` API
  or a hosted job.
- [SALib 1.5.1 serial Sobol](../legacy-salib-sobol/README.md): the separate
  public WASI donor reproduced the old four indices over 2,048 evaluations
  with three documented compatibility edits. The evidence does not establish
  the deployed LX SciPy/QMC closure, hosted execution or stored-result recovery.

Use the [shared native build preflight](NATIVE-PREFLIGHT.md) before a cold
build. Do not change the pinned origin counts or hosted-evidence labels on the
basis of an import, diagnostic, alternate API, or mock-storage result.
