# Fixed legacy 3×4 NetCDF4 write and readback

The original [engineering NetCDF check](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L77-L86) wrote a compressed variable `a(x,y)` of signed Int32 values 0–11, dimensions 3×4, and read it back with `netCDF4.Dataset`. This candidate generates the same **fixed data and format**, not that Python API or a general writer.

- [Empty metadata](empty_metadata.b64.txt) is the payload-free 8,760-byte prefix (compressed for transport) of the independently regenerated [LX legacy-shape fixture](../h5netcdf-calibration/README.md), SHA-256 `4949b68d092af2e1e0e8c4eefa6ec36154d3e23f636b6b356378c050d75adfd0`. The guest builds all twelve values from scratch, encodes little-endian Int32, shuffles byte lanes, and compresses a 23-byte DEFLATE-4 chunk. A different extent or unexpected final digest is refused. The original transient Linux file was not retained; this is not a bitwise comparison to that file.
- [The metered WASI terminal](netcdf-r2-a.terminal.json) records one actual guest, exit 0, observed stop, 67,744,467 of 160,000,000 fuel and 631.857 ms. Standard v71 **source** project and named output handlers ran in process using an isolated **mock** R2. The same 8,783 bytes were retrieved before and after a simulated 24-hour expiry, each through 8,192- and 591-byte authenticated-API equivalents on the original job/attempt. No readback writes, dispatch, or replay. The guest's bounded writer does not call an external Linux service.
- [Independent native check](verify_native_netcdf.py) opened these exact saved bytes with Unidata netCDF-C 4.9.3 **after the guest**, checked both dimension names and sizes, signed Int32, every value, gzip/DEFLATE level 4 and shuffle. Sum = 66; SHA-256 `f6868cfa8a9a95e0298ea143d79cae4ca510143269597b48759291e1c54cd5e2`. This host verification is not a guest dependency. There was no signed-in hosted job, actual hosted storage or retention test, or change to a Site.

## Re-read only

From the repository root:

```sh
cd docs/lx-offline/legacy-netcdf-grid-recovery
node run_original_netcdf_once.mjs --verify-saved /unused /unused /unused netcdf-r2-a
```

The saved-only mode opens none of the placeholder paths. An independent local Unidata library is required for the native comparison. No guest is created. See the [start record](netcdf-r2-a.started.json) for exact source/loader/WASM and project pins.

A separately authorized local reproduction may pack in a fresh directory with `python3 -IB pack.py` and use the known pinned owner-only v71 **source** and public donor layout. Pass their paths, the verified newly packed project digest and a fresh attempt label to `run_original_netcdf_once.mjs --run`. Keep an unfinished start unresolved; do not replay it. The ordinary v71 hosted artifact and storage were not proven by this local run.
