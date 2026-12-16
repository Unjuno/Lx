#!/usr/bin/env python3
"""Print (do not execute) the independently gated HiGHS binding-only candidate plan."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shlex

PINS = {
    "downloads/scipy-1.18.1.tar.gz": "52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307",
    "build/scipy-1.18.1/subprojects/highs/highs/highs_bindings.cpp": "6d9195b96ceee056a40bb7e3b250368acba964782c8ac15af1ae1df6ad2f661e",
    "build/scipy-build/scipy/optimize/_highspy/libhighs.a": "60514d2b58c512c4695635df7c4711fd2de5d6041c7dda1f0e430bef9d109a9a",
    "scripts/wasi-cxx": "33981b8b17792d6df5c67a5f5822d562bbe2af21178916a6852c6fdbf21c8139",
    "scripts/wasi-cc": "e0a74d90a232fe9990b7d0fa47c90376e6bc60d39b15fcd80b82855ccd255439",
    "build/tools/wasi-sdk-34.0-x86_64-linux/bin/clang++": "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea",
    "build/tools/wasi-sdk-34.0-x86_64-linux/bin/clang++.cfg": "448584f518aaddf47a422a38c38653bae8589ec3f3e0794acc8600773ef07653",
}

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def prepare(root, output, graph_pin):
    root, output = root.resolve(), output.resolve()
    require(not output.exists() and not output.is_relative_to(root), "output must be fresh and outside the workbench")
    for name, digest in PINS.items():
        require(sha(root / name) == digest, "input pin differs: " + name)
    build = root / "build/scipy-build"
    graph = build / "compile_commands.json"
    require(sha(graph) == graph_pin, "compile database pin differs")
    rows = [r for r in json.loads(graph.read_text()) if r["file"].endswith("/highs_bindings.cpp")]
    require(len(rows) == 1 and Path(rows[0]["directory"]).resolve() == build, "unexpected binding compile row")
    base = shlex.split(rows[0]["command"])
    require(len(base) == 49 and base[0] == str(root / "scripts/wasi-cxx"), "unexpected compiler command")
    require((build / base[-1]).resolve() == root / "build/scipy-1.18.1/subprojects/highs/highs/highs_bindings.cpp", "wrong binding source")
    require([v for v in base if re.fullmatch(r"-O.*", v)] == ["-O3"]
            and base[21] == "-O3", "unexpected optimization flags")
    require("-fwasm-exceptions" in base and "-DHIGHS_NO_DEFAULT_THREADS" in base, "lost binding ABI or threading flag")
    candidate = base.copy()
    candidate[21] = "-O0"
    for opt, name in (("-o", "binding.o"), ("-MQ", "binding.o"), ("-MF", "binding.d")):
        require(candidate.count(opt) == 1, "unexpected output operand: " + opt)
        value = candidate.index(opt) + 1
        require((build / base[value]).resolve().is_relative_to(build), "unexpected original output destination")
        candidate[value] = str(output / name)
    require([i for i, (a, b) in enumerate(zip(base, candidate)) if a != b] == [21, 42, 44, 46], "unexpected argv delta")
    return {"cwd": str(build), "argv": candidate, "baseline_argv": base, "input_pins": PINS,
            "argv_differences": [21, 42, 44, 46], "graph_sha256": graph_pin,
            "environment_additions": {
                "LC_ALL": "C", "TZ": "UTC", "SOURCE_DATE_EPOCH": "1767225600", "PYTHONHASHSEED": "0",
                "WASI_SDK_PATH": str(root / "build/tools/wasi-sdk-34.0-x86_64-linux"),
                "WASI_CC_FILE_INCLUDES": str(build / "file-includes.txt"),
                "WASI_CC_FILE_INCLUDES_LOG": str(output / "include.log"),
            }, "launches": 0}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("workbench", type=Path, help="root of the already configured pinned upstream source")
    p.add_argument("candidate_output", type=Path, help="fresh isolated output directory, not created by planner")
    p.add_argument("compile_commands_sha256", help="independently reviewed compile database hash")
    a = p.parse_args()
    print(json.dumps(prepare(a.workbench, a.candidate_output, a.compile_commands_sha256), indent=2, sort_keys=True))
