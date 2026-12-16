"""Package actual 1.6.1 Lloyd KMeans alongside GaussianNB for offline LX tests."""
import argparse
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pack_lx_project as lx

PINS = "8dbd62523bf6dfeea4d4d7300b9bc19bcc24a3dae82029de8916430d6855e448"
FIXTURE = "9fcc8e7076fbdf9b258e8610c3d69fdbc67b8ee6745ea1f81089cb66e3d54a2b"


def sources(root):
    pins = json.loads(lx.load(HERE / "kmeans-pins.json", PINS))
    checked = {}
    for name, pin in pins.items():
        data = lx.load(root / name, pin["sha256"])
        if sha1(b"blob %d\0" % len(data) + data).hexdigest() != pin["git_blob"]:
            raise ValueError(name)
        checked[name] = data
    return checked


def lloyd_imports(raw):
    # Deferral affects only the two unsupported families. The Lloyd path is intact.
    elkan = raw[raw.index(b"from ._k_means_elkan import"):raw.index(b"from ._k_means_lloyd import")]
    mini = b"from ._k_means_minibatch import _minibatch_update_dense, _minibatch_update_sparse\n"
    result = raw
    for function, block, statement in (
        (b"def _kmeans_single_elkan(", elkan, b"    n_samples = X.shape[0]\n"),
        (b"def _mini_batch_step(", mini, b"    # Perform label assignment to nearest centers\n"),
    ):
        result = lx.replace_one(result, block, b"")
        loc = result.index(statement, result.index(function))
        delayed = b"".join(b"    " + line for line in block.splitlines(keepends=True))
        result = result[:loc] + delayed + b"\n" + result[loc:]
    begin, end = b"def _kmeans_single_lloyd(", b"def _mini_batch_step("
    if raw[raw.index(begin):raw.index(end)] != result[result.index(begin):result.index(end)]:
        raise ValueError("KMeans class or Lloyd logic changed")
    return result


def euclidean(raw):
    # Exact source ranges for pinned 1.6.1, including the public API decorator.
    # Do not eagerly import the absent fast pairwise-distance reduction extensions.
    lines = raw.splitlines(keepends=True)
    return b"".join(lines[:13] + lines[14:17] + lines[18:45] +
                    lines[47:236] + lines[271:444] + lines[581:659])


def build(root, original, serial):
    src = sources(root)
    archives = lx.convert(original, serial)

    def contents(name):
        with ZipFile(BytesIO(archives[name])) as z:
            return {p: z.read(p) for p in z.namelist()}

    project, deps = contents("project.zip"), contents("dependencies.zip")
    kmeans = "sklearn/cluster/_kmeans.py"
    pairwise = "sklearn/metrics/pairwise.py"
    sparse = "sklearn/utils/sparsefuncs.py"
    project[kmeans] = lloyd_imports(src[kmeans])
    project[pairwise] = euclidean(src[pairwise])
    project[sparse] = src[sparse]
    for path, exports in (
        ("sklearn/cluster/__init__.py", b"from ._kmeans import KMeans, k_means, kmeans_plusplus\n"),
        ("sklearn/metrics/__init__.py", b"from .pairwise import euclidean_distances\n"),
    ):
        project[path] = src[path].split(b"\nfrom .", 1)[0] + b"\n" + exports
    # Static wasm32-wasip1 has no dynamically loaded libraries to introspect.
    # Keep the real threadpoolctl controller and the original framework decorators.
    branch = b'        if sys.platform == "darwin":\n'
    deps["threadpoolctl.py"] = lx.replace_one(
        deps["threadpoolctl.py"], branch,
        b'        if sys.platform == "wasi":\n            return  # Static WASI modules only.\n' + branch
    )
    project["kmeans_fixture.py"] = lx.load(HERE / "kmeans_fixture.py", FIXTURE)
    return {"project.zip": lx.encode(project), "dependencies.zip": lx.encode(deps)}


def write(root, original, serial, output):
    archives = build(root, original, serial)
    output.mkdir(exist_ok=False)
    receipt = {"entry_modules": ["gaussian_fixture", "kmeans_fixture"],
               "guest_count": 0, "hosted": False}
    for name, data in archives.items():
        with (output / name).open("xb") as f:
            f.write(data)
        with ZipFile(BytesIO(data)) as z:
            if z.testzip() is not None:
                raise ValueError("CRC failure")
            receipt[name] = dict(bytes=len(data), sha256=sha256(data).hexdigest(),
                                 members=len(z.infolist()),
                                 expanded_bytes=sum(i.file_size for i in z.infolist()))
    print(json.dumps(receipt, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "project", "serial", "new_directory"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    write(args.root, args.project, args.serial, args.new_directory)
