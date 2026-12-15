# Recover the historical compressed NetCDF4 grid

A genuine NetCDF4/HDF5 fixture with the
[old Linux dataset schema](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L77-L86)
was generated independently through Unidata libnetcdf 4.9.3. The old run
logged metrics only, not its original `/tmp/data.nc` bytes. This is a
real regenerated NetCDF4 file, not the old binary and not a CSV,
NetCDF3 or other alternative encoding.

Real local CPython 3.15.2 WASI recovered the signed Int32 variable
`a`, dimensions `x,y`, shape `3×4`, and all twelve values:

```text
0  1  2  3
4  5  6  7
8  9 10 11
```

Sum: **66**. The HDF5 chunk declares shuffle followed by DEFLATE at
level 4 and its filter mask is 0. The 23-byte actual zlib stream expands
to 48 bytes, and manual unshuffle gives the same array as the reader.
An independent native NetCDF-C/HDF5 read confirmed this. A separately
generated signed grid summed to -5, and uncompressed and truncated
inputs were refused. One archived WASI guest: 114,478,672 fuel,
471 output bytes, exit 0, no stderr. See `wasi-acceptance.json`.

## Offline reproducibility

1. Set `ARCHIVE` to the existing saved WASI artifact root used by the
   other offline examples. Set `PYFIVE` to a checkout of the official
   [Pyfive v0.4.0 commit f693c130](https://github.com/NCAS-CMS/pyfive/tree/f693c130712371094f5bf92ec62bc9363f2c074c).
2. In a fresh writable copy of this directory, run the following. The
   Pyfive source blobs and its license are pinned and the library
   sources are unchanged; the overlay is for this local trial only.

```sh
python3 -B restore_fixtures.py .
PYTHONPATH="$PYFIVE" python3 -B test_wasi_netcdf4_grid.py
python3 -B prepare_netcdf_stdlib.py "$ARCHIVE/python315-l1.zip" "$PYFIVE" test-netcdf-stdlib.zip > projection.actual.json
cmp projection.json projection.actual.json
node verify_prior_wasi.mjs "$ARCHIVE" . --verify-only
node verify_prior_wasi.mjs "$ARCHIVE" .
```

The zlib/Base64 fixture bundle is only repository storage. Restore
writes the exact hash-verified `.nc` files, which the guest reads
without converting their format. For a separate host-side re-creation
and oracle with `libnetcdf.so.22` available, run
`python3 -B make_native_fixture.py NEW_DIRECTORY`; it never writes over
existing fixtures. Other libnetcdf/HDF5 versions may not create the
identical file bytes even when their arrays and filters match.

The verified entry point admits only these three content-addressed
fixtures before using the HDF5 reader. This is not arbitrary NetCDF4
ingestion, a full netCDF4/h5py API, mutable storage, or a hosted v71
deployment. The checked row schema and native reader both use real
NetCDF4; no substitute-format support is claimed.
