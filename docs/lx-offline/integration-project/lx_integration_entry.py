"""Fixed LX runner_project_run entry for a hashed, data-only workload."""
from hashlib import sha256
import json
import sys
from zipfile import ZipFile

from workload import MAX_BYTES, read_workload, require, solve


def main():
    require(len(sys.argv) == 1, "this project takes data only; argv must be empty")
    with ZipFile("/work/project.zip") as project:
        info = project.getinfo("workload.json")
        require(0 < info.file_size <= MAX_BYTES, "invalid workload size")
        with project.open(info) as stream:
            data = stream.read(MAX_BYTES + 1)
    answer = solve(read_workload(data))
    if sys.platform == "wasi":
        require(answer["scipy"] == "1.18.1", "unexpected guest SciPy")
    answer["input_sha256"] = sha256(data).hexdigest()
    print(json.dumps(answer, sort_keys=True, allow_nan=False))
    if answer["outcome"] != "passed":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
