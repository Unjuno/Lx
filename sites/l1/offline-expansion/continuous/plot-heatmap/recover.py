"""Rebuild the byte-exact archived v56 Python ZIP + plot assets, never run a guest."""
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from zipfile import ZipFile
import zstandard

RECOVERY, BASE, TAIL, OUT = map(Path, sys.argv[1:])


def check(data, expected, size=None):
    if (size is not None and len(data) != size) or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("failed size or digest: " + expected)
    return data


def parts(folder, records, name, count):
    for i in range(count):
        record = records[i]
        key = f"{name}.part-{i:03}"
        if key != record["name"]:
            raise ValueError(key)
        yield check((RECOVERY / folder / key).read_bytes(), record["sha256"], record["bytes"])


m41 = json.loads(check((RECOVERY/"v41-delta.json").read_bytes(),
                 "cfa29b5aff32f4c0b914564b1032092f069ecb35a898babe2059921a7cc349d7"))
m43 = json.loads(check((RECOVERY/"v43/parts.json").read_bytes(),
                 "e7dd75a632e787b6aeb3402fdd8af55e3221ad9dac79cedf2a63302e021ee3f4"))
manifest = check((RECOVERY/"v56/source/fixtures/site-wasi/runtime-archive.json").read_bytes(),
                 "4564d0d078787e2a80160853585b7f78c8d6763ada820f70cde593a3c948b038")
pins = json.loads(manifest)
v39 = check(BASE.read_bytes(), "f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720")
delta = check(b"".join(parts("v41-parts", m41["parts"], "v41.delta", 22)),
              m41["delta_sha256"], m41["delta_bytes"])
with tarfile.open(fileobj=BytesIO(delta), mode="r:") as tar:
    member = tar.getmember("archive-suffix.bin")
    if not member.isfile() or member.size >= len(delta):
        raise ValueError("v41 suffix")
    suffix = tar.extractfile(member).read()
v41 = bytes.fromhex(m41["header_hex"])+v39[m41["baseline_start"]:m41["baseline_end"]]+suffix
check(v41, m41["final_archive_sha256"], m41["final_archive_bytes"])
d = check(gzip.decompress(v41),
          "2af060854f3ec0207c5ce3ec14aa0a0015851f69425859d0882c194dbb72eb41", 22184073)
dictionary = zstandard.ZstdCompressionDict(d, dict_type=zstandard.DICT_TYPE_RAWCONTENT)
decoder = zstandard.ZstdDecompressor(dict_data=dictionary, max_window_size=128*1024*1024).decompressobj()
head = bytearray()
py = pins["python"]
for part in parts("v43/parts", m43["python-gzip"]["parts"], "python-gzip", 14):
    head.extend(decoder.decompress(part)[:16777216-len(head)])
check(head, py["parts"][0]["sha256"], 16777216)
tail = check(TAIL.read_bytes(), py["parts"][1]["sha256"], py["parts"][1]["bytes"])
packed = check(head+tail, py["compressed_sha256"], py["compressed_bytes"])
raw = check(gzip.decompress(packed), py["zip_sha256"], py["zip_bytes"])
with ZipFile(BytesIO(raw)) as archive:
    if archive.testzip() is not None:
        raise ValueError("archive CRC failed")
    names = archive.namelist()
    print("ZIP records", len(names), "examples",
          [n for n in names if n in ("matplotlib/__init__.pyc", "PIL/__init__.pyc")])
ft = pins["fonts"]
fonts_gz = check(b"".join(parts("v43/parts", m43["fonts"]["parts"], "fonts", 7)),
                 ft["compressed_sha256"], ft["compressed_bytes"])
fonts = check(gzip.decompress(fonts_gz), ft["zip_sha256"], ft["zip_bytes"])
offset = 0
for start, length in sorted(pins["paths"].values()):
    if start != offset or length < 0:
        raise ValueError("font table")
    offset += length
if offset != len(fonts):
    raise ValueError("font sizes")
OUT.mkdir(mode=0o700)
for name, payload in [("python.zip", raw), ("fonts.raw", fonts), ("runtime-archive.json", manifest)]:
    with (OUT / name).open("xb") as file:
        file.write(payload)
    print(name, len(payload), hashlib.sha256(payload).hexdigest())
