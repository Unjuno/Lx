# Read, crop and recover genuine multitime, multichannel OME-TIFF in LX

The ordinary offline LX job reads a bounded, single-file OME-TIFF with genuine
tifffile 2026.12.12, crops the same half-open ROI in all time/channel planes,
reports per-plane intensity sums and first-to-last deltas, then writes a
fresh lossless DEFLATE OME-TIFF and reopens it. This extends the existing
[single-band GeoTIFF workflow](../geotiff-deflate/README.md) to a different
research format: time, channel, pixel calibration and storage-order metadata
are essential. The fixture is synthetic; no biological sample is used.
This is not a claim of compatibility with all OME-TIFF, microscopy software,
GeoTIFF, Bio-Formats, or image codecs.

## Boundaries

- Classic little-endian TIFF, unsigned 16-bit minisblack samples, top-left
  orientation, one sample per pixel and ordinary strips, uncompressed or
  DEFLATE. No BigTIFF, tiles, subimages, predictor, separate files, or external
  OME links. OME XML is bounded, one image, Z=1, `XYZCT` storage and
  `TCYX` logical axes, with 2–4 time points/channels, up to 12 planes total.
  Each axis has 2–24 pixels, bounded inputs and single-worker decoding.
- The ROI is `{"x":2,"y":1,"width":3,"height":4}`; zero-based half-open
  coordinates, with each output axis at least 2 pixels. No resampling,
  contrast change, clipping, or UInt16 conversion to signed. Channel names,
  µm pixel sizes and seconds per time point stay attached. The ROI's input
  origin is recorded as pixel indices in the result; this job does not
  assert a stage coordinate or invent a physical origin.
- The result includes a complete losslessly compressed OME-TIFF envelope,
  not a raster CSV or a regenerated substitute. The ordinary LX job
  limit is 4000 stdout bytes, which is a separate stricter bound from the
  accepted input shape. Out-of-envelope outputs are rejected, not truncated.

For the pinned synthetic 2×2×5×6 source, the resulting 2×2×4×3 ROI contains
48 exact pixels, including 0 and 65535. It preserves both channel names,
pixel sizes 0.125 and 0.25 µm, and time increment 2.5 s.
Pixel sums `[[3167,231606],[459930,696485]]` yield channel deltas
`[456763,464879]`. These are unitless intensity sums, not independent physical
measurement or instrument claims.

The independent decoder parses little-endian TIFF IFDs and decodes UInt16
strip data via Python's standard `struct` and `zlib`, and independently
checks OME XML, IFD order, exact crop and metadata. The fixture generator
also does not import tifffile or NumPy. Separate host-only trials covered
24 more stacks, 167 planes and 3,510 output pixels, and 14 refusals including
rehashed TIFF metadata or sample-type edits.

## Recorded offline result

The exact normal-wrapper guest ran once, exit 0 without a trap or stderr,
in 2.639 s and 248,051,708 of the 650,000,000 fuel ceiling. The independent
oracle checked every one of 48 recovered pixels and the normalized OME
metadata. The 1,731-byte stdout carried the complete 1,792-byte OME-TIFF.
Original [start](receipts/started.json) and [terminal](receipts/terminal.json)
are preserved; this is not a live Site run.

## Reproduce, verify, and recover

1. Reconstruct the existing `f7066270…` scientific LX stdlib, pinned metered
   WASM, original loader and wrapper as documented in
   [the pandas runtime reconstruction](../pandas-utc-observation-csv/README.md).
   Clone [official tifffile v2026.12.12](https://github.com/cgohlke/tifffile/tree/dd50937018a11e07a42a8ed966932153947eb9bd)
   at commit `dd50937018a11e07a42a8ed966932153947eb9bd`.
   Run `python3 overlay.py BASE_STDLIB.zip TIFFFILE_CHECKOUT RUNTIME/python315.zip`.
   This checks all six exact Git source/notice members from the existing
   [source manifest](sources.json) and preserves all prior archive bytes.
2. `python3 fixtures.py input.tif` recreates native input bytes. The exact pinned bytes are also provided as [Base64 text](input.tif.b64) if the local zlib version writes different compression. Pack with
   `python3 pack.py job.py input.tif request.json RUNTIME/project.zip`.
   The ordinary bundle carries the TIFF in an inert Base64 `.txt` member,
   decoded in the guest; no nonstandard member-type exception is needed.
3. `python3 gate.py RUNTIME` checks the exact fixture without starting a
   guest. An explicitly approved offline fixture recreation, with Node
   v24.24.0, uses `--run --journal FRESH_PATH` at existing caps (40 MiB
   initial / 96 MiB maximum memory, 650M fuel, 4000/2000 bytes stdout/stderr).
   Never replay an unresolved start.
4. Verify and recover the exact returned TIFF bytes with no guest or
   imaging package, using the original terminal fixture:
   ```sh
   python3 -B -c 'import json; print(json.load(open("receipts/terminal.json"))["stdout"], end="")' \
     | python3 -B oracle.py input.tif request.json new-roi.ome.tif
   ```
   The output path must be new. Omitting it performs independent readback
   without writing a file. For your own inputs matching this narrow schema,
   use the same packer with entry module `job`; the fixed fixture gate
   intentionally rejects a different input hash. No live Site was changed.
