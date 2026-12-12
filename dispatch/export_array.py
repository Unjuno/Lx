"""Export one complete Lx stdout numeric-array envelope as an NPY 1.0 stream."""
import argparse
import hashlib
import hmac
import json
import math
import re
import struct
import sys
from pathlib import Path

from export_result import checked_result


SCHEMA = "lx-array-hex-v1"
TYPES = {"<f4":4, "<f8":8, "<i4":4, "<i8":8}
FIELDS = {"schema","dtype","shape","hex","sha256"}
MAX_STDOUT = 4000
MAX_RAW = 1800


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON field")
        out[key] = value
    return out


def reject_constant(name):
    raise ValueError("nonstandard JSON constant")


def array_npy(stdout):
    if not isinstance(stdout,bytes) or not 1 <= len(stdout) <= MAX_STDOUT:
        raise ValueError("stdout is absent or exceeds the array envelope limit")
    try:
        value = json.loads(stdout.decode("ascii"),object_pairs_hook=unique_object,
                           parse_constant=reject_constant)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("invalid array envelope encoding or nesting") from exc
    if type(value) is not dict or set(value) != FIELDS or value["schema"] != SCHEMA:
        raise ValueError("unexpected array envelope schema")
    dtype, shape, hex_text, digest = (value[k] for k in ("dtype","shape","hex","sha256"))
    if type(dtype) is not str or dtype not in TYPES:
        raise ValueError("unsupported array dtype")
    if type(shape) is not list or not 1 <= len(shape) <= 2 or any(
            type(dim) is not int or not 1 <= dim <= MAX_RAW//4 for dim in shape):
        raise ValueError("unsupported array shape")
    need = math.prod(shape)*TYPES[dtype]
    if need > MAX_RAW or type(hex_text) is not str or len(hex_text) != 2*need or not re.fullmatch("[0-9a-f]+",hex_text):
        raise ValueError("invalid array byte length or hex bytes")
    if type(digest) is not str or not re.fullmatch("[0-9a-f]{64}",digest):
        raise ValueError("invalid array digest")
    data = bytes.fromhex(hex_text)
    if not hmac.compare_digest(hashlib.sha256(data).hexdigest(), digest):
        raise ValueError("array digest mismatch")
    header = ("{'descr': %r, 'fortran_order': False, 'shape': %r, }"
              % (dtype,tuple(shape))).encode("ascii")
    header += b" " * (-(10+len(header)+1)%64) + b"\n"
    return b"\x93NUMPY\x01\x00" + struct.pack("<H",len(header)) + header + data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",type=Path,required=True)
    parser.add_argument("job_id")
    args = parser.parse_args(argv)
    try:
        data = array_npy(checked_result(args.db,args.job_id,"stdout"))
    except (ValueError,OSError) as exc:
        print(f"array export refused: {exc}",file=sys.stderr)
        return 2
    sys.stdout.buffer.write(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
