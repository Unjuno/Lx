#!/bin/sh
# Verify saved public evidence only. No archive, network, or guest execution.
set -eu
cd "$(CDPATH= cd -- "$(dirname -- "$0")/../../../.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
python3 -I -B - <<'PY'
from hashlib import sha256
from pathlib import Path

expected = {
    'sites/l1/examples/legacy-netcdf/legacy-array.nc': '6a85047495da2aff70902b4b8e9ea93ee073a5ff6dbdc331f61117406b50f424',
    'sites/l1/offline-expansion/continuous/geotiff-sparse-handoff/downstream-one/terminal.json': '4ae52bd29d7aa92ef021ee69ffad9274597bc16aa903c0d3185e2ed8f237e88a',
    'sites/l1/offline-expansion/continuous/geotiff-sparse-handoff/expected-result.json': 'fa63a647f2d903daf004192eb9b9198c8ad8388c4e31f0cf1869a4c2f50733bf',
    'sites/l1/offline-expansion/continuous/geotiff-sparse-handoff/native_roi.xyz': 'de2507acdfa5733bc4932e74ee27f4216a0ea3859efa8cc6eebc24f4d48effdf',
    'sites/l1/offline-expansion/continuous/geotiff-sparse-handoff/oracle_native_xyz.py': '590b0bc046c5e75c6795caa9c5df85b1c9e0427571b19bc4318278f01283bc70',
    'sites/l1/offline-expansion/continuous/profile-handoff/consumer-terminal.json': '8c39673925cee6a9fb08b418122c5df5dfd4605ab712c3ea2e5b694877b1a2ed',
    'sites/l1/offline-expansion/continuous/profile-handoff/expected-consumer.json': 'adaf3037348c85849630cdb0425c9ecb834d4b7961909b6deb398d9164685a26',
    'sites/l1/offline-expansion/continuous/profile-handoff/handoff.bin': 'de613806cde54654267cdb15b405cb43646ffa6a63abb5d83b021740742b5749',
    'sites/l1/offline-expansion/continuous/profile-handoff/oracle_handoff.py': '0163597ec85a196e13426f175bd7f828f56b16887b9ef7c4993b4968ca6bda14',
    'sites/l1/offline-expansion/netcdf4/writer-reader-handoff/reader-terminal.json': 'a632ec6ace4e8c9da18194a2c59ce0ce175687eba7111c131b209ee7e2fd5437',
    'sites/l1/offline-expansion/offline-profiles/profiles.json': 'cb9a60b4858a23bcbe9cc3e1d4cf18de3d10082ff12e58e5392730f4b1c5272b',
    'sites/l1/offline-expansion/offline-profiles/verify-profile.mjs': '6639b6b7f463b9e3fd2cc80bd857c2b5bf8894c41f457ca05ff70b3b21aa9fd0',
    'sites/l1/offline-expansion/scipy-interp/compact-linear-acceptance/fixture_axis1.py': 'de47546d92ef31467eed6dedc746165cefb7ccb6f5014531b5e5422ddcbb267f',
    'sites/l1/offline-expansion/scipy-interp/compact-linear-acceptance/guest-terminal.json': '6f13ba776051fd39e18fb4e6f719a08b616ba5b8675e402aeb4c00aa044c13e8',
    'sites/l1/offline-expansion/xlsx/analysis-handoff/read_typed_analyze.py': 'bea95d5eca258e730b13dd10ff345761adf0c34d68cac5dc7dd59fc42ec6edbe',
    'sites/l1/offline-expansion/xlsx/analysis-handoff/receipt.json': '58420d8b55398fb481837fe013c9d2e2b077bbcac966b3b9983640b30f105b05',
    'sites/l1/offline-expansion/xlsx/analysis-handoff/verify_saved_handoff.py': 'fe8bfc4fd9dc409cc38c734c83d33fcc354af1b84374b934a686f3d684765a80',
    'sites/l1/offline-expansion/xlsx/expected-workbook.xlsx.b64': 'ab571fe867bafd66fcda45d0ae01ebfd145209199d107a18481e482e4a643078',
    'sites/l1/offline-expansion/xlsx/verify_prior_wasi.mjs': '3fa29a5446557be9ef322a44baa24465d4dea2921c7af498bd9cb8885528ad1f',
    'sites/l1/offline-expansion/xlsx/wasi-acceptance-final.json': '0835ff78fdd31c4b0826bf0cae6dab24b5f8ed125e14fae9126005d39bd3f029',
}
for filename, digest in expected.items():
    if sha256(Path(filename).read_bytes()).hexdigest() != digest:
        raise SystemExit(f"Public evidence digest mismatch: {filename}")
