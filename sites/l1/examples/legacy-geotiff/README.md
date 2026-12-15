# Fixed legacy GeoTIFF exchange

The [legacy Rasterio case](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py) used a 4×4 signed Int16 raster, EPSG:4326 and a north-up grid with upper-left corner (10,20) and 0.5° spacing. This offline LX fixture writes a real GeoTIFF in memory, opens its bytes in the guest, and emits those identical bytes for independent host verification.

- All **16 signed Int16 pixels** 0–15 were recovered in row-major order, sum **120**.
- The independently decoded CRS was **EPSG:4326** and the first center **(10.25, 19.75)**. GDAL verified the full transform and all 16 cell centers and values.
- [Actual GeoTIFF](legacy-raster.tif): **330 bytes**, SHA-256 `fd4f84fa992fefccd2f501b4bab9e62948c3563654f79b7ac1e9d41380d7bcb5`. [Independent host GDAL 3.10.3 report](gdal-verification.json).
- [Archived local LX WASI record](archived-wasi.json): one guest, exit 0, no termination error and empty stderr, **38,331,106 fuel**, 1.246 s observed here. Stdout 910 B, SHA-256 `10f7f0edb656caef13a9967a3c1a747ef385a67ffd0c57fd1ec08ca358e2cbd2`. Four host tests passed, including signed endpoints and rejection of corrupted offsets and compression tags.

**Rasterio did not run.** The WASI fixture is standard-library only; GDAL was a separate read-only host validator. This establishes the original observed raster values, CRS and transform, not byte-equivalence to Rasterio’s old file, arbitrary TIFF/GeoTIFF support or current Site behavior. The supported layout is one little-endian uncompressed strip, one band and the fixed 4×4 Int16 schema. No tile/compression/multiple-directory or general CRS support is claimed.

```sh
python3 -B -m unittest -v test_wasi_legacy_geotiff
node verify_archived_wasi.mjs "$ARCHIVED_CHECKOUT" > fresh-wasi.json
python3 -IB -c 'import json; j=json.load(open("fresh-wasi.json")); open("fresh-raster.tif","xb").write(bytes.fromhex(j["actual"]["artifact_hex"]))'
python3 -IB verify_gdal.py fresh-raster.tif fresh-wasi.json
```

The replay selects an already-present, verified old LX WASI checkout and pins loader, shim and both archive binaries before a single guest start. The validator checks the byte hash, CRS authority, pixel type and actual values without a network connection. No Sites/Codex calls, package installation, v71 or hosted qualification.
