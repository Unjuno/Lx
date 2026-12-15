"""Read-only cross-check of the recorded compact and metered module pair; runs no guest."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys

COMPACT = "a5e5cf84edd1e5651af0f01369e4fc1282523367dfefd745e029771fe56d3e5c"
METERED = "9014215437871724f946421266839b674ef2c598a4d0876b504cdedd728bb981"


def u32(f):
    n = 0
    for shift in range(0, 35, 7):
        b = f.read(1)[0]
        n |= (b & 127) << shift
        if b < 128 and n < (1<<32):
            return n
    raise ValueError("invalid ULEB32")


def encode(n):
    out = bytearray()
    while n >= 128:
        out.append(128 + n % 128)
        n //= 128
    out.append(n)
    return bytes(out)


def sections(path, expected):
    raw = path.read_bytes()
    if len(raw) >= (32<<20) or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("wrong input module")
    f = BytesIO(raw)
    if f.read(8) != b"\x00asm\x01\x00\x00\x00":
        raise ValueError("header")
    result = {}
    while tag := f.read(1):
        size = u32(f)
        content = f.read(size)
        if len(content) != size or tag[0] in result:
            raise ValueError("unexpected section")
        result[tag[0]] = content
    return result


def verify(directory):
    before = sections(directory / "compact.wasm", COMPACT)
    after = sections(directory / "metered.wasm", METERED)
    if set(before) != set(after) or {i for i in before if before[i]!=after[i]}!={3,6,7,10}:
        raise ValueError("non-meter sections changed")
    n = u32(BytesIO(before[3]))
    imports = u32(BytesIO(before[2]))
    if (n, imports, u32(BytesIO(after[3]))) != (36694,42,36695):
        raise ValueError("function counts")
    debit = b"\x10" + encode(n + imports)
    a,b = BytesIO(before[10]), BytesIO(after[10])
    if (u32(a),u32(b)) != (n,n+1):
        raise ValueError("code counts")
    calls = 0
    for _ in range(n):
        x,y = a.read(u32(a)), b.read(u32(b))
        f = BytesIO(x)
        for _ in range(u32(f)):
            u32(f)
            f.read(1)  # one-byte local types in this pinned pair
        off = f.tell()
        if debit in x or y[off:off+len(debit)]!=debit or y.replace(debit,b"")!=x:
            raise ValueError("debit collision, missing entry or body mismatch")
        calls += y.count(debit)
    helper = b.read(u32(b))
    if a.read(1) or b.read(1) or not helper or calls != n+73247:
        raise ValueError("meter tally")
    return dict(function_bodies_restored=n, first_debits=n, all_debits=calls,
                other_debits=calls-n, stable_sections=sorted(set(before)-{3,6,7,10}))


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1]))))
