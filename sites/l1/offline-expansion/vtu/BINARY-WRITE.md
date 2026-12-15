# Write the verified legacy binary VTU profile

`write_vtu_binary(mesh)` emits a single VTK 0.1 UnstructuredGrid triangle
Piece in the same bounded [binary read profile](BINARY-READ.md). The
previous ASCII validator still owns the mesh contract. Output uses
LittleEndian inline Base64, an implicit UInt32 header and 32 KiB zlib
blocks. Coordinate and named scalar arrays are Float64; triangle
connectivity, cumulative offsets and type codes are Int64.

## Exact offline result

`binary-write-output.vtu` is the complete **1,064-byte** output recovered
from a real archived WASI guest, SHA-256
`c54ade957bc06e7e65cfa866362e1344698d5014b99ffc1d036a24d310ff1f57`.
It matched the independently generated host bytes. A separate XML /
zlib reader recovered the four coordinates, triangles `[0,1,2]` and
`[0,2,3]`, point temperature `[1,2,3,4]`, and cell pressure
`[8,-0.0]`, including both negative-zero signs.

In the same guest, a separate 1,024-point / 1,922-triangle mesh produced
20,854 bytes whose digest matched independently decoded host output.
Its connectivity crossed two compressed blocks. The large output was
verified by digest, not transferred as an actual binary artifact.
One real offline guest: 65,381,758 fuel and exit 0; exact evidence in
`binary-write-wasi-acceptance.json`. Neither fixture is an original
old-job output, a hosted transfer, or an exhaustive meshio API test.

## Verify and reproduce

The prior bounded binary reader and the same saved CPython WASI artifacts
as in [the reader test](BINARY-READ.md) are required for local verification.

```sh
python3 -B test_wasi_vtu_binary_write.py
node verify_binary_write_wasi.mjs "$ARCHIVE" . --verify-only
node verify_binary_write_wasi.mjs "$ARCHIVE" .
cmp binary-write-output.vtu replayed-binary-output.vtu
```

Scope is limited to 1,024 points, 2,048 triangles, four named scalar
fields per class, finite Float64 and the existing 256 KiB bounds on
both encoded and normalized output. This does not write appended data,
uncompressed binary, other endianness or cell classes, vector fields,
multiple Pieces, CRS, or arbitrary mesh metadata. The example recovers
small guest output through a checked stdout envelope; persistent named
file output and live v71 are unchanged.
