"""Host-only comparison with unmodified netCDF-C and independent input checks."""
import json
from pathlib import Path
import random
import runpy
import tempfile

ROOT = Path(__file__).resolve().parent
lx = runpy.run_path(str(ROOT / "probe.py"))
native = runpy.run_path(str(ROOT / "native_reference.py"))
oracle = runpy.run_path(str(ROOT / "oracle.py"))
encode, readback = lx["encode"], lx["recover_grid"]


def require(value, label):
    if not value:
        raise ValueError(label)


def test_invalid():
    rejected = 0
    for rows in (None, [], [[]], [1], [[1], [1, 2]], [[1], None], [[1]]*65, [[1]*65],
                 [[True]], [[1.5]], [["1"]], [[-(2**31)-1]], [[2**31]]):
        try:
            encode(rows)
        except ValueError:
            rejected += 1
        else:
            raise AssertionError("invalid grid admitted")
    for args in (([[1]], 0, 2), ([[1]], 2, 65), ([[1]], True, 2), ([[1]], 2, 0.5),
                 ([[2**31-1, 1]], 1, 2), ([[-2**31], [-1]], 2, 1)):
        try:
            lx["coarsen"](*args)
        except ValueError:
            rejected += 1
        else:
            raise AssertionError("invalid block or overflow admitted")
    return rejected


def main():
    refs = list(native["reference"]())
    require(refs == [list(t) for t in oracle["EXPECTED"]], "native reference drift")
    rng = random.Random(600613)
    count, cells, total = 0, 0, 0
    with tempfile.TemporaryDirectory() as tmp:
        for h in (1, 2, 3, 5, 12, 31, 64):
            for w in (1, 2, 4, 7, 13, 30, 64):
                data = [rng.randrange(-(2**31), 2**31) for _ in range(h*w)]
                rows = [data[i:i+w] for i in range(0, len(data), w)]
                observed = encode(rows)
                expected = native["fresh"](h, w, data, Path(tmp))
                require(observed == expected, ("native byte mismatch", h, w))
                require(readback(observed).tolist() == rows, ("readback mismatch", h, w))
                count += 1
                cells += h*w
                total += len(expected)
    print(json.dumps(dict(native_reference_pairs=len(refs), shapes=count, cells=cells,
                          matching_file_bytes=total, invalid_rejected=test_invalid()), sort_keys=True))


if __name__ == "__main__":
    main()