PY

LX=sites/l1/offline-expansion
C="$LX/scipy-interp/compact-linear-acceptance"
H="$LX/continuous/profile-handoff"
P="$LX/offline-profiles"

node "$P/verify-profile.mjs" verify-handoff compact-interp-axis1-to-sparse-trapezoid \
  "$H/handoff.bin" "$C/guest-terminal.json" "$H/consumer-terminal.json"

python3 -I "$H/oracle_handoff.py" "$C" "$tmp"
cmp "$tmp/handoff.bin" "$H/handoff.bin"
cmp "$tmp/expected-consumer.json" "$H/expected-consumer.json"
python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["total_areas"])' \
  "$tmp/expected-consumer.json"  # [44.0, -72.0]

LX=sites/l1/offline-expansion
N="$LX/netcdf4/writer-reader-handoff"
D="sites/l1/examples/legacy-netcdf"
python3 -I -B "$LX/xlsx/analysis-handoff/verify_saved_handoff.py"

python3 -I -B - "$D/legacy-array.nc" "$N/reader-terminal.json" <<'PY'
from hashlib import sha256
import json, struct, sys, zlib
from pathlib import Path

raw, receipt = (Path(p).read_bytes() for p in sys.argv[1:])
file_sha = "6a85047495da2aff70902b4b8e9ea93ee073a5ff6dbdc331f61117406b50f424"
assert (len(raw), sha256(raw).hexdigest()) == (8819, file_sha)
assert raw.startswith(b"\x89HDF\r\n\x1a\n\x02")
assert sha256(receipt).hexdigest() == "a632ec6ace4e8c9da18194a2c59ce0ce175687eba7111c131b209ee7e2fd5437"
saved = json.loads(receipt)
m = saved["compression_metadata"]
assert saved["verified"] and saved["transfer"]["file_sha256"] == file_sha
assert (m["dims"], m["shape"], m["dtype"], m["level"], m["shuffle"]) == (["x", "y"], [3, 4], "int32", 4, True)
assert m["chunk"] == {"compressed_bytes": 23, "expanded_bytes": 48, "filter_mask": 0}
chunk = raw[8760:8783]
assert sha256(chunk).hexdigest() == m["compressed_chunk_sha256"]
decoder = zlib.decompressobj()
lanes = decoder.decompress(chunk, 49)
assert len(lanes) == 48 and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
values = struct.unpack("<12i", bytes(b for i in range(12) for b in lanes[i::12]))
assert values == tuple(range(12)) and [list(values[i:i+4]) for i in (0, 4, 8)] == m["data"]
assert sum(values) == m["sum"] == 66
print(f"NetCDF4: {m['shape']} {m['dtype']}; values={values}; sum={sum(values)}")
PY

G=sites/l1/offline-expansion/continuous/geotiff-sparse-handoff
python3 -I -B "$G/oracle_native_xyz.py" "$G/native_roi.xyz" > "$tmp/geotiff.json"
  cmp "$tmp/geotiff.json" "$G/expected-result.json"
  python3 -I -c 'import hashlib,json,sys; from pathlib import Path; b=Path(sys.argv[1]).read_bytes(); r=Path(sys.argv[2]).read_bytes(); assert hashlib.sha256(r).hexdigest()=="4ae52bd29d7aa92ef021ee69ffad9274597bc16aa903c0d3185e2ed8f237e88a"; assert json.loads(r)["stdout"].encode()==b' "$tmp/geotiff.json" "$G/downstream-one/terminal.json"

printf '%s\n' 'PASS: four saved workflows verified; no guest execution.'
