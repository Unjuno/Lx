"""One fixed, bounded real-WASI scikit-learn case on the LX upstream reference, not L1."""
import argparse
from pathlib import Path, PurePosixPath
import hashlib
import importlib.metadata
import json
import stat
import sys
import tempfile
import time
from zipfile import ZipFile

WHEELS = {
    "wasi-python": (129422965, "56422778418171b1020d01e822ecba2393e9fcab704e90ecf6ae098469aa74fe"),
    "wasmtime": (9533374, "cb4a48bae3de3c0ca99a67e05debbe4bfe48bea7f25ac71ee42fb3fd681ef93c"),
}
ARTIFACTS = {
    "python.wasm": (111326258, "47187089c9074e0184b91c79dcd807a79acfa16a62385c499135dfd81baed5c2"),
    "python-snapshot.wasm": (118672182, "2ae99cea5ef4583cfe17a63aaba5eb0f3d9e2964ed6ce4fdedc82be123700e84"),
    "python-stdlib.zip": (78559022, "fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4"),
    "MANIFEST": (68127, "61fe074b3295719217753b52809fb4e52e8e0828749dc424aa5b3a6b600bab87"),
}
SOURCE = Path(__file__).with_name("wasi_sklearn_legacy_kmeans.py")
SOURCE_SHA = "dd7e9456ab6d5826edd626141814f01d6f00ee0c5f997ad983a4258206b4b0cd"
MEMORY = 512*1024*1024
FUEL = 30_000_000_000


def checked(path, size, sha):
    if not path.is_file() or path.stat().st_size != size:
        raise ValueError("exact expected input missing or wrong length: " + path.name)
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != sha:
        raise ValueError("input SHA-256 mismatch: " + path.name)
    return {"bytes": size, "sha256": digest}


def unpack(path, root, seen):
    with ZipFile(path) as wheel:
        infos = wheel.infolist()
        if len(infos) > 5000 or sum(i.file_size for i in infos) > 420_000_000:
            raise ValueError("unexpected wheel size/layout")
        for info in infos:
            p = PurePosixPath(info.filename)
            kind = stat.S_IFMT(info.external_attr >> 16)
            if (not p.parts or p.is_absolute() or ".." in p.parts or "\\" in info.filename
                or kind not in (0, stat.S_IFREG, stat.S_IFDIR) or p in seen):
                raise ValueError("unexpected wheel member")
            seen.add(p)
        wheel.extractall(root)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("wasi_python_wheel", type=Path)
    ap.add_argument("wasmtime_wheel", type=Path)
    args = ap.parse_args()
    sources = {"wasi-python": args.wasi_python_wheel, "wasmtime": args.wasmtime_wheel}
    source = SOURCE.read_bytes()
    if len(source) >= 16_384 or hashlib.sha256(source).hexdigest() != SOURCE_SHA:
        raise ValueError("fixed source SHA-256 mismatch")
    checked_wheels = {k: checked(p, *WHEELS[k]) for k, p in sources.items()}
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="lx-kmeans-reference-") as target:
        prefix = Path(target)
        seen = set()
        for p in sources.values():
            unpack(p, prefix, seen)
        sys.path.insert(0, target)
        import wasi_python
        import wasmtime
        if not all(Path(m.__file__).is_relative_to(prefix) for m in (wasi_python, wasmtime)):
            raise RuntimeError("unapproved preexisting host dependency")
        if (wasi_python.__version__, importlib.metadata.version("wasmtime")) != ("0.1.7", "51.0.0"):
            raise RuntimeError("host reference version mismatch")
        paths = wasi_python.artifacts()
        assets = {p.name: checked(p, *ARTIFACTS[p.name])
                  for p in (paths.plain, paths.snapshot, paths.stdlib_zip, paths.manifest)}
        call = time.monotonic()
        r = wasi_python.run(["-c", source.decode("utf-8")], root=False, grants=(), mounts=(),
                            host=None, tools=None, env={"OPENBLAS_NUM_THREADS":"1", "OMP_NUM_THREADS":"1"},
                            snapshot=False, deadline_s=30, memory_bytes=MEMORY,
                            fuel=FUEL, output_bytes=4000, cache_dir=False,
                            max_open_files=256, artifacts=paths)
        stdout = r.stdout.decode("utf-8", "strict")
        stderr = r.stderr.decode("utf-8", "strict")
        accepted = r.exit_code == 0 and r.trapped is None and not r.truncated and not stderr
        if accepted:
            result = json.loads(stdout)
            accepted = (result["estimator"] == "sklearn.cluster.KMeans" and
                        result["scikit_learn_distribution"] == result["sklearn"] == "1.9.1" and
                        result["platform"] == "wasi" and result["lloyd_kernel"] == "built-in" and
                        result["random_state"] == 3 and result["centers"] == [[0., .5], [10., 10.5]] and
                        result["labels"] == [0,0,1,1] and result["inertia"] == 1.0)
        print(json.dumps({
            "schema":"lx.sklearn-legacy-kmeans-reference/v1",
            "profile":"local-upstream-reactor-not-l1-extended-512MiB",
            "pass":accepted, "source_sha256":SOURCE_SHA, "wheels":checked_wheels, "artifacts":assets,
            "wasmtime":"51.0.0", "wasi_python":"0.1.7", "memory_limit_bytes":MEMORY,
            "fuel_limit":FUEL, "fuel_used":r.fuel_used, "elapsed_s":round(time.monotonic()-call,3),
            "total_local_s":round(time.monotonic()-started,3), "exit_code":r.exit_code,
            "trapped":r.trapped, "stderr":stderr, "truncated":r.truncated,
            "stdout_bytes":len(r.stdout), "stdout_sha256":hashlib.sha256(r.stdout).hexdigest(),
            "stdout":stdout, "hosted_lx_execution":False,
        }, sort_keys=True, allow_nan=False), flush=True)
        return 0 if accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
