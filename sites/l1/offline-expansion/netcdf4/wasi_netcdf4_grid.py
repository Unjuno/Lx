"""Recover one verified historical NetCDF4/i4/grid layout in offline WASI.

Pyfive v0.4.0 is unchanged. The qualified fixtures are content-pinned before
any HDF5 interpretation, not a parser service for untrusted arbitrary files.
"""
import hashlib
import io
import struct
import zlib

import pyfive
from pyfive.btree import BTreeV1RawDataChunks

KNOWN = {
    "f6868cfa8a9a95e0298ea143d79cae4ca510143269597b48759291e1c54cd5e2": 8783,
    "4fdd844381ca736c30c4c13e158e2ed4e6e1ed7ebf708711cf12984c0262c538": 8789,
    "64357b36b322c8abb21b32639a7fc085c1e14681180a2658bd156a4b1aa3a6d7": 6192,
}
HDF5 = b"\x89HDF\r\n\x1a\n"
SHAPE = (3, 4)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def _check_single_chunk(raw, a):
    # Verify filters actually ran on a present chunk, not just that the
    # dataset declared them in its creation properties.
    props = a._dataobjects
    props._get_chunk_params()
    idx = BTreeV1RawDataChunks(props.fh, props._chunk_address, props._chunk_dims)
    require(set(idx.all_nodes) == {0} and len(idx.all_nodes[0]) == 1, "unexpected chunk index")
    leaf = idx.all_nodes[0][0]
    require(len(leaf["keys"]) == len(leaf["addresses"]) == 1, "expected a single chunk")
    key, address = leaf["keys"][0], leaf["addresses"][0]
    size = key["chunk_size"]
    require(key["chunk_offset"] == (0, 0, 0) and key["filter_mask"] == 0
            and 0 < size <= 128 and 0 <= address <= len(raw)-size, "unexpected raw chunk")
    comp = raw[address:address+size]
    decoder = zlib.decompressobj()
    shuffled = decoder.decompress(comp, 49)
    require(len(shuffled) == 48 and decoder.eof and not decoder.unused_data
            and not decoder.unconsumed_tail, "invalid 48-byte DEFLATE chunk")
    normal = bytearray(48)
    for lane in range(4):
        normal[lane::4] = shuffled[lane*12:(lane+1)*12]
    return struct.unpack("<12i", normal), {"compressed_bytes":size,"filter_mask":0,"expanded_bytes":48}


def read_verified_netcdf4(raw):
    if (type(raw) is not bytes or len(raw) not in KNOWN.values()
            or KNOWN.get(hashlib.sha256(raw).hexdigest()) != len(raw)):
        raise ValueError("untrusted NetCDF4 fixture")
    require(raw[:8] == HDF5 and raw[8] == 2, "legacy NetCDF4 superblock")
    with pyfive.File(io.BytesIO(raw)) as f:
        require("_NCProperties" in f.attrs and set(f) == {"x", "y", "a"}, "legacy NetCDF4 root")
        a = f["a"]
        require(a.shape == SHAPE and a.dtype == "<i4", "legacy signed i4 grid")
        require(len(a.dims) == 2 and all(len(d) == 1 for d in a.dims), "dimension attachments")
        dims = [d[0].name for d in a.dims]
        require(dims == ["/x", "/y"] and f["x"].shape == (3,) and f["y"].shape == (4,), "dimension identity")
        pipeline = a._dataobjects.filter_pipeline
        require(a.chunks == SHAPE and a.compression == "gzip" and a.shuffle
                and pipeline is not None and [x["filter_id"] for x in pipeline] == [2,1],
                "required shuffle and DEFLATE filters absent")
        # v0.4.0's compression_opts assumes pipeline version 1's
        # 'client_data'. These fixtures contain version 2's field instead.
        require(pipeline[0].get("client_data_values") == (4,)
                and pipeline[1].get("client_data_values") == (4,), "required shuffle width/zlib level")
        separately_decoded, chunk = _check_single_chunk(raw, a)
        rows = a[:].tolist()
    require(tuple(value for row in rows for value in row) == separately_decoded, "raw-filter/reader data mismatch")
    return {"dims":["x","y"],"shape":[3,4],"data":rows,"sum":sum(separately_decoded),
            "zlib":True,"shuffle":True,"level":4,"chunk":chunk}
