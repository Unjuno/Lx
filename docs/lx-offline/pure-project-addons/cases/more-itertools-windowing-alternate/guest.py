"""LX read-only Project: summarize a bounded integer series with More Itertools."""
import hashlib
import json
import sys
import zipfile

MAX_INPUT = 4096
MAX_SAMPLES = 128
MAX_ABSOLUTE = 1_000_000
VERSION = "11.2.1"
SCHEMA = "lx.more-itertools-window-summary/v1"


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate input key")
        result[key] = value
    return result


def _invalid_constant(_):
    raise ValueError("non-finite input")


def decode_input(raw):
    if not 0 < len(raw) <= MAX_INPUT:
        raise ValueError("input byte limit")
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_invalid_constant)
    if type(obj) is not dict or set(obj) != {"samples", "window", "batch"}:
        raise ValueError("expected samples, window, batch")
    samples, width, batch = (obj[name] for name in ("samples", "window", "batch"))
    if type(samples) is not list or not 1 <= len(samples) <= MAX_SAMPLES:
        raise ValueError("invalid sample count")
    if not all(type(value) is int and abs(value) <= MAX_ABSOLUTE for value in samples):
        raise ValueError("expected bounded integers")
    if not all(type(size) is int and 1 <= size <= len(samples) for size in (width, batch)):
        raise ValueError("invalid window or batch")
    return samples, width, batch


def summarize(raw):
    from more_itertools import __version__, chunked, sliding_window

    if __version__ != VERSION:
        raise ValueError("incorrect More Itertools version")
    samples, width, batch = decode_input(raw)
    groups = list(chunked(iter(samples), batch))
    return {
        "schema": SCHEMA,
        "library": "more-itertools",
        "version": __version__,
        "platform": sys.platform,
        "python": ".".join(map(str, sys.version_info[:3])),
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "sample_count": len(samples),
        "sample_sum": sum(samples),
        "window": width,
        "batch": batch,
        "window_sums": [sum(group) for group in sliding_window(iter(samples), width)],
        "batch_sums": [sum(group) for group in groups],
        "last_batch_size": len(groups[-1]),
    }


def main(bundle="/work/project.zip"):
    with zipfile.ZipFile(bundle) as archive, archive.open("input.json") as stream:
        raw = stream.read(MAX_INPUT + 1)
    result = json.dumps(summarize(raw), sort_keys=True, separators=(",", ":"))
    if len(result.encode("utf-8")) + 1 >= 4000:
        raise ValueError("result would exceed LX stdout")
    print(result)


if __name__ == "__main__":
    main()
