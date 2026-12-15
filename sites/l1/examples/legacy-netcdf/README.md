# Legacy NetCDF4 write fixture

The [original engineering test](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py) wrote compressed signed int32 variable `a` with dimensions `x=3`, `y=4` and values 0–11. This fixture emits a real, enhanced-model NetCDF4/HDF5 file with that schema. The file is not NetCDF3 or a JSON/ZIP substitute.

**Local archived LX WASI: PASS.** One metered CPython 3.15.2 guest produced two different files in memory. `legacy-array.nc` is 8,819 bytes, SHA-256 `6a85047495da2aff70902b4b8e9ea93ee073a5ff6dbdc331f61117406b50f424`. The independent netCDF-C 4.9.3 reader recovered all 12 values, sum 66, dimensions and signed int32. It found one 3×4 chunk with shuffle and DEFLATE level 4. A separate HDF5 storage inquiry found filter mask 0 and 23 actual compressed bytes. Inflating and unshuffling those bytes recovered the exact original integers. A second file with 12 deliberately different signed-varying inputs, including INT32_MIN and INT32_MAX, passed the same independent checks and used a 42-byte filtered chunk.

The guest contains a pinned and payload-free NetCDF4 metadata skeleton. It packs input, shuffles bytes, computes zlib DEFLATE, and writes the chunk and its stored size in the HDF5 v1 chunk B-tree. The host builds the skeleton only during optional regeneration and does not calculate or replace the guest output. The [HDF5 file-format specification](https://support.hdfgroup.org/documentation/hdf5/latest/_f_m_t2.html) and [Unidata filter API](https://docs.unidata.ucar.edu/netcdf-c/current/group__variables.html) describe those format and reader interfaces. Guest file bytes are returned in a bounded zlib/Base64 transport envelope; no guest filesystem or named-output claim. The 23-byte filter chunk is inside the actual NetCDF4 file and distinct from the envelope. Proof: [WASI evidence](archived-wasi.json), [independent legacy read](independent-reference.json), [independent changed-data read](independent-signed.json).

This is a bounded writer for one fixed shape, variable and chunk layout, not a port of Python `netCDF4` or HDF5. Native libnetcdf/HDF5 ran only on the independent host; no generic NetCDF read in LX, growing dimensions, other data types, arbitrary existing data, new hosted run or deployment. The reference file is reproducible without updating production.

## Recheck

From this directory with the pinned archived LX files and installed local shared netCDF-C/HDF5 libraries:

~~~sh
python3 -B -m unittest -v test_wasi_legacy_netcdf
out="$(mktemp -d)"
node verify_archived_wasi.mjs "$ARCHIVED_LX_CHECKOUT" "$out" > "$out/archived-wasi.json"
python3 -IB verify_netcdf.py "$out/legacy-array.nc"
python3 -IB verify_netcdf.py "$out/signed-array.nc" --signed
~~~

The runner verifies the archived runtime and shims, Wasm, standard-library archive and writer source hashes before starting the guest. No package download or network is needed. The historical receipt recorded 39,154,379 fuel and 1.909 seconds, exit 0 and empty stderr. The elapsed time isn't expected to be identical across runs.

Optional `python3 -B regenerate_skeleton.py` is host-only. It uses libnetcdf/HDF5 to build two disposable skeletons, removes the placeholder raw chunk bytes and clears its B-tree stored length, asserts the fixed layout and repeatability, and prints the pinned metadata digest plus the source literal. Library versions that produce a different layout are rejected, not silently accepted.
