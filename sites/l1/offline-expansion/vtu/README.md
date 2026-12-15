# Offline ASCII VTU triangle exchange

Use this helper to pass one small legacy-exportable triangle mesh to a
downstream computation without rewriting its geometry or supported
fields. On Linux, export the mesh as **VTU ASCII** first (for example,
with meshio `binary=False`). The original meshio engineering fixture used
default binary VTU; that encoding, generic meshio compatibility, and
exact preservation of the old file bytes are **not** claimed.

`write_vtu(mesh)` returns bytes; `read_vtu(bytes)` returns the shape
`{points, triangles, point_data, cell_data}`. The guarantee is exact
coordinate order and finite Float64 values, triangle connectivity and
order, and the **names and values of supported scalar PointData and
CellData arrays**. A coordinate `Points/DataArray` label (its optional
`Name` attribute) is canonicalizable structural metadata and is not
preserved. XML formatting, comments, raw types of integer encodings,
and file header presentation are not part of the guarantee. Other field
types, components, extra field declarations, geometry types, binary or
compressed encodings, and malformed inputs are rejected instead of
silently becoming supported data. The code does not infer a CRS or
repair geometry.

The supported contract is one UnstructuredGrid Piece, VTK linear
triangles (type 5), up to 1,024 points and 2,048 cells, up to four scalar
Float64 point fields and four scalar Float64 cell fields, and at most
256 KiB of ASCII VTU. Those are validation bounds, not a demonstrated
maximum fuel budget. Named-artifact transport is separate from the
bytes produced by the helper.

## Reproduce offline

With these files together and an already-available pinned archived
WASI directory, run:

```sh
python3 -B -m unittest -v test_wasi_vtu_mesh.py
node verify_prior_wasi.mjs "$ARCHIVED_WASI" .
```

The verifier checks the archived WASM, stdlib, shim and 9-file inventory,
fixture source, expected stdout, and VTU SHA before importing the local
WASI harness. It fails on any differing result. No downloads, account
operation, Site calls or published runs are performed.

The actual archived CPython 3.15.2 WASI run returned 792 bytes of valid
VTU in a 1,245-byte result; the full returned VTU bytes matched the
sample byte-for-byte. The fixture has four points, two triangles,
temperature [1, 2, 3, 4] and pressure [8, 13]. It also checks the old
three points / one triangle / temperature sum 6 data and rejects five
malformed examples. A separate host DOM reader verified coordinates,
offsets, cell types, and both attribute arrays, and a second writer
produced the accepted three-point example. Measured fuel: 54,272,520.
This is archived local WASI, not a v71 or meshio library claim.

## Other exact legacy I/O pins: bounded next routes

The pins come from `recovery/linux-cpu/engineering-lock.json` or
`science-extra-lock.json`. No exact wheels below were present in the
approved local wheel cache or installed/tested as part of this task.

| Compatibility row | Exact old wheel SHA-256 | Current offline evidence and next bound |
|---|---|---|
| meshio 5.3.5 `py3-none-any`, 166,162 B | `0736c6e34ecc768f62f2cde5d8233a3529512a9399b25c68ea2ca0d5900cdc10` | Exact package absent; eager Rich dependency and its full Pygments closure are not a small stock resource ZIP. The old Pygments 2.21.0 wheel alone is 1,250,147 B; the local compiled donor has 343 Pygments members / 4,389,580 expanded bytes, not a suitable source bundle. This fixture instead covers one dependency-light writable VTU subset. |
| ImageIO 2.38.2 `py3-none-any`, 328,689 B | `d71174e7af8369a4f73525c5b1c0d2621eb2827ed3cfd7327560be02ac1b4084` | Archived donor contains ImageIO 2.38.1 and Pillow 13.0.0 metadata, not the exact ImageIO pin. A future narrowly scoped ImageIO test may use a single in-memory PNG with a separately verified compatible Pillow build. Raw wheel size does not prove stripped bundle size or runtime success. |
| tifffile 2026.12.12 `py3-none-any`, 283,049 B | `3330e1fcafb4ac7f00f0519195fde10943bd2f35615b6ef3985a79e6ddbb5fb2` | Exact package absent. A possible pure route is an uncompressed grayscale 2D TIFF with NumPy; inspect bounded source/directory packaging first. No other codecs, compression or format families inferred. |
| h5netcdf 1.8.3 `py3-none-any`, 65,286 B | `767a61acaf0a2a2a99937ecd92c496c78dd54ad207b693c57211c466a975c75b` | No exact h5netcdf or h5py in the donor. The original Linux HDF5-backed writing path cannot be restored by copying a pure wrapper: the old h5py 3.13.0 and netCDF4 1.7.2 are manylinux native wheels. A separate pure backend, if chosen, needs its own exact dependency and read/write verification. |
