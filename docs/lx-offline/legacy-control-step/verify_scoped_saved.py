"""Independently check saved native Control samples. Does not run Control or LX."""
from decimal import Decimal, localcontext
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CASES = {
    "original": ("scoped-native-original.json", (1, 1, 1)),
    "negative_gain": ("scoped-native-negative-gain.json", (-2, 3, 6)),
}
SOURCES = ("prepare_scoped_step.py", "test_scoped_step.py")
MAX_SAMPLE_BYTES = 4000
DIR = "d4c7b3a4efb480298f2a02c2f44b118b353753de8588fde7b6859a4b1b967e18"


def need(test, message):
    if not test:
        raise ValueError(message)


def read_bounded(path, limit):
    with path.open("rb") as stream:
        raw = stream.read(limit+1)
    need(0 < len(raw) <= limit, "missing or oversized saved file")
    return raw


def unique_dict(pairs):
    obj = {}
    for key, val in pairs:
        need(key not in obj, "duplicate JSON key")
        obj[key] = val
    return obj


def reject_constant(_):
    raise ValueError("nonfinite JSON literal")


def doc(raw):
    try:
        obj = json.loads(raw.decode("ascii"), parse_float=Decimal,
                         object_pairs_hook=unique_dict, parse_constant=reject_constant)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise ValueError("invalid strict stored JSON") from exc
    need(type(obj) is dict, "expected a saved JSON object")
    return obj


def read_saved(root=HERE):
    manifest = doc(read_bounded(root/"scoped-host-evidence.json", 12000))
    raw = {name: read_bounded(root/file, MAX_SAMPLE_BYTES) for name, (file, _) in CASES.items()}
    sources = {name: read_bounded(root/name, 32000) for name in SOURCES}
    return manifest, raw, sources


def member(obj, key):
    need(type(obj) is dict and key in obj, "missing evidence field")
    return obj[key]


def measurement(val):
    need(type(val) in (int, Decimal), "sample is not a JSON number")
    number = Decimal(val)
    need(number.is_finite() and abs(number) <= 10 and abs(number.as_tuple().exponent) <= 100,
         "invalid sample")
    return number


def check_samples(raw, params):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_SAMPLE_BYTES, "invalid sample byte count")
    payload = doc(raw)
    need(payload.keys() == {"time", "response"}, "unexpected science sample fields")
    t, y = payload["time"], payload["response"]
    need(type(t) is list and type(y) is list and len(t) == len(y) == 101,
         "expected 101 time and response pairs")
    with localcontext() as ctx:
        ctx.prec = 70
        n, a, b = (Decimal(v) for v in params)
        gain, rate = n/b, b/a
        time_error = response_error = Decimal(0)
        for i, (ti, yi) in enumerate(zip(t, y, strict=True)):
            exact_t = Decimal(i)/20
            exact_y = gain*(1-(-rate*exact_t).exp())
            time_error = max(time_error, abs(measurement(ti)-exact_t))
            response_error = max(response_error, abs(measurement(yi)-exact_y))
    need(time_error <= Decimal("1e-13") and response_error < Decimal("1e-10"),
         "values do not match the independent analytical reference")
    return {"points": 101, "max_time_error": str(time_error),
            "max_response_error": str(response_error)}


def verify(record, raw, sources):
    native = member(record, "native")
    retained = member(record, "retained_native_raw")
    entries = member(retained, "files")
    expected_sources = member(retained, "producer_source_sha256")
    directory = member(record, "directory")
    need(record["schema"] == "lx.legacy-control-step-scoped-host/v1"
         and retained.get("scope") == "native-host-samples; no LX launcher or storage"
         and directory.get("directory_dependency_id") == DIR
         and directory.get("directory_bytes") == 580766
         and directory.get("upstream_commit") == "abeb0e46a3d56c98b4534f73202a5a7ef5a0af87",
         "wrong saved provenance scope or directory declaration")
    need(native.get("control") == "0.10.2" and native.get("numpy") == "2.3.5"
         and native.get("scipy") == "1.17.0"
         and native.get("observed_real_kernel_calls") == {"tf2ss": 2, "expm": 2},
         "wrong host-version or execution declarations")
    need(raw.keys() == entries.keys() == CASES.keys()
         and set(sources) == set(expected_sources) == set(SOURCES), "wrong saved inventory")
    for name in SOURCES:
        need(sha256(sources[name]).hexdigest() == expected_sources[name], "producer source mismatch")
    certificates = {}
    for name, (filename, params) in CASES.items():
        data = raw[name]
        sample = member(native, name)
        desc = member(entries, name)
        need(desc.keys() == {"name", "bytes"} and desc["name"] == filename
             and type(desc["bytes"]) is int and desc["bytes"] == len(data)
             and sample.get("stdout_sha256") == sha256(data).hexdigest(),
             "saved raw bytes do not match the receipt")
        report = check_samples(data, params)
        need(sample.get("points") == report["points"]
             and sample.get("error") == report["max_response_error"]
             and sample.get("time_error") == report["max_time_error"],
             "native summary does not match the saved points")
        certificates[name] = report
    return {"scope": "saved-native-only", "scientific_cases": list(CASES),
            "points": sum(c["points"] for c in certificates.values()),
            "certificates": certificates, "new_guests": 0,
            "lx_runtime_attested": False, "archive_retention_attested": False}


if __name__ == "__main__":
    try:
        report = verify(*read_saved())
    except (OSError, ValueError) as exc:
        print(f"saved Control check rejected: {exc}", file=sys.stderr)
        raise SystemExit(1)
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
