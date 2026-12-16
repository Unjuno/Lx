"""Link one fresh scoped candidate without recreating the old classical module."""
import argparse
import hashlib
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


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("unexpected pinned recipe source")
    return text.replace(old, new)


def recipe():
    text = (PREVIOUS / "build_hdbscan.py").read_text()
    text = once(text, '    check(classical / "metered.wasm", meter.CLASSICAL)\n', '')
    text = once(text, '    for name, pin in fixed.items():\n        check(classical / name, pin)\n', '')
    text = once(text, '    recipe = resolve_recipe(root)\n    check(reader, meter.READER)\n',
                '    recipe = resolve_recipe(root)\n')
    prior = ('    ref = classical / "metered.wasm"\n'
             '    check(reader, meter.READER)\n'
             '    reference = meter.pinned(ref, meter.CLASSICAL)\n'
             '    stamp["reference_loops"] = meter.walk(reference, meter.boundaries(reader, ref), 35808, audit=True)\n'
             '    meter.require(stamp["reference_loops"] == 74023, "classical audit")\n'
             '    del reference\n')
    text = once(text, prior, '    check(reader, meter.READER)\n')
    # Preserve the source location for the original pin and support resolution.
    env = {"__name__": "lx_fresh_compose", "__file__": str(PREVIOUS / "build_hdbscan.py")}
    exec(compile(text, env["__file__"], "exec"), env)
    return env


def check_reader_inputs(wabt, base):
    lib, inc = wabt / "lib/libwabt.a", wabt / "include/wabt"
    manifest = base["meter"]
    base["check"](lib, manifest.LIB)
    base["check"](Path("/usr/bin/g++"), manifest.CXX)
    base["check"](PREVIOUS / "forest_marks.cpp", manifest.SOURCE)
    files = sorted(p for p in inc.rglob("*") if p.is_file())
    digest = hashlib.sha256(b"".join(
        f.relative_to(inc).as_posix().encode() + b"\0" +
        hashlib.sha256(f.read_bytes()).digest() for f in files)).hexdigest()
    if len(files) != 64 or digest != manifest.HEADERS:
        raise ValueError("different WABT headers")
    return lib, inc.parent


def main(a):
    root, sklearn, src, support, wabt, work, record = (p.resolve() for p in
        (a.root, a.sklearn, a.source, a.support, a.wabt, a.work, a.record))
    base = recipe()
    from build_helpers import MODULES, objects
    pins_file = PREVIOUS / "upstream-pins.json"
    base["check"](pins_file, "2457cb12424c6fc147488ab9f91157874545ec609a0aecf1422547b83b709fe9")
    pins = json.loads(pins_file.read_bytes())
    for n, pin in pins.items():
        base["check"](sklearn / n, pin["sha256"])
    lib, inc = check_reader_inputs(wabt, base)
    helpers, reader = work / "helpers", work / "forest_marks"
    base_work = work / "composed"
    inputs = base["link_inputs"](root, helpers, src, support, reader)
    stamp, sdk, cross, _, _, expected, *_, kernels, modules = inputs
    kernels["_umap_epoch"] = (HERE / "_umap_epoch.pyx").read_bytes()
    modules["_umap_epoch"] = "_umap_epoch"
    stamp.update(scope="umap057_hdbscan040_fresh", hdbscan_builder_sha256=HDB_SHA,
                 builder_sha256=sha(Path(__file__)), modules=list(modules.values()),
                 previous_reference_only=True, sklearn_manifest_sha256=sha(pins_file))
    stamp["kernels"]["_umap_epoch"] = UMAP_SHA
    if not a.build:
        print(json.dumps(dict(stamp, stage="inputs_only")))
        return
    if work.exists() or record.exists() or work == record:
        raise ValueError("fresh build and receipt directories required")
    if (shutil.disk_usage(work.parent).free < 256 * 1024**2 or
            shutil.disk_usage(record.parent).free < 1024**2):
        raise ValueError("insufficient workspace")
    record.mkdir()
    base["save"](record / "started.json", stamp)
    started = time.monotonic()
    try:
        work.mkdir()
        helpers.mkdir()
        base_work.mkdir()
        built = objects(root, sklearn, helpers, sdk, cross, pins, MODULES)
        if built.keys() != expected.keys():
            raise ValueError("unexpected helper object set")
        stamp["fresh_helper_objects"] = built
        stamp["helper_reference_matches"] = {n: v == expected[n] for n, v in built.items()}
        base["invoke"](["/usr/bin/g++", "-std=c++17", "-O1", "-I", inc,
                        PREVIOUS / "forest_marks.cpp", lib, "-o", reader], work)
        base["check"](reader, base["meter"].READER)
        base["build"](root, helpers, reader, base_work, record, inputs)
        if stamp["metered_bytes"] >= 32 * 1024**2:
            raise ValueError("module exceeds the archive cap")
    except Exception as error:
        stamp.update(status="FAIL", reason=type(error).__name__, detail=str(error)[:500])
        raise
    finally:
        stamp.update(elapsed_s=round(time.monotonic() - started, 3))
        base["save"](record / "link-result.json", stamp)
        print(json.dumps(stamp))
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "sklearn", "source", "support", "wabt", "work", "record"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--build", action="store_true")
    main(parser.parse_args())
