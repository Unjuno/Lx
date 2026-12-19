"""Independently verify the archived fixed LX result without scientific dependencies."""
import argparse
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = "0666e8abfd6e47612e336355d1ae6687899b5bd1c572d9a3f7ab9f1e9b1df4a2"
INPUT = "c3cb58b3f8db4cdd00280a6448ed94600283f376c11e4dbccc024e7654b120ed"
SAVED = "028b3221c8bd8f81ee4dde584c0421f720cfde4e3ca3a928ed13ef2319ec93c1"
ORACLE = "ce58e035a15bade075620c50be938ef49da6d7a617c1dbdbcd4e5fc070a6d5be"
MODES = {"published-wasi-readback": ("published-v59-capture", 0),
         "native-run": ("native-CPython", 1), "public-v59-wasi-run": ("fresh-public-v59-WASI", 1)}


def demand(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return sha256(data).hexdigest()


def unique(pairs):
    out = {}
    for key, value in pairs:
        demand(key not in out, "duplicate JSON key")
        out[key] = value
    return out


def nonfinite(_):
    raise ValueError("nonfinite JSON value")


def load(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                      parse_float=Decimal, parse_constant=nonfinite)


def read(path, cap=16_384):
    demand(path.is_file() and not path.is_symlink(), "missing local file")
    with path.open("rb") as stream:
        raw = stream.read(cap + 1)
    demand(0 < len(raw) <= cap, "local file outside bound")
    return raw


def verify(directory, mode):
    provenance, count = MODES[mode]
    scope = load(read(directory / "scope.json"))
    demand(type(scope) is dict and set(scope) == {"schema","mode","local_execution_count","sites_calls",
           "physical_hosted_archive","negative_missing_archive","producer_stdout_sha256"}
           and scope["schema"] == "lx.archive-smoke-scope/v1" and scope["mode"] == mode
           and type(scope["local_execution_count"]) is int and scope["local_execution_count"] == count
           and type(scope["sites_calls"]) is int and scope["sites_calls"] == 0
           and scope["physical_hosted_archive"] is False and scope["negative_missing_archive"] is True,
           "wrong test scope")
    demand(sha(read(directory / "project/project.zip", 4346)) == PROJECT, "project pin mismatch")
    raw = read(HERE / "example.json", 124)
    demand(sha(raw) == INPUT, "input pin mismatch")
    a, b = (load(read(directory / f"read-{i}.json")) for i in (1, 2))
    demand(type(a) is dict and a == b, "two archive reads differ")
    demand(set(a) == {"evidence_schema","read_source","job_id","attempt_id","runtime_build",
                      "state","execution_stop_observed","result"}, "wrong archive response shape")

    def identity(tag):
        return sha(f"lx/archive-ci/v1:{mode}:{PROJECT}:{tag}".encode("ascii"))

    demand(a["evidence_schema"] == "lx.archived-result/v1" and a["read_source"] == "retained_archive"
           and a["state"] == "succeeded" and a["execution_stop_observed"] is True
           and a["job_id"] == identity("job")[:32] and a["attempt_id"] == identity("attempt")[:32]
           and a["runtime_build"] == identity("local-build"), "wrong archived attempt or origin")
    r = a["result"]
    disk = load(read(directory / "archive.json"))
    demand(type(disk) is dict and disk.get("execution_stop_observed") is True and disk == {"job_id":a["job_id"], "attempt_id":a["attempt_id"],
           "runtime_build":a["runtime_build"], "state":"succeeded", "execution_stop_observed":True,
           "result":r}, "responses differ from the saved bytes")
    demand(type(r) is dict and set(r) == {"project_id","input_sha256","stdout","stdout_sha256",
           "stdout_truncated","stderr","stderr_truncated","exit_code","fuel_used","provenance"},
           "wrong terminal shape")
    demand(type(r["exit_code"]) is int and r["exit_code"] == 0
           and r["stdout_truncated"] is False and r["stderr_truncated"] is False and r["stderr"] == ""
           and r["provenance"] == provenance and r["project_id"] == PROJECT and r["input_sha256"] == INPUT
           and type(r["stdout"]) is str, "wrong terminal")
    out = r["stdout"].encode("utf-8")
    out_sha = sha(out)
    demand(0 < len(out) < 4000 and out.endswith(b"\n")
           and out_sha == r["stdout_sha256"] == scope["producer_stdout_sha256"], "stdout bytes or digest")
    fuel = r["fuel_used"]
    demand((fuel is None if mode == "native-run" else type(fuel) is int and 0 < fuel <= 650_000_000),
           "wrong fuel observation")
    if mode == "published-wasi-readback":
        demand(out_sha == SAVED, "public WASI capture changed")
    data = load(out)
    if mode != "native-run":
        demand(type(data) is dict and tuple(data.get(n) for n in ("numpy","scipy","pandas"))
               == ("2.5.4","1.18.1","3.1.0"), "wrong WASI versions")
    check = read(HERE / "verify_workload.py")
    demand(sha(check) == ORACLE, "independent oracle changed")
    oracle = {}
    exec(compile(check, "verify_workload.py", "exec"), oracle)
    numeric = oracle["check_results"](load(raw)["cases"], data)
    return {"outcome":"verified-offline-archive","mode":mode,"local_executions":count,
            "sites_calls":0,"physical_hosted_archive":False,"independent_disk_read_processes":2,
            "project_id":PROJECT,"stdout_bytes":len(out),"stdout_sha256":out_sha,
            "fuel_used":fuel,"certificate":numeric}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.directory, args.mode), sort_keys=True))
    except (OSError, ValueError, UnicodeError) as exc:
        parser.exit(1, "Offline archive verification failed: " + str(exc) + "\n")
