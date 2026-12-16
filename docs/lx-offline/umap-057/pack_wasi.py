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

PINS = {
    "layout_job.py": "d5c330e82cb55a28e9a36a846c3c5c9f601e1f83645747887d886838f4c6752a",
    "dense_profile.py": "dd8b06c79f76653df96fb2804524891923a25e9e12c21b640450c4f926f53fc0",
    "extract_kernels.py": "d53805486a993b01807818688820460e5927a0857e0a3e9429891f5094e7ded9",
    "umap-057-pins.json": "69876b3761268ca21b6f242e393b623a3b6567b421c5f629eb04a17c6a7c3850",
    "wasi-job.json": "0c7ddd9e4172bbb579c7c50350d3c2b579ff44537d39fd054d020b378f495497",
}
for name, expected in PINS.items():
    if sha256((HERE / name).read_bytes()).hexdigest() != expected:
        raise ValueError("wrong composed input: " + name)


def pack(classical, deps, hdbsource, sksource, umasource):
    data = (HERE / "wasi-job.json").read_bytes()
    job = json.loads(data)
    hdb_input = json.dumps(dict(model="hdbscan", min_cluster_size=10, min_samples=4,
                                points=job["points"], truth=job["truth"])).encode()
    with ZipFile(BytesIO(package(classical, deps, hdb_input, hdbsource, sksource))) as zp:
        files = {n: zp.read(n) for n in zp.namelist()}
    manifest = json.loads((HERE / "umap-057-pins.json").read_bytes())
    files.update({"lx_model.py": (HERE / "layout_job.py").read_bytes(),
                  "lx_umap_dense.py": (HERE / "dense_profile.py").read_bytes(),
                  "lx_umap_kernels.py": extract(umasource, manifest).encode(),
                  "license_umap.txt": (umasource / "LICENSE.txt").read_bytes(),
                  "job.json": data})
    return lx.encode(files)


if __name__ == "__main__":
    args = [Path(x) for x in sys.argv[1:]]
    if len(args) != 5:
        raise SystemExit("usage: pack_wasi.py CLASSICAL DEPENDENCIES HDBSCAN SKLEARN UMAP")
    data = pack(*args)
    if len(data) > 256 * 1024 or data != pack(*args):
        raise RuntimeError("archive too large or unstable")
    sys.stdout.buffer.write(data)
