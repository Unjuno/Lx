"""Emit an offline workflow spec for the pinned, synthetic allocation example."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
PINS = {
    "capacity.csv": (44, "85ddadd24b516e439de85e0662499bf6afc8be89f7a886279ab7e07170ba06bb"),
    "jobs.csv": (167, "7c891cc3681f2b02c1bdf6fc0e0e3b85cd4b0c828e911862914d4af1f6230547"),
    "allocate.py": (5261, "c08000d17d7db2b91a93bb802a76c208c8cdc00563068effe34f3004e2baf4c9"),
    "verify_allocation.py": (5104, "fa77d73ddafc9da5c97cc7fe95bbf564fe045efdd99c8e7cdc6298a5cc838a1e"),
}


def spec_for(workflow_id, origin, build, root=ROOT):
    files = {}
    for name, (size, digest) in PINS.items():
        with (root / name).open("rb") as handle:
            data = handle.read(size + 1)
        if len(data) != size or sha256(data).hexdigest() != digest:
            raise ValueError(f"{name}: unexpected fixture revision or bytes")
        files[name] = data

    def ref(name, filename):
        size, digest = PINS[filename]
        # runner_dataset_put is content-addressed, but does not imply the bytes
        # already exist in the authorized workspace identified by origin.
        return {"name": name, "dataset_id": digest, "offset": 0, "length": size, "sha256": digest}

    inputs = [ref("capacity", "capacity.csv"), ref("jobs", "jobs.csv")]
    return {
        "workflow_id": workflow_id,
        "origin": origin,
        "runtime_build": build,
        "steps": [
            {
                "id": "allocate",
                "code": files["allocate.py"].decode("utf-8", errors="strict"),
                "datasets": inputs,
                "outputs": [{"name": n, "max_bytes": 4096} for n in ("plan", "certificate")],
            },
            {
                "id": "verify",
                "code": files["verify_allocation.py"].decode("utf-8", errors="strict"),
                "needs": ["allocate"],
                "datasets": inputs + [
                    {"name": n, "from_step": "allocate", "output": n}
                    for n in ("plan", "certificate")
                ],
            },
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workflow-id", required=True)
    parser.add_argument("--origin", required=True)
    parser.add_argument("--build", required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT.parents[3] / "dispatch"))
    from workflow_plan import validate
    result = spec_for(args.workflow_id, args.origin, args.build)
    validate(result)
    print(json.dumps(result, separators=(",", ":"), ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
