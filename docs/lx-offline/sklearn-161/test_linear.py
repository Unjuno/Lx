"""Check the offline linear job contract without starting LX."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pack_linear import encode, validate


def test(fmt):
    raw = (HERE / ("linear-" + fmt + ".json")).read_bytes()
    d = validate(raw)
    without = {k: v for k, v in d.items() if k != "weights"}
    assert validate(encode(without)) == without
    assert encode(d) == encode(dict(reversed(list(d.items()))))
    malformed = [
        dict(d, model="foo"), dict(d, format="coo"), dict(d, train=[]),
        dict(d, train=[[1, 2]] * 129), dict(d, train=[[1]*9]*8),
        dict(d, targets=[1]*8), dict(d, targets=[[True]]*8),
        dict(d, targets=[[1]]*7), dict(d, targets=[[1]]*7 + [[1, 2]]),
        dict(d, targets=[[1]*(5 if fmt == "dense" else 2)]*8),
        dict(d, queries=[[1]]), dict(d, queries=[]), dict(d, queries=[[2, 3]]*33),
        dict(d, weights=[1]*7), dict(d, weights=[0]*8), dict(d, weights=[-1]*8),
        dict(d, extra=0), dict(d, targets=[[1e20]]*8),
    ]
    cases = [encode(row) for row in malformed] + [
        raw.replace(b"{", b'{"model":"linear",', 1),
        b"x"*65537, raw.replace(b"0,", b"NaN,", 1), b"[1]",
    ]
    for case in cases:
        try:
            validate(case)
        except ValueError:
            continue
        raise AssertionError("unexpected acceptance")
    return len(cases)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O")
    print("invalid inputs rejected:", test("dense") + test("csr"))
