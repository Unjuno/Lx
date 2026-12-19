# Original synchronous Dask sum in a local LX WASI CI variant

The original [engineering smoke](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L114-L118)
uses Dask 2025.5.1 and an int64 `dask.array.arange(100_000, chunks=8_192)`
followed by `sum().compute(scheduler="synchronous")`. The independently
derived answer is 13 chunks (the last has 1,696 entries) and 4,999,950,000.
NumPy 2.5.4 here differs from 2.2.6 on old Linux. This does not claim whole
Dask or package-version parity. The original module is unchanged.

The **scientific executable and libraries** are the same metered public
v59 WASM (`03ad477d…`) and Python ZIP (`7e70ecf1…`) restored by the
existing CI. The **host loader** starts from the exact independently
reconstructed public v68 file (`e53acaab…`); a separate Dask-only branch
adds two fixed read-only mounts for the original four verified objects.
It does not load or change the ASE CI loader or ASE inputs, and it does
not change normal Project/inline requests, the published loader or any
Site. Ordinary public v68 Project accepts only one dependency ZIP. Its
separate inline ZIP mode cannot be combined with a Project or an LXDIR.
It is not sufficient for this original dependency set.

| Original object | Bytes | Members |
| --- | ---: | ---: |
| Project ZIP | 769 | 1 |
| LXDIR001, `lx.directory/v1` | 1,953,254 | 145 |
| Dependency ZIP A | 256,838 | 84 |
| Dependency ZIP B | 256,168 | 45 |

The CPU limit remains 650 million fuel, the public WASM memory limit
remains 96 MiB. Each ZIP still has the 256 KiB/128 members/2 MiB expanded
limits, and LXDIR1 has 2 MiB/256 members/64 KiB header/1 MiB per file/12
segments/1,024 nodes. The fixed dependency metadata is accepted *only* in
the sealed original fixture; no generic package, uploaded wheel, or
new request option is introduced. Other mounts or artifacts are refused.
In the actual guest all four objects must be readable, both write-only
and read/write opens must be denied, and actual Dask runs once. The
mounted file and derived directory descriptors independently reject
mutation. A preflight uses the restored shim without starting a guest.

## One shared CI job, after the public v59 restore

Use existing official pinned wheels if available. Otherwise get only
the nine exact public PyPI files (2,917,916 bytes), without installing or
publishing them. The locked transport verifies all bytes and stops on
a missed pin; no alternate version, runtime, input, or retry.

```sh
dask=docs/lx-offline/science-ci/dask-directory
timeout 50s python3 -SIB "$dask/fetch_dask_pins.py" --fetch-fixed "$scratch/dask-wheels"
timeout 35s python3 -SIB "$dask/prepare_dask_ci.py" "$scratch/dask-wheels" "$scratch/dask-inputs"
python3 -SIB "$dask/prepare_dask_loader.py" "$scratch/dask-loader"
LX_DASK_CI_PREPARED="$scratch/dask-inputs" node --test "$dask/dask_mount.test.mjs" "$dask/test_verify_dask_fixed.mjs"
timeout 30s node "$dask/archived_dask_ci.mjs" run "$scratch/dask-inputs" "$scratch/dask-loader" "$scratch/v59" "$scratch/dask-result"
```

Two separate processes read the same new local archive record and
compare its job, attempt, runtime ID and complete stdout bytes. The
independent oracle verifies the entire record from arithmetic rather
than importing Dask. A read from a missing archive must not execute
anything. This exercise is not the old v71 recorded run, formal Sites
execution, a named output FD, a live storage transfer, or a real
retention proof. An exhausted budget or wrong output fails without
fallback.
