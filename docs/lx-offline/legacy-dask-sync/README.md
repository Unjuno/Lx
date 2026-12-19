# Legacy synchronous Dask numeric sum

Port of the original [engineering case, lines 114–118](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L114-L118): Dask 2025.5.1's public `dask.array.arange`, int64 chunks of 8,192, `sum().compute(scheduler="synchronous")`. The guest result is **100,000 records, 13 partitions, and sum 4,999,950,000**. Independent integer arithmetic uses `100000*(100000-1)//2` and ceiling division for chunks.

## What was observed

- The [only WASI attempt](dask-r2-a.terminal.json) used the immutable project ZIP, actual metered CPython WASI, and the regular project/receipt handlers from the verified v71 **source**. The guest stopped with exit 0, empty stderr, 554,439,268 of 650,000,000 fuel, and elapsed 3,268.858 ms in the guest call. NumPy was **2.5.4**, not the older Linux 2.2.6; Dask was the original version 2025.5.1. This is not an unmodified entire wheel or every Dask operation.
- The object bucket was **simulated**. One claim, terminal and archive were recorded. At a simulated time after 24 hours, a different read request recovered the original attempt and matching terminal unchanged, without execution or writes. The directory object was staged by its verified digest in the mock; no hosted directory transfer, exact compiled v71 artifact match, live retention, permission/access change, or production call is claimed.
- [Package manifest](package-manifest.json): one 1,953,254 B directory (145 entries) plus two dependency ZIPs (256,838 B and 256,168 B). These fit the checked package counts and byte limits; exact legacy wheels were verified before selecting the required source, PyYAML without its Linux extension, and Dask without test/bag/dataframe/experimental array-expression subtrees. The host-only rehearsal had a first missing-`tlz` refusal and then passed after including the alias from the same official Toolz wheel, with no library source change.

## Read the saved result, not another job

From the repository root:

```sh
cd docs/lx-offline/legacy-dask-sync
node run_dask_once.mjs --verify-saved /unused /unused dask-r2-a
```

The two placeholder paths are not opened for verification. The check recomputes the recorded output and start hashes and compares the case with independent arithmetic, with zero guest starts. [The start record](dask-r2-a.started.json) and terminal are kept together.

For a separately authorized **local** reproduction, obtain the nine public wheels named in [the fixed pins](public-wheel-pins.json), put them beside the recipe, and run `python3 -IB make_candidate_r2.py` from a fresh directory. The packager refuses a byte or digest mismatch before using wheel sources. Provide the exact read-only source and public donor material expected by the harness. New local attempts require a fresh label; a start without an observed stop is unresolved, not permission to replay. This recipe does not deploy, modify the site, or authorize a production job.
