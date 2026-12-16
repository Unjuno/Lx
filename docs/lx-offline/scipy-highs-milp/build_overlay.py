"""Build only the LX SciPy 1.18.1 Python ZIP. Requires a separate native HiGHS link.
Usage: python3 build_overlay.py ODE.zip[.gz] SCIPY_CHECKOUT [NEW.zip]
Without NEW.zip, build and verify in memory. No downloads or guest execution.
"""
import argparse
from copy import copy
import gzip
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

BASE = "ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db"
PACKED = "c622ee6fe715d95c58afef1e8a7126603395396cdc53f38614c69f50a1f752d8"
ROOT = "scipy/optimize/"
INIT = ROOT + "__init__.py"
# scipy/scipy@e4e854eaa8f18d807cd3496028e257e36caa93cc
PINS = {
    "_milp.py": "18bc2096a8f3f53a6faeba8817f64ba300777115ccf246dda64bd85e31923479",
    "_constraints.py": "e21fc8656f6aee10f789a5d206186d32cdc4fd417993ab09318b4407696e364b",
    "_linprog_highs.py": "32999bba42521a001d08bd9a1a02ca663b8b7eb93b6f799f37438e062484c89a",
    "_highspy/__init__.py": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "_highspy/_highs_wrapper.py": "c15a943a0985bf716d84b93719d0b2f572e698373655ab0258614b4b2ab67303",
}
# The pinned donor already exports OptimizeResult. The wrapper needs OptimizeWarning.
EXPORTS = b"""from ._optimize import OptimizeWarning
from ._constraints import Bounds, LinearConstraint
from ._milp import milp
__all__ += ('OptimizeWarning', 'Bounds', 'LinearConstraint', 'milp')
"""


def check(data, pin, name):
    if sha256(data).hexdigest() != pin:
        raise ValueError(f"SHA-256 mismatch: {name}")
    return data


def build(data, source):
    if data.startswith(b"\x1f\x8b"):
        data = gzip.decompress(check(data, PACKED, "packed ODE"))
    extra = {}
    output = BytesIO()
    with ZipFile(BytesIO(check(data, BASE, "ODE"))) as old:
        for rel, pin in PINS.items():
            name = ROOT + rel
            extra[name] = check((source / name).read_bytes(), pin, name)
        names = old.namelist() + list(extra)
        if len(set(names)) != 2016 or len(names) != 2016:
            raise ValueError("unexpected member set")
        with ZipFile(output, "w") as new:
            for info in old.infolist():
                body = old.read(info)
                if info.filename == INIT:
                    body += EXPORTS
                new.writestr(copy(info), body, compresslevel=6)
            for name, body in extra.items():
                info = ZipInfo(name)
                info.create_system = 3
                new.writestr(info, body, compress_type=ZIP_DEFLATED, compresslevel=6)
        raw = output.getvalue()
        if len(raw) > 32 * 1024**2:
            raise ValueError("ZIP exceeds 32 MiB")
        with ZipFile(output) as rebuilt:
            if rebuilt.namelist() != names:
                raise ValueError("unexpected output inventory")
            for name in names:
                expected = extra[name] if name in extra else old.read(name)
                if name == INIT:
                    expected += EXPORTS
                if rebuilt.read(name) != expected:
                    raise ValueError(f"member changed: {name}")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ode", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", nargs="?", type=Path)
    args = parser.parse_args()
    raw = build(args.ode.read_bytes(), args.source)
    if args.output:
        with args.output.open("xb") as out:
            out.write(raw)
    print("Python ZIP only; 2016 members;", len(raw), "bytes; SHA-256", sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
