"""Offline verification: reject changed metadata or values even if rehashed."""
from base64 import b64decode, b64encode
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import struct
import sys
import zlib

verify = runpy.run_path(str(Path(__file__).with_name("oracle.py")))["verify"]


def refuse(data):
    try:
        verify(data)
    except (KeyError, ValueError, TypeError, struct.error, zlib.error):
        return 1
    raise AssertionError("alteration accepted")


def test(data):
    verify(data)
    count = 0
    for k in ("pyfive", "h5netcdf", "overflow_rejected"):
        damaged = deepcopy(data)
        del damaged[k]
        count += refuse(damaged)
    for i, record in enumerate(data["records"]):
        for k in record:
            damaged = deepcopy(data)
            del damaged["records"][i][k]
            count += refuse(damaged)
        payload = zlib.decompress(b64decode(record["file"], validate=True))
        for pos in (0, 28, 44, 257, 265, 506, 559, 581, 589, 830, 883, 905, 913, 921, 929,
                    1016, 1020, 1235, 1259, 1381, 1405, 1527, 6144, 6168, 6172, 6200,
                    6216, 6224, 8760, len(payload)-1):
            changed = bytearray(payload)
            changed[pos] ^= 1
            damaged = deepcopy(data)
            damaged["records"][i].update(file=b64encode(zlib.compress(changed, 9)).decode(),
                                         sha256=sha256(changed).hexdigest())
            count += refuse(damaged)
    return count


if __name__ == "__main__":
    print(json.dumps(dict(mutations_rejected=test(json.load(sys.stdin)))))
