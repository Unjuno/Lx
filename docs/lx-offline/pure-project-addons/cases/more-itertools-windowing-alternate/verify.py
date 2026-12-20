"""Independent arithmetic verification of saved stdout; never import the guest library."""
import argparse
import hashlib
import json
import pathlib
import re
import sys


def unique(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate key")
        out[k] = v
    return out


def compact(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False)


def reject_constant(_):
    raise ValueError("non-finite JSON")


def load(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject_constant)


def check(source, raw, require_wasi):
    if not 0 < len(source) <= 4096 or not 0 < len(raw) < 4000 or raw.count(b"\n") != 1 or not raw.endswith(b"\n"):
        raise ValueError("invalid input or stdout byte limits")
    fixture, got = load(source), load(raw)
    if type(fixture) is not dict or set(fixture) != {"samples", "window", "batch"} or type(got) is not dict:
        raise ValueError("invalid fixture or stdout schema")
    numbers, w, b = fixture["samples"], fixture["window"], fixture["batch"]
    if (type(numbers) is not list or not 1 <= len(numbers) <= 128
            or any(type(x) is not int or abs(x) > 1_000_000 for x in numbers)
            or any(type(x) is not int or not 1 <= x <= len(numbers) for x in (w,b))):
        raise ValueError("invalid bounded integer input")
    if type(got.get("platform")) is not str or not re.fullmatch(r"[a-z0-9_]{1,24}", got["platform"]):
        raise ValueError("invalid runtime marker")
    if type(got.get("python")) is not str or not re.fullmatch(r"[0-9]{1,2}(?:\.[0-9]{1,3}){2}", got["python"]):
        raise ValueError("invalid CPython marker")
    if require_wasi and (got["platform"], got["python"]) != ("wasi", "3.15.2"):
        raise ValueError("saved result did not identify the pinned WASI CPython build")
    prefix = [0]
    for value in numbers:
        prefix.append(prefix[-1] + value)
    count = len(numbers)
    expected = {
        "schema": "lx.more-itertools-window-summary/v1",
        "library": "more-itertools",
        "version": "11.2.1",
        "platform": got["platform"],
        "python": got["python"],
        "input_sha256": hashlib.sha256(source).hexdigest(),
        "sample_count": count,
        "sample_sum": prefix[-1],
        "window": w,
        "batch": b,
        "window_sums": [prefix[i+w] - prefix[i] for i in range(count-w+1)],
        "batch_sums": [prefix[min(i+b,count)] - prefix[i] for i in range(0,count,b)],
        "last_batch_size": (count-1) % b + 1,
    }
    if compact(got) != compact(expected):
        raise ValueError("incorrect saved windowing result")
    return {"verified": True, "output_sha256": hashlib.sha256(raw).hexdigest(),
            "windows": len(expected["window_sums"]), "batches": len(expected["batch_sums"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=pathlib.Path)
    parser.add_argument("--require-wasi", action="store_true")
    args = parser.parse_args()
    try:
        with args.fixture.open("rb") as stream:
            source = stream.read(4097)
        raw = sys.stdin.buffer.read(4000)
        print(compact(check(source, raw, args.require_wasi)))
    except (OSError, ValueError) as error:
        print(f"saved result not verified: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    try:
        print(compact(check(b'{"samples":[-2,3,7,0,7,-4,5],"window":3,"batch":3}\n', sys.stdin.buffer.read(4000), True)))
    except ValueError as error:
        print(f"saved result not verified: {error}", file=sys.stderr)
        sys.exit(2)
