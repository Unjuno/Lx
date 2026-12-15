# Reproduce LX's verified NetCDF4 and VTU fixtures

Source: [Unjuno/Lx at b52837ac3af247c7bcf831ee0daf27d84870f345](https://github.com/Unjuno/Lx/tree/b52837ac3af247c7bcf831ee0daf27d84870f345), from `lx-wasi-library-expansion-offline`. Replayed from a fresh sparse Git checkout at that exact commit, clean before and after. Host Python 3.12.16, Node 24.24.0, native netCDF-C 4.9.3 and HDF5. No Sites calls.

## Prerequisites

| Archived local runtime | Files/pins |
|---|---|
| NetCDF, `$NETCDF_ARCHIVE` | `dist/server/wasi` (metered Wasm SHA-256 `03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652`, runner and shims); `fixtures/site-wasi/research-integrated.zip.gz` (`f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720`, expanded ZIP `b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1`) |
| VTU, `$VTU_ARCHIVE` | `l1-numpy-metered.wasm` (`ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f`), `python315-l1.zip` (`6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276`), and `shim-candidate` (runtime `e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3`) |

These two archives were already present in Dot Cloud. Their binaries are not obtained by checking out the fixture directories; the scripts refuse other runtime hashes. [The v39 recovery recipe](https://github.com/Unjuno/Lx/blob/b52837ac3af247c7bcf831ee0daf27d84870f345/recovery/restore-v39.sh) pins the NetCDF gzip but was not used in this replay. A public-GitHub-only fresh bootstrap for the exact VTU runtime is unverified.

## Replay

~~~sh
set -eu
test -d "$NETCDF_ARCHIVE"
test -d "$VTU_ARCHIVE"
sha=b52837ac3af247c7bcf831ee0daf27d84870f345
root="$(mktemp -d)"
repo="$root/Lx"
git clone --filter=blob:none --no-checkout --depth 1 --single-branch \
  --branch lx-wasi-library-expansion-offline https://github.com/Unjuno/Lx.git "$repo"
git -C "$repo" fetch --depth=1 --filter=blob:none --no-tags origin "$sha"
git -C "$repo" sparse-checkout init --no-cone
git -C "$repo" sparse-checkout set --no-cone \
  '/sites/l1/examples/legacy-netcdf/' '/sites/l1/offline-expansion/vtu/'
git -C "$repo" checkout --detach "$sha"
test "$(git -C "$repo" rev-parse HEAD)" = "$sha"
test -z "$(git -C "$repo" status --porcelain=v1)"

n="$repo/sites/l1/examples/legacy-netcdf"
o="$root/generated"
mkdir -p "$o/netcdf"
(cd "$n"; python3 -B -m unittest -v test_wasi_legacy_netcdf)
(cd "$n"; python3 -B regenerate_skeleton.py) > "$o/netcdf-skeleton.txt"
test "$(head -n 1 "$o/netcdf-skeleton.txt")" = \
  2a9aa382dec049b9e847364d2b40adee6688388877376599d3098245c00b4135
node "$n/verify_archived_wasi.mjs" "$NETCDF_ARCHIVE" "$o/netcdf" > "$o/netcdf-replay.json"
cmp "$n/legacy-array.nc" "$o/netcdf/legacy-array.nc"
cmp "$n/signed-array.nc" "$o/netcdf/signed-array.nc"
python3 -IB "$n/verify_netcdf.py" "$o/netcdf/legacy-array.nc" > "$o/netcdf-reference.json"
python3 -IB "$n/verify_netcdf.py" "$o/netcdf/signed-array.nc" --signed > "$o/netcdf-signed.json"
cmp "$n/independent-reference.json" "$o/netcdf-reference.json"
cmp "$n/independent-signed.json" "$o/netcdf-signed.json"

v="$o/vtu"
cp -R "$repo/sites/l1/offline-expansion/vtu" "$v"
(cd "$v"; node make_binary_fixtures.mjs . &&
  python3 -B -m unittest -v test_wasi_vtu_mesh test_wasi_vtu_binary test_wasi_vtu_binary_write)
node "$v/verify_prior_wasi.mjs" "$VTU_ARCHIVE" "$v" > "$o/vtu-ascii.json"
node "$v/verify_binary_wasi.mjs" "$VTU_ARCHIVE" "$v" > "$o/vtu-binary-read.json"
node "$v/verify_binary_write_wasi.mjs" "$VTU_ARCHIVE" "$v" > "$o/vtu-binary-write.json"
cmp "$v/binary-write-output.vtu" "$v/replayed-binary-output.vtu"
test -z "$(git -C "$repo" status --porcelain=v1)"
~~~

Compare stable receipts and stdout/artifact hashes, not spent fuel or elapsed time. A different netCDF-C release can change the `reader` version field; compare the functional fields independently and do not claim that version string matched. Exact measured checks in this replay: host 4/4 NetCDF + 11/11 VTU; four genuine archived-LX guests exit 0, every stable receipt field matches published evidence; 2/2 native netCDF-C/HDF5 readbacks byte-identical to committed JSON.

## Outputs and scope

| Replayed artifact | SHA-256 | Evidence |
|---|---|---|
| `legacy-array.nc` | `6a85047495da2aff70902b4b8e9ea93ee073a5ff6dbdc331f61117406b50f424` | 8,819 B exact, 3×4 signed int32 0–11, sum 66, 23-B physical DEFLATE level-4 chunk, shuffle and filter mask 0 |
| `signed-array.nc` | `ad4f6cfdaa0d51004b7f4889445d43c4d06d38725820c534dc319113945888e1` | 8,819 B exact, different signed values including int32 extremes, 42-B physical chunk |
| `sample-roundtrip.vtu` | `9e6f817ec361ad414bc0eac93827cd275c621a003ee3e81b54b6d04c27ab5129` | 792 B ASCII exact |
| `regenerated-legacy.vtu` | `8abb95bc728161ea985cf94bdf81b3bd261f7332a7554b9a8ecec40e4d6ae8bf` | 886 B binary-read input, old known geometry/values |
| `synthetic-two-block.vtu` | `c85598a8da817b2afbf09770196c010075abb19694ac1c823a2622c218dce14e` | 20,651 B binary-read stress input |
| `replayed-binary-output.vtu` | `c54ade957bc06e7e65cfa866362e1344698d5014b99ffc1d036a24d310ff1f57` | 1,064 B exact, independent XML/zlib coordinates, topology, fields and signed zero |
| Larger binary write | `85d2faba448c3fa2fa97644c3f0c5c08834ab074a187f1b807e8022439a98d7b` | 20,854 B output digest only, 1,024 points and 1,922 triangles |

NetCDF is a fixed `a(x=3,y=4)` int32 writer, not native Python `netCDF4`, other schemas, growing dimensions, arbitrary guest reads, or persistent file output. VTU covers bounded single-Piece triangle meshes and named scalar Float64 fields with the documented ASCII or inline little-endian Base64/zlib profile; not appended/raw binary, multi-Piece/vector/general geometry, original historical file identity, or meshio API parity. No package compatibility upgrade, hosted run, CI or deployment is implied.
