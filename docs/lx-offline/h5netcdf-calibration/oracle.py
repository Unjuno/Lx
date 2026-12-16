"""Independent reader of fixed libnetcdf 4.9.3 test B-trees and chunks."""
import base64
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parent
EXPECTED = [
    ("legacy-shape.nc", "f6868cfa8a9a95e0298ea143d79cae4ca510143269597b48759291e1c54cd5e2",
     23, list(range(12))),
    ("signed-synthetic.nc", "4fdd844381ca736c30c4c13e158e2ed4e6e1ed7ebf708711cf12984c0262c538",
     29, [-3, 2, 5, 7, 11, -13, 17, -19, 23, -29, 31, -37]),
]


def check(ok, label):
    if not ok:
        raise ValueError(label)


def unpack(blob, size):
    decoder = zlib.decompressobj()
    raw = decoder.decompress(blob, size + 1)
    check(len(raw) == size and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail, "stream")
    return raw


def decode(raw, size):
    # One rank-2 HDF5 i4 array per fixed fixture. Verify the actual filter
    # mask and locate the chunk from the v1 B-tree key, not by scanning zlib.
    base = 6144
    check(raw[:8] == b"\x89HDF\r\n\x1a\n" and raw[8] == 2, "HDF5 header")
    check(struct.unpack_from("<4sBBH", raw, base) == (b"TREE", 1, 0, 1), "HDF5 chunk index")
    length, mask, x, y, z, address = struct.unpack_from("<IIQQQQ", raw, base + 24)
    check((length, mask, x, y, z, address) == (size, 0, 0, 0, 0, 8760), "chunk key")
    shuffled = unpack(raw[address:address + size], 48)
    return [int.from_bytes(shuffled[i::12], "little", signed=True) for i in range(12)]


def outputs(data):
    manifest = json.loads((ROOT / "fixtures.zlib-b64.json").read_bytes())
    records, recovered = [], []
    for (name, digest, size, expected), result in zip(EXPECTED, data["records"], strict=True):
        raw = unpack(base64.b64decode(manifest[name], validate=True), 8760 + size)
        check(hashlib.sha256(raw).hexdigest() == digest, "input digest")
        flat = decode(raw, size)
        check(flat == expected, "input manual unshuffle")
        envelope = result["netcdf4_zlib_base64"]
        check(type(envelope) is str and len(envelope) <= 1400, "output cap")
        changed = unpack(base64.b64decode(envelope, validate=True), len(raw))
        check(raw[:8760] == changed[:8760], "unexpected metadata change")
        values = decode(changed, size)
        check(values == [v + v + 1 for v in flat], "calibration")
        matrix = [values[i:i+4] for i in range(0, 12, 4)]
        records.append(dict(fixture=name, input_sum=sum(flat), sum=sum(values),
                            column_sums=[sum(c) for c in zip(*matrix)], sliced=[row[1::2] for row in matrix[1:]],
                            output_sha256=hashlib.sha256(changed).hexdigest(), netcdf4_zlib_base64=envelope))
        recovered.append(changed)
    expected = dict(h5netcdf="1.8.3", pyfive="1.2.0", records=records,
                    refused=["filters", "fixture mismatch", "replacement size"])
    # Compare types too: bool, float and int are different JSON values here.
    check(json.dumps(data, sort_keys=True, allow_nan=False) == json.dumps(expected, sort_keys=True), "result differs")
    return recovered


def verify(data):
    recovered = outputs(data)
    return dict(datasets=len(recovered), signed_values=48, compressed_bytes=[23, 29],
                input_sums=[r["input_sum"] for r in data["records"]],
                calibrated_sums=[r["sum"] for r in data["records"]],
                sha256=[hashlib.sha256(raw).hexdigest() for raw in recovered], refused=3)


if __name__ == "__main__":
    print(json.dumps(verify(json.load(sys.stdin)), sort_keys=True))
