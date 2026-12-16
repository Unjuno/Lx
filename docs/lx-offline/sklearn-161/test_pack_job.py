"""Host only. Validate the example input contract without running an estimator."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pack_job import encode, validate


def exercise(name):
    raw = (HERE / (name + "-job.json")).read_bytes()
    d = validate(raw)
    assert validate(encode(d)) == d
    without_weights = {k: v for k, v in d.items() if k != "weights"}
    assert validate(encode(without_weights)) == without_weights
    assert encode(d) == encode(dict(reversed(list(d.items()))))
    invalid = [
        dict(d, model="other"), dict(d, train="bad"), dict(d, train=[[0]]*129),
        dict(d, queries=[[0]*9]), dict(d, queries=[[1]]), dict(d, queries=[[1, 2]]*33),
        dict(d, queries=[[1, None]]), dict(d, queries=[[1, True]]),
        dict(d, queries=[[1, 1e150]]), dict(d, weights=[0]*6), dict(d, weights=[1]*5),
        dict(d, extra="unwanted"), dict(d, train=[[1, 2]]*6), dict(d, weights=["bad"]*6),
        dict(d, queries=[]),
    ]
    if name == "gaussian":
        invalid += [dict(d, labels=[]), dict(d, labels=[0]*6), dict(d, labels=[.5, 1]*3)]
    else:
        invalid += [dict(d, centers=[[0, 1]]*3), dict(d, centers=[]),
                    dict(d, centers=[[0], [1]])]
    malformed = [encode(i) for i in invalid] + [
        raw.replace(b'{', b'{"model":"gaussian",', 1),
        b"x"*65537, raw.replace(b'0,', b'NaN,', 1), b'[1]',
    ]
    for data in malformed:
        try:
            validate(data)
        except ValueError:
            continue
        raise AssertionError("invalid input accepted")
    return len(malformed)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O")
    print("invalid inputs rejected:", sum(exercise(name) for name in ("gaussian", "kmeans")))
