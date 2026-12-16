"""Host-only checks beyond the three archived examples."""
import json
from pathlib import Path
import random
import runpy

ROOT = Path(__file__).resolve().parent
producer = runpy.run_path(str(ROOT / "probe.py"))
ref = runpy.run_path(str(ROOT / "oracle.py"))
analyze = producer["analyze"]
verify = ref["verify"]


def check():
    rng = random.Random(146)
    total = 0
    shapes = []
    for h in [1, 2, 3, 8, 17, 64]:
        for w in [1, 2, 5, 9, 31, 64]:
            values = [[rng.randint(-32768, 32767) for _ in range(w)] for __ in range(h)]
            x, y = rng.randint(-120, 80), rng.randint(-25, 65)
            extent = (x, y, 2.**rng.randint(-5, -1), 2.**rng.randint(-6, -1))
            record = analyze(values, *extent)
            verify(record, values, extent)
            total += h*w
            shapes.append([h,w])

    rejected = 0
    for bad in [[], [[]], [[0],[0,1]], [[False]], [[None]], [[3.0]], [[32768]], [[-32769]],
                [[0]*65], [[1]]*65]:
        try:
            analyze(bad, 0, 40, 1, 1)
        except ValueError:
            rejected += 1
        else:
            raise AssertionError("invalid grid admitted")
    for bad in [(0,0,0,1), (0,0,1,-1), (180,0,1,1), (0,-90,1,1), (0,91,1,1),
                (-181,0,1,1), (0,0,1,float("inf")), (float("nan"),0,1,1)]:
        try:
            analyze([[1]], *bad)
        except ValueError:
            rejected += 1
        else:
            raise AssertionError("invalid bounds admitted")
    return dict(grids=len(shapes), pixels=total, refused_inputs=rejected)


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True))
