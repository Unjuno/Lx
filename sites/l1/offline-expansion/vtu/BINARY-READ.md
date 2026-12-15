# Read a bounded legacy binary VTU in LX

Use `wasi_vtu_binary.read_vtu_binary(raw)` for one LittleEndian VTK 0.1
UnstructuredGrid Piece in the [meshio 5.3.5 default-write
profile](https://github.com/nschloe/meshio/blob/v5.3.5/src/meshio/vtu/_vtu.py#L594):
inline independently Base64-encoded UInt32 headers and zlib blocks,
with a 32,768-byte uncompressed block size. Supports linear triangles,
Float64 coordinates and named scalar point/cell Float64 arrays; connectivity
and offsets use Int32 or Int64, cell type Int32, Int64 or UInt8. Previous
ASCII reading and writing are unchanged. The decoder reuses the ASCII
reader for field, finite-number, topology and final byte-budget checks.

## Two separate inputs, not the original file

* **Legacy shape, regenerated:** the [old Linux
  qualification](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L38-L46)
  wrote points (0,0,0), (1,0,0), (0,1,0), triangle (0,1,2) and
  temperature `[1,2,3]`. It saved only the three metrics, not the
  original `/tmp/mesh.vtu`. The regenerated 886-byte binary fixture
  produces all the same coordinates, connectivity, and field values.
* **Synthetic stress:** separate 20,651-byte fixture of 1,024 points,
  1,922 triangles, point temperature and cell pressure, including two
  negative-zero values. Its Int64 connectivity expands across two
  blocks, 32,768 plus 13,360 bytes. The independent wire decoder and
  candidate agreed on every array value and sign bit.
* The distinct old Linux `portable-fem` job recorded a 2,446-byte
  VTU output with SHA-256
  `bbbf6de2ac73205f3638ff914a7c7255c80782912e4e1a67a258458d1bb7efa3`.
  The old artifact bytes were unavailable here; no result claims to
  have read them or to match that file's hash.

Limits: 256 KiB encoded input and final normalized ASCII, up to 1,024
points, 2,048 triangles and four scalar fields per class. These are
validation bounds, not hosted transport or fuel claims. The decoder
rejects incomplete/trailing zlib streams, excessive decompression,
inconsistent headers, unsupported XML and array shapes. Appended or
raw binary, other compressors, big endian, UInt64 headers, vector
attributes, multiple Pieces, other cell types and general meshio API
compatibility are outside this profile.

## Reproduce offline

With the previously saved CPython WASI archive root as `$ARCHIVE`:

```sh
node make_binary_fixtures.mjs .
python3 -B test_wasi_vtu_binary.py
node verify_binary_wasi.mjs "$ARCHIVE" . --verify-only
node verify_binary_wasi.mjs "$ARCHIVE" .
```

Three host suites include 16 negative inputs. One real local WASI guest
used 67,579,962 fuel, returned the complete legacy arrays and the exact
canonical stress mesh digest, and rejected malformed Base64. See
`binary-wasi-acceptance.json`. It was not a v71 or Sites test.
