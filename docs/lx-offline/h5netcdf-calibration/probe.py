"""Read pinned engineering-v1 grids through the actual h5netcdf.File API."""
from base64 import b64decode, b64encode
from hashlib import sha256
from io import BytesIO
import json
import struct
import sys
import zlib

if sys.platform == "wasi":
    sys.path[:0] = ["/work/project.zip", "/work/dependencies.zip"]

import h5netcdf
import numpy as np
import packaging
import pyfive
import typing_extensions

SAMPLES = {
  "legacy-shape.nc": "eNrtmM9rE0EUx99MNmFJN23U1FQR3BbBQ0toTSr1EGjZbEwxTSTJqahx292QhSaRZO0PEBQv4tWDB28ePHjvH+AfIHj0KiIIXnrxVkR3dmY22bVFepEq8yHZ3dmZ9+b73rzZhH1eKhQT8YtxLMvA+cmoztD2PLu/9PTtcrVUqGFlH9OuSCRkEiaOAZH+ZJIcD6N0dIdZxVLkiCTE2mgvi4M9mPcYO2yqyUsgkZnRsXPCWTiS9/t3H3nyE0sIef4xQohH4J9TRPGZ6cveNAAqpGVIP3avol4skTiN5SPthhcQ1CUdq0uZpfPEQCZDtfJKvQ7nSHKIFPdbWF3TK/XVaqVZ11bKOijrbuCuQZQaVFbWdG/8MhvfaNsD1f0YatdytEJRNe2O1R3Yva668dBRuz1n2LVt9G1jY8vKqJwsEEHY9T8OCvHfrFjOptnKFeyObULSrQeeAezn8NmbH9O/55ClAqQT5tCO/uM5zJ0sh7TOY1Ntuo0SDYSueDnEwzqUQvXotxViPuoxGvdyOStRz0/GzpMTxiTFCOhdfiWnPR84AlND9xL78rTj49OuU5uUG2VqGKXW6/VNu2s41iAYq1sTvGbwyA4k8St36IJMuEuWGl2v8mq9ARfYUhK5MquusCcvi/LwerRNxuxVr36raqVbsvcciCA/CGavbJFQiIJ5oqCmF/WaXtF0quA6pgpMwzEGljOU4hcGyEkIxopGlbnwZ5W/a2LKzlGKkn9dEW9/+J4YI4r4c9Zfod0Drokt+TjdOM2Kdrvfe2D1HdtdbLKDZli6t60+0ZC/Ntf1qiKfy9zIZOfaZmsxv5BZyGUWX0++OgTBqeSmVi3TX+hggfB/AwehzcfvZ3HQz7sJkUuBQCAQCAQCgUAgEAhOK42arpOXhOE3fuk/2C3NBNvh15WSSK1AIBAIBALBf8Xuvc375kbLsDa/fvryuaVigPhL0H4BKjZPBw==",
  "signed-synthetic.nc": "eNrtmE9M01Acx99765ZmFJgyHBiNhZh4gCzghsEDEdIVQcdmtnnQqKSwEpqwzWyVP4mJ3IxXj948ePTGXQ+e1OiRgxfj0cTggYNmIdjX9163VojhYtD8Ptnavr5/39/3/V639MlMZrozejpKZBkJ9jk3B1l5hN9/1by2m5/JFIiyRVhVKBToEiRKEKb1sRg9NsOsdYX3isTpEUuYl/FGivhriKgx1vhUvWeQRGfGh86JTqIDeb9196Erv3McY3d8gjEWEXjnOFV8YuCcOw1CKkrIKPHIuQq7sYSiLJZtVo2eIr8u6VBdyhCbJ4Jk2lTLThWLqIeaQ6U438zsnJ4rzuZz80VtKqsj5bYTuNMhzDrkpuZ0t/0kb19athqq8zHUqmlrmWm1bFXMasOqVdWFB7ZardmtqlWjbhkLK2ZSFaQQFUSc8buQQsefz5n2YnkpnbEqVhnFnHwQDhDPw8cv9gZ+95BbgaQjemiF/3EP00fzkOV5pG95knlYwvi86yFp5aEUyEevrNDu7SOGo66XQxIbebPjFD0RQi3GiN0VV3LCHYOEUF9reIl/he3kcNt11ifuRBlvRanVavWyVTVss+GP1ckJkTOkbQfS+JU7bEG6nSWLt69XdrZYQv18KalcmWdXcCTXRbl13V6mbTbyF77mtZnrsvscCGEvCN5fWaGhUAUjVEFBn9YLek7TmYJLhCkoG7bRMO2WFC8xkBxD/lhxuzIH8azydk1EWTtIUeyvKxLlj7udHVSReM56K7S+IzTxJe9iG2c+p92o1+6bddtyFpvuoEFu96pZpxomLg5X3ayYSCcvJ1PDy+WlsYnR5Gg6Ofa891kTAceSq1o+y36h/Qki/g3sBDafuJ8i/nFed4OXAAAAAAAAAAAAAHBcKRV0nb4kDL7xO/uHfuOD/nLwdaUE1gIAAAAAAPxXrN9rvnvz9sPere8vfyz+/LTfv/n5ivRlIYS25Z5vvwADIlh9",
  "uncompressed-control.nc": "eNrtWD1v00AYvrs4wThOGyBVACFhIiaoQkpSBEMkIsclEamDkkoghBS52FUtNQ4kbgsTbKhrxwoJ8QPYEAMs/AMmFn4EXRiQGMqd786J3Wbogqh0j3KO7+u9533e95z4dhr1pYxyUUGyDDgOGErnab3E2h/u/n7bbtQ7SP2ICkFLIhGbEoeCACT92Sy5/kjS0X02K5UjVyhBVocvyyjag3iPtc2WmrsEJLIynLomOAuOxLvNnx8C+pnbEAb2EYSQexB+5wjjM1cuB8sAoIG8DPKv8F0y8CWhUF8+0W6wC6K8pKm81Ot0nRSQyVC9Vet2wTkiDqGCS725bJjdZtvsdfVaywDqY+w4npCkE8zashGMv8vGr6y7Iw1/LM1zfL2+pNlu3/FG7sDTVjd9zRv4464ta+haqxtOUeMoA0IIYfszQCX2e6bjP7XXKnW379ogi/OBK4BCDXf20t8Pa8ikANIxNWwkT7iGleNpSPO8Wfj8hWpYhvBqoCEa56EUy8ewrpLpkxaTSqDlNYlafi0HeY83RmzbclXRdFUNumIOO5EbO6EPBkPb9SzfGUVdwSHnKYEmNhhxT31C9Z7FEclNhqPV7K6ACyxSeVxkljxxS4FI8vh+sk7G3Hj0/KCtN+5zd0Mn2Hx1g7hCGJQIg46xZHQMUzcog1uIMrAt3xo5/phKGHcgZ0HUVzjJDIM/ijjepNTtoxhl/zkjXv/2K5MmjPhjNIzQi33OiYV8hu6Lnqk/GA6eOUPfxcEmG6TA5N5yhoRD9ea8F2RFtVK8UyzPr9tri9WF4kKluPh+bu8PEDiZuKe3W/QXOppB/N/Afmx38vYyitr5Oiu0FBAQEBAQEBAQEBAQEBD4nwHZ+z05RCJHReRUNoXLKfa+fxoXBZc0Ln8BSQg2Hw=="
}
PINS = {
    "legacy-shape.nc": (8783, "f6868cfa8a9a95e0298ea143d79cae4ca510143269597b48759291e1c54cd5e2"),
    "signed-synthetic.nc": (8789, "4fdd844381ca736c30c4c13e158e2ed4e6e1ed7ebf708711cf12984c0262c538"),
    "uncompressed-control.nc": (6192, "64357b36b322c8abb21b32639a7fc085c1e14681180a2658bd156a4b1aa3a6d7"),
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read_grid(raw):
    """Original h5netcdf + Pyfive, called before and after calibration."""
    with h5netcdf.File(BytesIO(raw), "r", backend="pyfive") as fp:
        require(fp.backend == "pyfive", "wrong backend")
        require(set(fp.variables) == {"a"}, "variables")
        var = fp.variables["a"]
        require(var.compression == "gzip" and var.compression_opts == 4 and var.shuffle, "filters")
        require(var.dtype.kind == "i" and var.dtype.itemsize == 4, "not signed Int32")
        require(tuple(var.dimensions) == ("x", "y") and tuple(var.shape) == (3, 4), "dimensions")
        require({key: len(fp.dimensions[key]) for key in fp.dimensions} == {"x": 3, "y": 4}, "dimension sizes")
        values = var[:, :]
        require(np.array_equal(var[1:, 1::2], values[1:, 1::2]), "slice")
        return values


def replace_chunk(raw, values):
    """Only the last fixed-size filtered chunk of an already pinned template."""
    require(raw[6144:6152] == b"TREE\x01\x00\x01\x00", "layout")
    size, mask, x, y, z, offset = struct.unpack_from("<IIQQQQ", raw, 6168)
    require((mask, x, y, z, offset) == (0, 0, 0, 0, 8760) and offset + size == len(raw), "chunk key")
    require(values.shape == (3, 4) and values.min() >= -(2**31) and values.max() < 2**31, "range")
    words = np.ascontiguousarray(values, dtype="<i4").view(np.uint8).reshape(12, 4)
    filtered = zlib.compress(words.T.tobytes(), 4)
    require(len(filtered) == size, "replacement size")
    return raw[:offset] + filtered


def calibrate(name, raw):
    size, digest = PINS[name]
    require(len(raw) == size and sha256(raw).hexdigest() == digest, "fixture mismatch")
    original = read_grid(raw)
    calibrated = 2 * original.astype(np.int64) + 1
    recovered = replace_chunk(raw, calibrated)
    reread = read_grid(recovered)
    require(np.array_equal(calibrated, reread), "roundtrip")
    return {
        "fixture": name,
        "input_sum": int(original.sum(dtype=np.int64)),
        "sum": int(reread.sum(dtype=np.int64)),
        "column_sums": reread.sum(axis=0, dtype=np.int64).tolist(),
        "sliced": reread[1:, 1::2].tolist(),
        "output_sha256": sha256(recovered).hexdigest(),
        "netcdf4_zlib_base64": b64encode(zlib.compress(recovered, 9)).decode("ascii"),
    }


def main():
    require(all("project.zip/" in pkg.__file__ for pkg in [h5netcdf, pyfive]), "package origin")
    require(all("dependencies.zip/" in pkg.__file__ for pkg in [packaging, typing_extensions]), "dependency origin")
    require(not ({"h5py", "h5pyd", "netCDF4", "fsspec"} & sys.modules.keys()), "unexpected optional backend")
    raw = {name: zlib.decompress(b64decode(value, validate=True)) for name, value in SAMPLES.items()}
    results = [calibrate(name, raw[name]) for name in ("legacy-shape.nc", "signed-synthetic.nc")]
    refused = []
    for key, payload, expected in [
        ("uncompressed-control.nc", raw["uncompressed-control.nc"], "filters"),
        ("legacy-shape.nc", raw["legacy-shape.nc"][:-1], "fixture mismatch"),
    ]:
        try:
            calibrate(key, payload)
        except ValueError as exc:
            require(str(exc) == expected, str(exc))
            refused.append(str(exc))
        else:
            raise AssertionError("invalid input admitted")
    try:
        replace_chunk(raw["legacy-shape.nc"], np.zeros((3, 4), dtype=np.int64))
    except ValueError as exc:
        require(str(exc) == "replacement size", str(exc))
        refused.append(str(exc))
    else:
        raise AssertionError("size mismatch admitted")
    print(json.dumps(dict(h5netcdf=h5netcdf.__version__, pyfive=pyfive.__version__,
                          records=results, refused=refused), sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
