"""Normalize the one observed thin-archive name against authenticated old build records."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
from zipfile import ZipFile

ARCHIVE = Path("build/scipy-build/scipy/lib_fortranobject.a")
SDK_AR = Path("build/tools/wasi-sdk-34.0-x86_64-linux/bin/llvm-ar")
AR_SHA = "aff24388a6589b45837cff1b50c7efaa203efa0e5f1e5f679b70b2d8feded9cf"
NORM_SHA = "b70eb3e1c37e0c84842a15b45d8d3329c0505ec891c4c34ee79f84d5abdc29f1"
ODE_SHA = "ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db"
CONFIG_SHA = "cb01e3f4aac247bc6f028328e3dcdf8b2ace29f140950f939a42179502419379"
OBSERVED = "archive-nondebug:0dfc486df7b2f89fb632cbe1e3d7acee88620c4d96ce3195fc836c21f6752ce4"
EXPECTED = "archive-nondebug:53ff4f0e77ca140eebf2327c75f20726a0a250f1fa92eddbaa735a745e815446"
HISTORIC_NAME = "5470948ea4cd8d98a1efa679f10bdbd6d748b471_.._.._f2py_src_fortranobject.c.o"
SUFFIX = "/build/numpy-install/usr/local/lib/python3.15/site-packages/numpy/_core/include/../../f2py/src/fortranobject.c"


class CandidateMismatch(ValueError):
    def __init__(self, evidence):
        super().__init__("historical archive SHA mismatch")
        self.evidence = evidence


def require(check, message):
    if not check:
        raise ValueError(message)


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def basename(root):
    source = str(root) + SUFFIX
    part = source.split("/")
    short = "/".join(part[-5:])
    require(len(source) > len(short) + 41, "unexpected short Meson naming input")
    return hashlib.sha1(source.encode()).hexdigest() + "_" + short.replace("/", "_") + ".o"


def historical_member(zip_path):
    require(zip_path.stat().st_size == 15114028 and digest(zip_path) == ODE_SHA,
            "historical ODE ZIP differs")
    with ZipFile(zip_path) as archive:
        one = [i for i in archive.infolist() if i.filename == "scipy/__config__.py"]
        require(len(one) == 1 and one[0].file_size == 7467, "historical SciPy metadata differs")
        data = archive.read(one[0])
    require(hashlib.sha256(data).hexdigest() == CONFIG_SHA, "historical SciPy metadata hash differs")
    config = data.decode("ascii")
    # Treat build metadata only as checked text. No eval/run and no path output.
    matches = re.findall(r'"commands": r"(/[A-Za-z0-9._@+/-]+/ml-wasi-preflight/upstream-src)/scripts/(wasi-cc|wasi-cxx)"', config)
    roots = {x[0] for x in matches}
    require(len(roots) == 1 and {x[1] for x in matches} == {"wasi-cc", "wasi-cxx"},
            "historical compiler provenance is not unique")
    member = basename(roots.pop())
    require(member == HISTORIC_NAME, "derived historical Meson member differs")
    return member


def ar_call(ar, args, cwd):
    r = subprocess.run([str(ar), *map(str, args)], cwd=cwd, stdin=subprocess.DEVNULL,
                       capture_output=True, timeout=12, check=False)
    require(r.returncode == 0 and len(r.stdout) < 4096, "fixed archiver command failed")
    return r.stdout.decode("ascii")


def member_path(archive, ar, expected_names, member_dir):
    require(not archive.is_symlink() and archive.stat().st_size <= 2 * 1024**2, "unsafe archive file")
    with archive.open("rb") as f:
        require(f.read(8) == b"!<thin>\n", "expected GNU thin archive")
    names = ar_call(ar, ["t", archive], archive.parent).splitlines()
    require(len(names) == 1, "expected exactly one archived member")
    p = archive.parent / names[0]
    resolved = p.resolve(strict=True)
    require(not p.is_symlink() and resolved.parent == member_dir and resolved.name in expected_names
            and resolved.is_file() and 0 < resolved.stat().st_size <= 2 * 1024**2,
            "unexpected thin member identity")
    return resolved


def rearchive(upstream, norm, ar, historic_name):
    root = upstream.resolve(strict=True)
    archive = root / ARCHIVE
    member_dir = archive.with_name(archive.name + ".p")
    require(archive.is_file() and not archive.is_symlink() and archive.resolve() == archive
            and archive.stat().st_size <= 2 * 1024**2 and member_dir.is_dir()
            and member_dir.resolve() == member_dir, "unsafe archive or member directory")
    require(re.fullmatch(r"[0-9a-f]{40}_\.\._\.\._f2py_src_fortranobject\.c\.o", historic_name),
            "invalid historical member basename")
    current_name = basename(root)
    now = member_path(archive, ar, {current_name, historic_name}, member_dir)
    matched = norm["native_hash"](archive, ar, root)
    if matched == EXPECTED:
        require(now.name == historic_name, "expected exact archive with historical member")
        return {"state": "already_historical_identity", "archive_sha256": EXPECTED}
    require(matched == OBSERVED and now.name == current_name,
            "archive is neither the historical nor the observed value")
    original = now.read_bytes()
    body = norm["wasm_object"](original)
    fixed = member_dir / historic_name
    temp = archive.with_name(".lib_fortranobject.historical-check.a")
    require(not fixed.exists() and not fixed.is_symlink() and not temp.exists() and not temp.is_symlink(),
            "one-shot repair output already exists")
    created = False
    installed = False
    try:
        with fixed.open("xb") as f:
            created = True
            f.write(original)
        require(fixed.read_bytes() == original, "copied native object bytes differ")
        ar_call(ar, ["csrDT", temp.name, fixed.relative_to(archive.parent)], archive.parent)
        got_member = member_path(temp, ar, {historic_name}, member_dir)
        require(got_member.read_bytes() == original and norm["wasm_object"](got_member.read_bytes()) == body,
                "candidate native member differs")
        got = norm["native_hash"](temp, ar, root)
        if got != EXPECTED:
            raise CandidateMismatch({"state": "legacy_pin_rejected", "observed_archive": matched,
                                     "candidate_archive": got, "expected_archive": EXPECTED,
                                     "member_sha256_nondebug": body, "member_count": 1, "kind": "thin"})
        os.replace(temp, archive)
        installed = True
        return {"state": "historical_identity_confirmed", "archive_sha256": got,
                "original_archive": matched, "member_sha256_nondebug": body, "member_count": 1, "kind": "thin"}
    finally:
        temp.unlink(missing_ok=True)
        if created and not installed:
            fixed.unlink(missing_ok=True)


def main():
    parse = argparse.ArgumentParser(description=__doc__)
    parse.add_argument("workbench", type=Path)
    parse.add_argument("normalizer", type=Path)
    args = parse.parse_args()
    bench = args.workbench.resolve(strict=True)
    upstream = bench / "upstream-src"
    ar = upstream / SDK_AR
    require(digest(ar) == AR_SHA and digest(args.normalizer) == NORM_SHA, "fixed normalizer or archiver differs")
    historic = historical_member(bench / "public-ode/ode.zip")
    norm = runpy.run_path(str(args.normalizer.resolve(strict=True)))
    try:
        out = rearchive(upstream, norm, ar, historic)
    except CandidateMismatch as exc:
        print(json.dumps(exc.evidence, sort_keys=True), flush=True)
        return 1
    print(json.dumps(out, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        # Never emit tool errors that can contain absolute workbench paths.
        print(json.dumps({"state":"identity_not_admitted","error_type":type(exc).__name__}), flush=True)
        raise SystemExit(1) from None
