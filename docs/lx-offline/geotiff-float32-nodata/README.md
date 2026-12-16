# Coarsen a Float32 GeoTIFF without turning missing data into zero

The ordinary offline LX job uses genuine tifffile 2026.12.12 with existing
NumPy to read a compressed GeoTIFF, compute arithmetic means of valid pixels
in each 2×2 block, and write a fresh lossless DEFLATE Float32 GeoTIFF. It
reopens the actual output and checks the native bits and coordinates. This
extends the earlier [integer GeoTIFF workflow](../geotiff-deflate/README.md)
to floating‑point science and explicit missing data; it does not substitute
a PNG, data table, or rebuilt approximation for the returned TIFF.

## Semantics

- One Classic little-endian, north-up, PixelIsArea, EPSG:4326 band; ordinary
  DEFLATE strips, Float32 and no transform matrix, tiles, rotations, or
  predictor. Even source dimensions up to 24×24 within geographic bounds,
  with source NoData `-9999`. Values are finite, bounded to ±2²⁵, and on a
  multiple-of-1/1024 grid. That narrow domain permits exact Float64 summation
  of up to four values before rounding the mean to Float32.
- Inspect inputs before calculating. In each block, only present observations
  contribute and the JSON report stores the support count. All-missing means
  JSON `null` and canonical Float32 qNaN (`0x7fc00000`) in the TIFF, with
  `GDAL_NODATA=nan`. A numeric zero remains zero. A measured mean that
  happens to equal the *input* sentinel −9999 is a valid number in the output.
- The western and northern outer edges do not move, both pixel pitches
  double, and all four geographic bounds remain exact. The operation is
  arithmetic per block, not latitude-weighted, remapped, interpolated, or
  gap-filled. Outputs exceeding the ordinary 4000-byte stdout bound fail
  rather than being truncated.

The independent fixture generator uses GDAL, not tifffile. The 6×8 input
has 29 present observations; the 3×4 output contains two all-missing blocks,
two actual numeric zeros, one valid mean of −9999, the 16,777,217 midpoint
rounded to the even Float32 value 16,777,216, and the correctly rounded 5/3.
The independent oracle parses the exact binary TIFF tags/DEFLATE strips,
uses exact rational arithmetic and explicit nearest Float32 selection, and
checks every bit and support count. A separate GDAL CLI readback checked
all 12 returned values and cell centers, CRS, pixel-area semantics and
Float32-native NaN. Host-only tests cover another 20 grids
(1,252 input / 313 output pixels) and 11 refusals, including mutated outputs
with recomputed hashes.

## Recorded offline result

One exact normal-wrapper guest completed in 2.991 s, using 237,884,048
of the 650,000,000 fuel ceiling, with exit 0, empty stderr and no trap.
All target bits and spatial tags passed the independent oracle. The original
[start](receipts/started.json) and [terminal](receipts/terminal.json) carry
the 958-byte stdout, which exactly matches the host bytes and restores
the full 409-byte TIFF. Without another guest, that restored file was read
by GDAL and matched [the independent same-job record](gdal-guest.json).
The TIFF/IEEE oracle [record](guest-oracle-readback.json) is also included.

## Reproduce and recover

1. Reuse the pinned scientific stdlib from the
   [genuine OME-TIFF job](../ome-tiff-roi/README.md), SHA `d8f28eec…`,
   with unchanged metered WASM, loader, shim and ordinary project wrapper.
   No dependency ZIP is mounted. The live Site has not been changed.
2. Recreate the independent source fixture with
   `python3 fixtures.py input.tif` and GDAL CLI, or use `base64 -d input.tif.b64 > input.tif`
   for exact previously admitted bytes. Package with
   `python3 pack.py job.py input.tif RUNTIME/project.zip`. The normal
   bundle contains inert Base64 text; the guest decodes original TIFF bytes.
3. `python3 gate.py RUNTIME` validates pins with zero guests. A deliberate
   offline fixture reproduction after known terminal requires Node v24.24.0
   and `--run --journal FRESH_PATH` under unchanged 96 MiB memory, 650M fuel,
   and 4000/2000 stdout/stderr caps. Never replay an unresolved start.
4. Recover the exact guest output with no guest/library import:
   ```sh
   python3 -B -c 'import json; print(json.load(open("receipts/terminal.json"))["stdout"], end="")' \
     | python3 -B oracle.py input.tif coarsened.tif
   ```
   Use a new output name. Omit it to verify without writing. With GDAL
   installed, you can additionally run
   `python3 -B gdal_readback.py coarsened.tif < host-report.json`
   against the equivalent pinned host result.
5. To use your own valid bounded source, pack it the same way with entry
   module `job`. The fixed-fixture gate deliberately rejects changed bytes.
   This is not arbitrary GeoTIFF, general raster resampling, or native
   Rasterio API compatibility.
