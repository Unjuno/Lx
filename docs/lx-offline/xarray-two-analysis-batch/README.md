# Batch two genuine xarray analyses in one ordinary LX job

**48.83% less fuel per analysis** in this two-analysis comparison. This is
a controlled comparison on the same three NetCDF4 files, two requests,
scientific stdlib, native WASM, ordinary LX wrapper/loader, and guest caps.
The optimization shares a single genuine package startup; neither original
analysis module is modified.

| Execution form | Guest fuel total | Fuel per analysis (mean) |
| --- | ---: | ---: |
| Standalone coordinate reconciliation + weighted aggregate | 1,161,591,129 | 580,795,564.5 |
| One ordinary batch job | 594,383,447 | 297,191,723.5 |

The one batch guest ran in 6.605 s, exit 0 with no trap or stderr. It used
594.38M of the unchanged 650M fuel ceiling, leaving 55.62M of headroom at
the 96 MiB memory limit. This measured fuel comparison is not a throughput,
wall-time, maximum batch size, or live Site performance claim.

The independent native verifiers checked all 31 selected/union cells. Each
nested result serializes to **exactly the corresponding prior standalone
stdout**, including the conflict (both measurements retained; combined null),
structural absence vs encoded missingness, all-missing weighted aggregate,
order, and integer/null/float types. The complete batch result was 1,630
bytes. Ten malformed-input or edited-output cases were also rejected on
the host. Two separate synthetic measurements are combined only within this
one disposable guest; there is no persistent Python guest or external service.

## Reproduce

Use these existing committed inputs and tools, without copying private
datasets into the public repository:

| Required local file | Committed source |
| --- | --- |
| `alignment.py` | [optimized alignment job](../xarray-align-fuel/optimized/job.py) |
| `weighted.py` | [weighted job](../xarray-weighted-netcdf-job/job.py) |
| `left.nc`, `right.nc`, `areq.json`, `oracle_alignment.py` | Decode the two `.b64` files and copy the request/oracle from [two-NetCDF alignment](../xarray-align-netcdf-job/README.md) |
| `weighted.nc`, `wreq.json`, `oracle_weighted.py` | Decode `fixture.nc.b64` and copy the request/oracle from [weighted NetCDF aggregation](../xarray-weighted-netcdf-job/README.md) |
| `standalone_alignment.json` | [optimized independent terminal](../xarray-align-fuel/optimized/receipts/terminal.json) |
| `standalone_weighted.json` | [weighted independent terminal](../xarray-weighted-netcdf-job/ordinary-receipts/terminal.json) |

The exact filenames go next to the fixture gate. Recover `RUNTIME` with the
scientific stdlib profile, unchanged loader/shim, and ordinary wrapper as
described in the weighted job, not the profiling-only loader from the
measurement folder. Then pack:

```sh
python3 pack.py batch_job.py alignment.py weighted.py left.nc right.nc areq.json weighted.nc wreq.json RUNTIME/project.zip
python3 gate.py RUNTIME
```

The default gate only admits pinned inputs, with zero guest instances.
A deliberate one-off offline fixture run uses `--run --journal FRESH_PATH`
(Node v24.24.0, native libnetcdf.so.22, 96 MiB ceiling, 650M fuel, stdout
4000 bytes/stderr 2000 bytes). Do not replay an unresolved start. Recompute
the exact published comparison with:

```sh
python3 compare.py standalone_alignment.json standalone_weighted.json receipts/terminal.json
```

For your own bounded data, make the same project with the two original request
schemas and supply entry module `batch_job` with the same offline runtime.
The fixture gate deliberately rejects unpinned custom inputs; the two
original validated shapes, units, coordinate and file restrictions are unchanged.
The wrapper produces a complete two-result record or fails the job; it does
not emit partial success. This proof does not expand the accepted formats,
remove guest limits, or update the live Site.
