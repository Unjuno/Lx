"""Reject corrupted GeoTIFF semantics even when the envelope digest is updated."""
from base64 import b64decode, b64encode
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import struct
import sys
import zlib

audit = runpy.run_path(str(Path(__file__).with_name("oracle.py")))["audit"]


def reject(candidate):
    try:
        audit(candidate)
    except (ValueError, TypeError, KeyError, struct.error, zlib.error):
        return 1
    raise AssertionError("negative control admitted")


def checks(data):
    audit(data)
    total = 0
    for index, record in enumerate(data["records"]):
        for key in ["epsg", "first_center", "maximum", "maximum_center", "pixel_sum", "sha256", "shape"]:
            altered = deepcopy(data)
            altered["records"][index][key] = None
            total += reject(altered)
        payload = b64decode(record["tiff"], validate=True)
        start, = struct.unpack_from("<I", payload, 4)
        count, = struct.unpack_from("<H", payload, start)
        entries = {struct.unpack_from("<H", payload, pos)[0]: pos
                   for pos in range(start+2, start+2+count*12, 12)}
        offsets = [0, 2, 4, start, start+2+12*count, len(payload)-1]
        for key in [256, 257, 258, 259, 262, 273, 277, 278, 279, 339]:
            offsets.append(entries[key]+8)
        for key, displacement in [(33550,7), (33922,31), (34735,30)]:
            base, = struct.unpack_from("<I", payload, entries[key]+8)
            offsets.append(base+displacement)
        for offset in offsets:
            changed = bytearray(payload)
            changed[offset] ^= 1
            altered = deepcopy(data)
            altered["records"][index].update(tiff=b64encode(changed).decode("ascii"),
                                              sha256=sha256(changed).hexdigest())
            total += reject(altered)
    return {"mutations_rejected":total}


if __name__ == "__main__":
    print(json.dumps(checks(json.load(sys.stdin)), sort_keys=True))
