"""Read the PNG without using Pillow or Matplotlib; no guest or image writes."""
import base64
import hashlib
from itertools import product
import json
from pathlib import Path
import struct
import zlib


def need(ok, what):
    if not ok:
        raise ValueError(what)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pixels(png):
    # Limited to the exact non-interlaced 104x88, RGBA8 fixture format.
    need(png[:8] == b"\x89PNG\r\n\x1a\n", "signature")
    data, ids, pos = bytearray(), [], 8
    while pos < len(png):
        length, kind = struct.unpack_from(">I4s", png, pos)
        end = pos + 8 + length
        payload = png[pos+8:end]
        crc, = struct.unpack_from(">I", png, end)
        need(zlib.crc32(kind+payload) == crc, "chunk CRC")
        ids.append(kind)
        if kind == b"IHDR":
            need(struct.unpack(">IIBBBBB", payload) == (104, 88, 8, 6, 0, 0, 0),
                 "dimensions or encoding")
        elif kind == b"IDAT":
            data.extend(payload)
        elif kind == b"IEND":
            need(length == 0, "IEND length")
        else:
            need(kind in (b"tEXt", b"pHYs"), "unexpected PNG metadata")
        pos = end+4
    need(ids[0] == b"IHDR" and ids.count(b"IHDR") == 1 and
         ids[-1] == b"IEND" and ids.count(b"IEND") == 1, "PNG structure")
    width = 104*4
    size = (width+1)*88
    decoder = zlib.decompressobj()
    raw = decoder.decompress(data, size+1)
    need(len(raw) == size and decoder.eof and not decoder.unused_data, "PNG stream")
    previous = bytearray(width)
    output = bytearray()
    for start in range(0, len(raw), width+1):
        mode = raw[start]
        need(mode <= 4, "row predictor")
        current = bytearray(width)
        for j, v in enumerate(raw[start+1:start+width+1]):
            left = current[j-4] if j >= 4 else 0
            up = previous[j]
            corner = previous[j-4] if j >= 4 else 0
            paeth = min((left, up, corner), key=lambda t: abs(left+up-corner-t))
            predict = (0, left, up, (left+up)//2, paeth)[mode]
            current[j] = (v+predict) % 256
        output.extend(current)
        previous = current
    return bytes(output)


def expected():
    # Enumerate weighted walks instead of applying the guest array stencil.
    field = [[0]*13 for _ in range(11)]
    for path in product([(0, 0, 4), (-1, 0, 1), (1, 0, 1),
                         (0, -1, 1), (0, 1, 1)], repeat=4):
        dx, dy, times = 0, 0, 1
        for i, j, w in path:
            dx += i
            dy += j
            times *= w
        field[4+dy][5+dx] += times
        field[6+dy][7+dx] += 2*times
    palette = bytes.fromhex("f7f8fcff bdd8eeff 6eb5bdff 2a7777ff ec863fff 942320ff")
    target = bytearray()
    for row in field:
        strip = bytearray()
        for value in row:
            offset = 4*sum(value > lim for lim in (0, 9, 99, 499, 999))
            strip.extend(palette[offset:offset+4]*8)
        target.extend(strip*8)
    return sum(map(sum, field)), max(map(max, field)), bytes(target)


def verify(result, guest=True):
    if guest:
        need([result[k] for k in ("matplotlib", "pillow", "numpy")] ==
             ["3.11.2", "13.0.0", "2.5.4"], "versions")
    need(result["size"] == [104, 88], "image size")
    image = base64.b64decode(result["png_b64"], validate=True)
    need(digest(image) == result["png_sha256"], "PNG digest")
    rgba = pixels(image)
    need(digest(rgba) == result["rgba_sha256"], "RGBA digest")
    total, peak, target = expected()
    need(total == result["mass_numerator"] == 12288, "mass")
    need(peak == result["peak_numerator"], "peak")
    need(rgba == target, "pixel mismatch")
    return dict(pixels=len(rgba)//4, png_bytes=len(image), peak=peak,
                png_sha256=digest(image), rgba_sha256=digest(rgba))


if __name__ == "__main__":
    raw = Path(__file__).with_name("terminal.json").read_bytes()
    receipt = json.loads(raw)
    need(receipt["guest_calls"] == 1 and receipt["stop_observed"] is True and
         receipt["exit_code"] == 0 and receipt["termination"] is None and
         receipt["stderr"] == "" and 0 < receipt["fuel_used"] <= receipt["fuel_cap"],
         "guest status")
    need(receipt["source_sha256"] == digest(Path(__file__).with_name("render.py").read_bytes()),
         "source digest")
    stdout = receipt["stdout"].encode()
    need(receipt["stdout_sha256"] == digest(stdout) and len(stdout) < 4000,
         "stdout digest or length")
    print(json.dumps(verify(json.loads(stdout)), sort_keys=True))
