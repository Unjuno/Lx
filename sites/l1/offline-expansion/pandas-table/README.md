# Legacy Pandas table: matching labeled joins and aggregation

The same fixed table operation ran on **host Pandas 2.2.3 / NumPy 2.3.5**
and **archived LX WASI Pandas 3.1.0 / NumPy 2.5.4**. Pandas 2.2.3 is the
version pinned by the [legacy Linux lock](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/analysis-lock.json);
this is a representative legacy workload, not a claim that the host
duplicates every dependency from that lock.

The public Pandas API left-joins seven observations to the station
lookup with `validate="many_to_one"`, then groups by region with
`dropna=False` and sums with `min_count=1`. The exact result is:

| Region | Rows | Present readings | Sum |
| --- | ---: | ---: | ---: |
| north | 2 | 2 | 6 |
| south | 2 | 1 | 2 |
| west | 1 | 0 | missing |
| missing region | 2 | 2 | 12 |

Both runs preserve input order and IDs, nullable readings, unmatched
lookup labels, and a missing source key. The region index is named
`region` and has dtype `string[python]`; station and region columns
also use `string[python]`. The numeric ID is `int64`, the reading and
all three group result columns are nullable `Int64`, and the
`_merge` indicator is categorical. A duplicate lookup key is
rejected rather than multiplying rows. A missing lookup key is
rejected explicitly; this example does not rely on the independent
[Pandas null-key matching convention](https://pandas.pydata.org/pandas-docs/version/2.2.3/reference/api/pandas.DataFrame.merge.html).

Host regression: four tests, with an independent stdlib reference.
The exact guest stdout matches every joined row, group label,
missing value and dtype. One real offline guest used 286,317,688
fuel (650M cap), emitted 633 bytes, and exited zero with no stderr.
See `pandas-wasi-acceptance.json`.

## Reproduce offline

Use the [previous xarray fixture preparation](../xarray/README.md) to
recover the same pinned WASI artifact pairing and archive projection.
Set `ARCHIVE` to the saved artifact root and `PREPARED` to the
directory holding `paired-plot-assets.bin` and
`test-xarray-complete-stdlib.zip`. This reuses the tested Pandas
closure; xarray is not used by this operation.

```sh
python3 -B test_pandas_labeled_table.py  # requires host pandas 2.2.3
node verify_pandas_wasi.mjs "$ARCHIVE" "$PREPARED" . --verify-only
node verify_pandas_wasi.mjs "$ARCHIVE" "$PREPARED" .
```

This is an in-memory table workflow only. The archived import-only
`mmap` compatibility module still refuses actual memory mapping.
File IO, Arrow/Parquet, a full Linux dependency match, arbitrary
table sizes and hosted v71 were not validated.
