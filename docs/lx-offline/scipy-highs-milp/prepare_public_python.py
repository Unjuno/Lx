#!/usr/bin/env python3
"""Recover the exact Python-side compact HiGHS ZIP. No native build or guest."""
import argparse
from hashlib import file_digest, sha256
import importlib.util
from pathlib import Path
import sys
import tarfile

sys.dont_write_bytecode = True
RECOVER = "24b41bd4c2c6a1295e109661ce453a14e600e663f4b755bc7dd992694d965446"
OVERLAY = "d736b71179239fb633969387ae5c389fb63b429c2fc3adea22ecf37b9fae912c"
SCIPY = "52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307"
ODE = "ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db"
FINAL = "94cc47c737de59e47c282ef0dfd2e9670de01b0641a39cb283cf980c63b8b0ff"


def pin(p, digest, maximum):
    if not p.is_file() or p.stat().st_size > maximum:
        raise ValueError(f"missing or oversized input: {p.name}")
    with p.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"incorrect SHA-256: {p.name}")
    return p


def module(name, p, digest):
    spec = importlib.util.spec_from_file_location(name, pin(p, digest, 16384))
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


class ArchiveSource:
    def __init__(self, entries):
        self.entries = entries

    def __truediv__(self, name):
        data = self.entries[name]
        return type("InnerFile", (), {"read_bytes": lambda _: data})()


def from_tar(p, names):
    with tarfile.open(pin(p, SCIPY, 64 * 1024 * 1024), "r:gz") as tar:
        members = tar.getmembers()
        out = {}
        for name in names:
            matches = [m for m in members if m.name == "scipy-1.18.1/" + name]
            if len(matches) != 1 or not matches[0].isfile() or not 0 <= matches[0].size <= 32768:
                raise ValueError(f"unexpected SciPy tar member: {name}")
            with tar.extractfile(matches[0]) as fp:
                out[name] = fp.read()
        return ArchiveSource(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--public-checkout", type=Path, help="checkout with the pinned v38 recovery recipe")
    source.add_argument("--ode-zip", type=Path, help="already recovered raw ODE ZIP")
    p.add_argument("--scipy-source-tar", required=True, type=Path)
    p.add_argument("--write", type=Path, help="optional new ZIP path")
    a = p.parse_args()
    if a.public_checkout:
        recover = module("recover_v38", a.public_checkout / "docs/lx-offline/scipy-ode-bdf/recover_v38.py", RECOVER)
        raw = recover.construct(a.public_checkout)["ode.zip"]
    else:
        raw = pin(a.ode_zip, ODE, 15114028).read_bytes()
    overlay = module("build_overlay", Path(__file__).with_name("build_overlay.py"), OVERLAY)
    archive = from_tar(a.scipy_source_tar, [overlay.ROOT + n for n in overlay.PINS])
    rebuilt = overlay.build(raw, archive)
    if len(rebuilt) != 15134095 or sha256(rebuilt).hexdigest() != FINAL:
        raise ValueError("derived Python ZIP does not match historical result")
    if a.write:
        with a.write.open("xb") as f:
            f.write(rebuilt)
    print(FINAL, len(rebuilt), "Python ZIP; no native build or WASI guest")


if __name__ == "__main__":
    main()
