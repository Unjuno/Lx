"""Build one local source-import diagnostic ZIP; does not run the guest."""
import hashlib
import io
import json
import sys
import zipfile
from fractions import Fraction as Q
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE / "pins.json").read_text())
sha = lambda b: hashlib.sha256(b).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def exact_reference():
    # Evaluate the residual polynomial independently, without an AD library.
    # Each univariate slice is at most quadratic, hence this difference is exact.
    def loss(p, q):
        return (p-2*q-1)**2 + (2*p+q)**2 + (3*p-4)**2 + p*p*q*q

    p, q = Q(3, 2), Q(-1, 2)
    g = ((loss(p+1, q)-loss(p-1, q))/2, (loss(p, q+1)-loss(p, q-1))/2)
    reference = loss(p, q), *g
    require(reference == (Q(149,16), Q(67,4), -Q(13,4)), "oracle")
    return [str(n) for n in reference]


def stage(root, archive, out):
    data = {}
    for path, blob in PINS["git_blobs"].items():
        source = (root/path).read_bytes()
        obj = b"blob %d\0" % len(source) + source
        require(hashlib.sha1(obj).hexdigest() == blob, path)
        data[path] = source

    lock = json.loads(data["Unjuno/Lx/recovery/linux-cpu/wheel-lock.json"])
    expected = {e["name"]: e["sha256"] for e in lock if e["name"] in PINS["legacy_sha256"]}
    require(expected == PINS["legacy_sha256"], "legacy wheel pins")
    entries = {}
    for name, body in data.items():
        owner, repo, path = name.split("/", 2)
        if owner == "Unjuno" or path in ("jaxlib/BUILD", "jaxlib/tools/build_wheel.py",
                                          "tools/generate_torch_version.py"):
            continue
        if path == "LICENSE":
            path = "licenses/" + repo + ".txt"
        elif path == "jaxlib/init.py":
            path = "jaxlib/__init__.py"
        elif path == "src/typing_extensions.py":
            path = "typing_extensions.py"
        elif path == "jax/version.py":
            # Mirror JAX_RELEASE's _write_version, no git or subprocess during import.
            token = b"_release_version: str | None = None"
            require(body.count(token) == 2, "JAX release template")
            body = body.replace(token, b"_release_version: str = '0.5.3'")
            entries["jaxlib/version.py"] = body
        require(path not in entries, "overlay collision")
        entries[path] = body

    # CPU metadata only. Derived from the pinned generate_torch_version.py template,
    # not a wheel, compiled extension, binary implementation or successful import.
    entries["torch/version.py"] = (
        "from typing import Optional\n\n"
        "__all__ = ['__version__', 'debug', 'cuda', 'git_version', 'hip']\n"
        "__version__ = '2.7.1+cpu'\ndebug = False\ncuda: Optional[str] = None\n"
        f"git_version = '{PINS['revisions']['pytorch/pytorch']}'\n"
        "hip: Optional[str] = None\nxpu: Optional[str] = None\n"
    ).encode()
    base = (archive/"python315-l1.zip").read_bytes()
    require(sha(base) == PINS["archive_sha256"], "archive pin")
    memory = io.BytesIO(base)
    with zipfile.ZipFile(memory, "a") as bundle:
        require(not any(f.split("/")[0] in {"torch","jax","jaxlib","typing_extensions.py",
            "typing_extensions.pyc"} for f in bundle.namelist()), "unexpected package")
        for path, body in sorted(entries.items()):
            require(path not in bundle.namelist(), "existing archive entry")
            item = zipfile.ZipInfo(path, (1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            bundle.writestr(item, body, compress_type=zipfile.ZIP_STORED)
    built = memory.getvalue()
    require(not PINS.get("overlay_sha256") or sha(built) == PINS["overlay_sha256"], "overlay")
    with out.open("xb") as f:
        f.write(built)
    print(json.dumps(dict(overlay_sha256=sha(built), overlay_bytes=len(built),
                          entries=len(entries), exact_reference=exact_reference(),
                          source_sha256=sha((HERE / "probe.py").read_bytes()))))


if __name__ == "__main__":
    stage(*map(Path, sys.argv[1:]))
