#!/usr/bin/env python3
"""Authenticate the isolated HiGHS C probe link inputs without linking or starting a guest."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess

ARCHIVE = "60514d2b58c512c4695635df7c4711fd2de5d6041c7dda1f0e430bef9d109a9a"
MEMBERS = "5ec50fc7b44c0fcc383638c97bc69d0dfb981691516a7b350905a8500fb7b534"
HEADERS = "1d1230ae3a60077b425af4fbc473e0e7e489e9567052cfd2c4a75306179469e8"
SOLVER_SOURCE = "52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307"
SRC = "8fff50fd903aa552e131dd0e364b1aa1e51bddb78a074869c09b39855239d549"
FIXTURE = "24bba6d4f6a492e2ee1a412922c5e1c2f10c174bd2a4c18af47c10c938668587"
TOOLS = {
    "bin/clang": "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea",
    "bin/clang++": "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea",
    "bin/clang.cfg": "448584f518aaddf47a422a38c38653bae8589ec3f3e0794acc8600773ef07653",
    "bin/clang++.cfg": "448584f518aaddf47a422a38c38653bae8589ec3f3e0794acc8600773ef07653",
    "bin/llvm-ar": "aff24388a6589b45837cff1b50c7efaa203efa0e5f1e5f679b70b2d8feded9cf",
    "bin/wasm-ld": "ec1daef61bc84256bf7c4a8491b3ea9abcc7163d9aaf6aa8e8bc6faa18f99043",
}
BASE = {
    "crt1-command.o": "5c915e8a62ed0175d59e90514b208ae4ee7094ba57e1eb8019433bd41c1d3361",
    "eh/libc++.a": "fb9f71403d8f8e562d078e1121be10ed78c61c43c6338c94e6a4f2cd7a3be50a",
    "eh/libunwind.a": "7f54f7d31f7c31cf7921b7ea1c4addda6c72771eecf33a34cf491d8033d2feb9",
    "eh/libc++abi.a": "431a3d3f5f84121e58e918242d13a1931af17534125c997a48b95ff6f934f6c6",
    "libc.a": "a9aff53312240258085fd94da05e18545f4c98b2f6a91ce4985b519eb8159fb9",
    "libsetjmp.a": "a21296575d23563e05a5b9ac5fc356155bfb357dc826d9c4830049a2f0ec6891",
    "libwasi-emulated-getpid.a": "b6a4cf1d0e709ac12f478fa9fd625ef110ab585ff1ea4136f48f38555737c86f",
    "libwasi-emulated-process-clocks.a": "c224c1f422bc5ec54cc9a977db996c2f7b3ac876d2a4632fc9c061400d6e3420",
    "libwasi-emulated-signal.a": "becc35b856608fb9282d94c70166796e4d7b21e4e1057e625725306e765eb035",
    "libwasi-emulated-mman.a": "14eeb93d6cafeb42f66f08fddf39baff263c5f76c9187310e4c244a31c412929",
}
RT = "lib/clang/23/lib/wasm32-unknown-wasip1/libclang_rt.builtins.a"
ROOT = "share/wasi-sysroot/lib/wasm32-wasip1"
BUILTINS = "258840a0ce51e4b9f16a518ce2fe80d4a960bf7f31762d2e743fd6a43063197e"
FLAGS = ["-lwasi-emulated-getpid", "-lwasi-emulated-process-clocks", "-lwasi-emulated-signal",
         "-lwasi-emulated-mman", "-lsetjmp", "-lunwind"]

def require(x, msg):
    if not x:
        raise ValueError(msg)

def sha(path):
    require(path.is_file(), "missing pinned path " + path.name)
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def pin(p, want):
    require(sha(p) == want, "pin differs: " + p.name)
    return p

def preflight(u, src, fixture):
    u, src, fixture = (x.resolve() for x in (u, src, fixture))
    b = u / "build/scipy-build"
    sdk = u / "build/tools/wasi-sdk-34.0-x86_64-linux"
    hs = u / "build/scipy-1.18.1/subprojects/highs/highs"
    lib = pin(b / "scipy/optimize/_highspy/libhighs.a", ARCHIVE)
    pin(u / "downloads/scipy-1.18.1.tar.gz", SOLVER_SOURCE)
    pin(src, SRC)
    pin(fixture, FIXTURE)
    require(src.name == "solve_freight.c" and fixture.name == "freight-fixture.h", "wrong fixed source filenames")
    for path, digest in TOOLS.items():
        pin(sdk / path, digest)
    for path, digest in BASE.items():
        pin(sdk / ROOT / path, digest)
    pin(sdk / RT, BUILTINS)
    with lib.open("rb") as f:
        require(f.read(8) == b"!<thin>\n", "expected thin HiGHS archive")
    members = [(u / x).resolve() for x in subprocess.check_output(
        [sdk / "bin/llvm-ar", "t", lib], text=True, cwd=u).splitlines()]
    require(len(members) == len(set(members)) == 176 and
            all(x.is_relative_to(lib.with_suffix(".a.p")) for x in members), "unexpected thin members")
    require(sum(x.stat().st_size for x in members) == 8249402 and
            hashlib.sha256("".join(sha(x) + "\n" for x in members).encode()).hexdigest() == MEMBERS, "member content differs")
    dep_args = ["--target=wasm32-wasip1", "-std=c17", f"-I{hs}", f"-I{b}/subprojects/highs/highs",
                f"-I{fixture.parent}", src]
    raw = subprocess.check_output([sdk / "bin/clang", "-M", *dep_args], text=True, cwd=u)
    lines = []
    for word in shlex.split(raw.replace("\\\n", " "))[1:]:
        path = (u / word).resolve()
        if path in (src, fixture):
            name = "case/" + path.name
        else:
            require(path.is_relative_to(u), "external compiler dependency")
            name = "u/" + str(path.relative_to(u))
        lines.append(f"{name}\t{sha(path)}\n")
    require(len(lines) == 30 and hashlib.sha256("".join(sorted(lines)).encode()).hexdigest() == HEADERS,
            "compiler dependency manifest differs")
    link = subprocess.run([sdk / "bin/clang++", "--target=wasm32-wasip1", "-fwasm-exceptions",
                           "-Wl,-z,stack-size=1048576", "-Wl,--max-memory=100663296",
                           "/dev/null", lib, *FLAGS, "-o", "/dev/null", "-###"],
                          check=True, capture_output=True, text=True, cwd=u).stderr
    argv = shlex.split(link.splitlines()[-1])
    require(Path(argv[0]).resolve() == (sdk / "bin/wasm-ld").resolve(), "unexpected linker")
    search = [Path(x[2:]).resolve() for x in argv if x.startswith("-L")]
    selected_paths = []
    for x in argv:
        if x.startswith("-l"):
            options = [d / ("lib" + x[2:] + ".a") for d in search]
            selected_paths.append(next((p.resolve() for p in options if p.is_file()), None))
        elif x.endswith(("crt1-command.o", "/libclang_rt.builtins.a")):
            selected_paths.append(Path(x).resolve())
    expected_paths = {(sdk / ROOT / x).resolve() for x in BASE} | {(sdk / RT).resolve()}
    require(len(selected_paths) == len(expected_paths) and set(selected_paths) == expected_paths,
            "implicit linker inputs changed")
    require("--max-memory=100663296" in argv and "stack-size=1048576" in argv
            and not any("allow-undefined" in x for x in argv), "unexpected memory/link permissions")
    return {"scope": "retained-sdk-link-inputs-only", "headers": 30, "thin_members": 176,
            "sdk_link_inputs": len(expected_paths), "final_links": 0, "guests": 0}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("upstream", type=Path)
    p.add_argument("source", type=Path)
    p.add_argument("pinned_generated_header", type=Path)
    args = p.parse_args()
    print(json.dumps(preflight(args.upstream, args.source, args.pinned_generated_header), sort_keys=True))
