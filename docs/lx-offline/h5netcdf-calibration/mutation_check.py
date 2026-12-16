"""Host-side regression of the saved calibration receipt, no guest run."""
import base64
import copy
import json
from pathlib import Path
import runpy
import sys
import zlib

ROOT = Path(__file__).resolve().parent
verify = runpy.run_path(str(ROOT / "oracle.py"))["verify"]


def reject(data):
    try:
        verify(data)
    except (ValueError, KeyError, TypeError, zlib.error):
        return 1
    raise AssertionError("bad result accepted")


def test(data):
    verify(data)
    count = 0
    for name in ["h5netcdf", "pyfive", "refused", "records"]:
        mutation = copy.deepcopy(data)
        del mutation[name]
        count += reject(mutation)
    for index in range(2):
        for key in data["records"][index]:
            mutation = copy.deepcopy(data)
            del mutation["records"][index][key]
            count += reject(mutation)
        key = "netcdf4_zlib_base64"
        encoded = data["records"][index][key]
        raw = zlib.decompress(base64.b64decode(encoded, validate=True))
        for offset in (0, 44, 6144, 6168, 6200, *range(8760, len(raw))):
            mutation = copy.deepcopy(data)
            changed = bytearray(raw)
            changed[offset] ^= 1
            mutation["records"][index][key] = base64.b64encode(zlib.compress(changed)).decode("ascii")
            count += reject(mutation)
    return count


if __name__ == "__main__":
    print(json.dumps({"mutations_rejected": test(json.load(sys.stdin))}))
