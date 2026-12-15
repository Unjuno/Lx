
# Qualification overlay: one previously generated writer artifact only.
import base64
import json
import sys
from pathlib import Path

WRITER_SHA = "6a85047495da2aff70902b4b8e9ea93ee073a5ff6dbdc331f61117406b50f424"
CHUNK_SHA = "df7161963a253b372a5a17c55472c17ca92001f62830bd5de3a5deb51c3b8c6e"
assert sys.platform == "wasi" and "/python315.zip/pyfive/" in pyfive.__file__
raw = base64.b64decode(
    Path("/work/writer-0.b64").read_bytes() + Path("/work/writer-1.b64").read_bytes(),
    validate=True,
)
assert len(raw) == 8819 and hashlib.sha256(raw).hexdigest() == WRITER_SHA
try:
    read_verified_netcdf4(raw)
except ValueError as exc:
    assert str(exc) == "untrusted NetCDF4 fixture"
else:
    raise AssertionError("unqualified writer bytes were already admitted")
KNOWN[WRITER_SHA] = 8819
data = read_verified_netcdf4(raw)
with pyfive.File(io.BytesIO(raw)) as f:
    a = f["a"]
    props = a._dataobjects
    props._get_chunk_params()
    tree = BTreeV1RawDataChunks(props.fh, props._chunk_address, props._chunk_dims)
    leaf = tree.all_nodes[0][0]
    start = leaf["addresses"][0]
    size = leaf["keys"][0]["chunk_size"]
    assert str(a.dtype) in ("<i4", "int32") and leaf["keys"][0]["filter_mask"] == 0
    observed = hashlib.sha256(raw[start:start + size]).hexdigest()
    assert start == 8760 and size == 23 and observed == CHUNK_SHA
try:
    read_verified_netcdf4(raw[:-1] + bytes([raw[-1] ^ 1]))
except ValueError as exc:
    assert str(exc) == "untrusted NetCDF4 fixture"
else:
    raise AssertionError("mutated writer bytes accepted")
data.update(format="NETCDF4/HDF5", variable="a", dtype="int32",
            input_bytes=len(raw), input_sha256=WRITER_SHA,
            compressed_chunk_offset=start, compressed_chunk_sha256=observed,
            original_gate_rejected=True, mutated_bytes_rejected=True)
print(json.dumps(data, sort_keys=True, separators=(",", ":")))

