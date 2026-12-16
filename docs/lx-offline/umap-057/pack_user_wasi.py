"""Prepare a deterministic composed project from fixed artifacts, no guest."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sklearn-161"))
sys.path.insert(0, str(HERE))
from pack_hdbscan import package
import pack_lx_project as lx
from extract_kernels import extract
from user_input import decode

PINS = {
    "user_layout_job.py": "7f82d022315070da878410f071d9f6c5e4d980ec4b73193579260d21103f5e51",
    "user_input.py": "0826eb85c208d5b2fb1ac5e6f8632881f30a339e8b88ec779b387cb5e8547c08",
    "dense_profile.py": "dd8b06c79f76653df96fb2804524891923a25e9e12c21b640450c4f926f53fc0",
    "extract_kernels.py": "d53805486a993b01807818688820460e5927a0857e0a3e9429891f5094e7ded9",
    "umap-057-pins.json": "69876b3761268ca21b6f242e393b623a3b6567b421c5f629eb04a17c6a7c3850",
}
for name, expected in PINS.items():
    if sha256((HERE / name).read_bytes()).hexdigest() != expected:
        raise ValueError("wrong composed input: " + name)


def pack(classical, deps, hdbsource, sksource, umasource, data):
    job = decode(data)
    hdb_input = json.dumps(dict(model="hdbscan", min_cluster_size=10, min_samples=4,
                                points=job["points"])).encode()
    with ZipFile(BytesIO(package(classical, deps, hdb_input, hdbsource, sksource))) as zp:
        files = {n: zp.read(n) for n in zp.namelist()}
    manifest = json.loads((HERE / "umap-057-pins.json").read_bytes())
    files.update({"lx_model.py": (HERE / "user_layout_job.py").read_bytes(),
                  "lx_umap_input.py": (HERE / "user_input.py").read_bytes(),
                  "lx_umap_dense.py": (HERE / "dense_profile.py").read_bytes(),
                  "lx_umap_kernels.py": extract(umasource, manifest).encode(),
                  "license_umap.txt": (umasource / "LICENSE.txt").read_bytes(),
                  "job.json": data})
    return lx.encode(files)


if __name__ == "__main__":
    args = [Path(x) for x in sys.argv[1:]]
    if len(args) != 6:
        raise SystemExit("usage: pack_wasi.py CLASSICAL DEPENDENCIES HDBSCAN SKLEARN UMAP INPUT.json")
    if str(args[-1]) == "-":
        raw = sys.stdin.buffer.read(65537)
    else:
        with args[-1].open("rb") as stream:
            raw = stream.read(65537)
    data = pack(*args[:-1], raw)
    if len(data) > 256 * 1024 or data != pack(*args[:-1], raw):
        raise RuntimeError("archive too large or unstable")
    sys.stdout.buffer.write(data)
