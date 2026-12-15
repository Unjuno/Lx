"""Read back the full scikit-fem receipt without launching WASI."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

ROOT = Path(__file__).resolve().parent
PINNED = {
    "build_source.py": "5f7f2c475f909e6f9cc96af647bce88f44579da9d6e2f376ea4c04061ed32f2c",
    "source-manifest.json": "f53da06327a1afaa55d37ad277ba955063affb312e773a0f6191e13c1f454ac3",
    "screened_poisson.py": "040a1437cbe15efafd700dd1bb049924129d14ca7989a1f9f3a791224a087cb7",
    "oracle.py": "e226f2eccfe5a1a66578cf8b6a7dade9e010d52be67ee88b9970f1323858e33e",
    "run_once.mjs": "290abdc97355729fc2760ec9b87ecc75dd29f3b2767be24716e4d12d69098c33",
    "fem-attempt.json": "7a281aa117274349382944c5ca4f1a9fbaeebcd5c70704cce81e8eb7e033aa44",
    "fem-terminal.json": "38380c38aff6c75848295a7894d74c05b4c151ecd70dcc860a91b1cad6bf81ea",
}


def check(test, detail):
    if not test:
        raise ValueError(detail)


def mutations(data):
    for i in range(16):
        for j in range(16):
            bad = deepcopy(data)
            bad["matrix"][i][j] += .01
            yield bad
    for key in ("rhs", "solution"):
        for i in range(16):
            bad = deepcopy(data)
            bad[key][i] += .01
            yield bad
    for key in ("matrix", "rhs", "solution"):
        bad = deepcopy(data)
        bad[key].pop()
        yield bad
    for key, bad_values in {
        "phase": ("import_failed",),
        "upstream_source_tag": ("99.1.0",),
        "distribution_metadata_version": ("not the source import",),
        "format": ("dense",),
        "elements": (17,),
        "dofs": (15,),
        "free": ([5, 6, 9, 11],),
        "free_residual": (-1.e-15, 1.e-4, float("nan")),
    }.items():
        for wrong in bad_values:
            bad = deepcopy(data)
            bad[key] = wrong
            yield bad


def main():
    blobs = {name: (ROOT / name).read_bytes() for name in PINNED}
    for name, expected in PINNED.items():
        check(sha256(blobs[name]).hexdigest() == expected, "sha256: " + name)
    attempt = json.loads(blobs["fem-attempt.json"])
    terminal = json.loads(blobs["fem-terminal.json"])
    check(attempt.pop("state") == "invocation_pending_or_started", "attempt state")
    check(all(terminal[k] == v for k, v in attempt.items()), "journal identity")
    check(terminal["output_phase"] == "solved" and terminal["verified"] is True, "scientific result")
    check(terminal["guest_calls"] == 1 and terminal["stop_observed"] is True
          and terminal["exit_code"] == 0 and terminal["termination"] is None, "observed exit")
    check(terminal["hosted_transfer"] is False and terminal["stderr_bytes"] == 0
          and terminal["stderr"] == "", "scope and stderr")
    check(attempt["source_sha256"] == PINNED["screened_poisson.py"]
          and attempt["oracle_sha256"] == PINNED["oracle.py"]
          and attempt["source_manifest_sha256"] == PINNED["source-manifest.json"],
          "fixture, oracle and manifest identity")
    check(0 < terminal["fuel_used"] <= terminal["fuel_cap"] == 520000000 and
          terminal["memory_max_mib"] == 96, "bounded execution")
    raw = terminal["stdout"].encode()
    check(0 < len(raw) == terminal["stdout_bytes"] < terminal["stdout_cap_bytes"]
          and sha256(raw).hexdigest() == terminal["stdout_sha256"], "stdout identity")
    data = json.loads(raw)
    validate = run_path(str(ROOT / "oracle.py"))["validate"]
    stats = validate(data)
    check(stats == terminal["oracle_errors"], "numerical checks")
    rejects = 0
    for wrong in mutations(data):
        try:
            validate(wrong)
        except ValueError:
            rejects += 1
        else:
            raise ValueError("oracle accepted a known invalid record")
    check(rejects == 301, "mutations were not fully tested")
    print(json.dumps({"receipt": "PASS", "oracle": stats, "mutations_rejected": rejects,
                      "new_guest_calls": 0}, sort_keys=True))


if __name__ == "__main__":
    check(len(sys.argv) == 1, "verify.py accepts no arguments")
    main()
