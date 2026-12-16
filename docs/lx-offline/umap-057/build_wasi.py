"""Add one pinned UMAP extension to the verified HDBSCAN build recipe."""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "sklearn-161"
HDB_SHA = "8f8dde0191dbb7eeda7caaa421385729995a451e9335b7fb3fb361921df23471"
UMAP_SHA = "64343a2dfd20c64f6e15d516b6700e0a1a6f2cb93610dce42f4f23cfbf067548"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if sha(PREVIOUS / "build_hdbscan.py") != HDB_SHA or sha(HERE / "_umap_epoch.pyx") != UMAP_SHA:
    raise ValueError("unrecognized native build inputs")
sys.path.insert(0, str(PREVIOUS))
base = importlib.import_module("build_hdbscan")


def main(a):
    root, classical, src, support, reader, work, record = (p.resolve() for p in
        (a.root, a.classical, a.source, a.support, a.reader, a.work, a.record))
    inputs = base.link_inputs(root, classical, src, support, reader)
    stamp, *_, kernels, modules = inputs
    kernels["_umap_epoch"] = (HERE / "_umap_epoch.pyx").read_bytes()
    modules["_umap_epoch"] = "_umap_epoch"
    stamp.update(scope="umap057_hdbscan040", hdbscan_builder_sha256=HDB_SHA,
                 builder_sha256=sha(Path(__file__)), modules=list(modules.values()))
    stamp["kernels"]["_umap_epoch"] = UMAP_SHA
    if not a.build:
        print(json.dumps(dict(stamp, stage="inputs_only")))
        return
    if work.exists() or record.exists() or work == record:
        raise ValueError("fresh build and receipt directories required")
    if (shutil.disk_usage(work.parent).free < 192 * 1024**2 or
            shutil.disk_usage(record.parent).free < 1024**2):
        raise ValueError("insufficient workspace")
    record.mkdir()
    base.save(record / "started.json", stamp)
    started = time.monotonic()
    try:
        work.mkdir()
        base.build(root, classical, reader, work, record, inputs)
        if stamp["metered_bytes"] >= 32 * 1024**2:
            raise ValueError("module exceeds the archive cap")
    except Exception as error:
        stamp.update(status="FAIL", reason=type(error).__name__)
        raise
    finally:
        stamp.update(elapsed_s=round(time.monotonic() - started, 3))
        base.save(record / "link-result.json", stamp)
        print(json.dumps(stamp))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "classical", "source", "support", "reader", "work", "record"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--build", action="store_true")
    main(parser.parse_args())
