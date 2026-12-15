"""Verify exact local receipt identities and the independent classification."""
import hashlib
import json
import math
from collections import Counter
from fractions import Fraction
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    need(len(dict(pairs)) == len(pairs), "duplicate JSON key")
    return dict(pairs)


def read(data):
    return json.loads(data, object_pairs_hook=unique)


def pairs(items):
    return sum(n * (n - 1) // 2 for n in Counter(items).values())


def ari(got, want):
    n = len(want)
    a, b, shared = pairs(got), pairs(want), pairs(zip(got, want))
    expected = Fraction(a * b, n * (n - 1) // 2)
    return (shared - expected) / (Fraction(a + b, 2) - expected)


def compare(outputs):
    raw = (HERE / "reference.json").read_bytes()
    need(digest(raw) == "bad46e8fbbdac929dc77857eb878fbd8d7c2cd042fd868fbed948cbcc45077bc", "changed independent answer")
    refs = read(raw)
    need(set(outputs) == {"legacy", "shuffled_noise"}, "unexpected records")
    report = {}
    for k, actual in outputs.items():
        expected = refs[k]
        n = expected["shape"][0]
        need(set(actual) == set(expected) | {"probability_sum", "persistence"}, "fields")
        for name in ("seed", "shape", "input_sha256"):
            need(expected[name] == actual[name], "input mismatch: " + name)
        labels = actual["labels"]
        need(type(labels) is list and len(labels) == n and
             all(type(i) is int and -1 <= i <= 2 for i in labels), "label domain")
        score = ari(labels, expected["labels"])
        need(score == 1 and all((x == -1) == (y == -1) for x, y in
             zip(labels, expected["labels"])), "partition mismatch")
        need(len(actual["persistence"]) == 3 and
             all(type(v) is float and 0 <= v <= 1 for v in actual["persistence"]),
             "invalid persistence")
        total = actual["probability_sum"]
        need(type(total) is float and abs(total - math.fsum(expected["probability"])) <= 1e-9,
             "bad probability sum")
        report[k] = {"ari": float(score), "clusters": len(set(labels) - {-1}),
                     "noise": labels.count(-1), "probability_sum": total}
        if k == "legacy":
            need(type(actual["probability"]) is list and len(actual["probability"]) == n
                 and all(type(v) is float and 0 <= v <= 1 for v in actual["probability"]),
                 "probability domain")
            err = max(abs(a - b) for a, b in zip(actual["probability"], expected["probability"]))
            need(err <= 1e-9, "point strength mismatch")
            report[k]["max_abs_strength_error"] = err
        else:
            need(actual["probability"] is None, "control expects sum only")
    return report


def verify(path):
    receipt = read(path.read_bytes())
    pins = {"scope": "local_wasi_pair_A_dense_hdbscan_port",
            "wasm_sha256": "03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652",
            "stdlib_sha256": "b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1",
            "loader_sha256": "a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83",
            "project_sha256": "577bc3d0cba6a3a06a6a703a97bfd080cb303ef61d7709b586af9113806a40ed",
            "project_bytes": 29812, "fuel_cap": 650000000,
            "fixed_sha256": digest((HERE / "fixed.py").read_bytes()),
            "runner_sha256": digest((HERE / "run.mjs").read_bytes())}
    need(all(receipt[k] == v for k, v in pins.items()), "wrong identity")
    need(receipt["hosted"] is False and type(receipt["fresh_guest_count"]) is int
         and receipt["fresh_guest_count"] == 1, "wrong scope")
    result = receipt["result"]
    need(type(result["exit_code"]) is int and result["exit_code"] == 0
         and result["stderr"] == "" and result["termination"] is None
         and type(result["fuel_used"]) is int and 0 < result["fuel_used"] <= receipt["fuel_cap"],
         "unclean terminal")
    data = result["stdout"].encode()
    need((len(data), digest(data)) == (receipt["stdout_bytes"], receipt["stdout_sha256"]),
         "wrong output digest")
    return compare(read(data))


if __name__ == "__main__":
    if sys.argv[1:] == ["--host"]:
        print(json.dumps(compare(read(sys.stdin.read())), indent=2))
    else:
        path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "terminal.json"
        print(json.dumps(verify(path), indent=2))
