"""Pin and link three original hdbscan 0.8.40 Cython kernels for LX.

Dry by default. --build uses a fresh scratch directory for generated files
and a separate fresh receipt directory. No guest is ever launched here.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
PINS = {
    "hdbscan_sources.py": "519b08d09216e4f9ee0749e46926491995939a871ed1d48972bf98a8bddd8770",
    "link-result.json": "e30341a77af21579a45b1474703f27e92abfd7406a0d559e2a18b64325a74c40",
    "build_forest.py": "4a6c4f7a70fc8ab2cbf3883bf8d51f1fe6432f4f36e390a8a14f3315b7fd6a3b",
    "meter_forest.py": "77b91ff9abfe2daa7ea0ac46e8cd86d854a5ad70c26e1f0406ff7f351415d59d",
    "build_helpers.py": "649d56ad7574d6d33939e9ee212b4582a5590522124f40c19d980e34b6e895a4",
    "forest_marks.cpp": "ce30a31df6e9ba66454b9bfec70236cfbf46c9b1534fa775a731d5c892adb48a",
}
for name, pin in PINS.items():
    if sha256((HERE / name).read_bytes()).hexdigest() != pin:
        raise ValueError("different helper: " + name)
sys.path.insert(0, str(HERE))
from build_helpers import (SUPPORT, TOOLS, MODULES, check, digest, invoke, save,
                           table_extension)
from build_forest import NUMPY, DECLS, NP_HEADERS, SHARED
from hdbscan_sources import MANIFEST, REF, sources, native
import meter_forest as meter


def link_inputs(root, classical, src, support, reader):
    for name, pin in SUPPORT.items():
        check(support / name, pin)
    sys.path.insert(0, str(support))
    from link_python import SDK, CROSS, LINKER, TABLE, verify_tools, resolve_recipe
    sdk, cross = root / SDK, root / CROSS
    verify_tools(root)
    for name, pin in TOOLS.items():
        check(root / name, pin)
    check(sdk / "clang", "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea")
    check(sdk / "llvm-nm", "54cfa94e7cbf1e4c13b7be58c4df63c7d1981f69898187f9e289e44ce8f135f0")
    check(sdk / "wasm-ld", LINKER)
    check(root / "l1-scipy-link/archives/scipy__cyutility.a", SHARED)
    table = root / "l1-scipy-link/inittab.c"
    check(table, TABLE)
    recipe = resolve_recipe(root)
    check(reader, meter.READER)
    check(classical / "metered.wasm", meter.CLASSICAL)
    # Reuse only the five scikit-learn helper modules needed for startup,
    # distances, metrics and validation. No clustering or SHAP objects.
    pins = json.loads((HERE / "link-result.json").read_bytes())["objects"]
    fixed = {n: pins[n] for n in [*(k + ".o" for k in MODULES), "MurmurHash3.o"]}
    for name, pin in fixed.items():
        check(classical / name, pin)
    inc = root / NUMPY / "_core/include"
    headers = sorted(f for f in inc.rglob("*") if f.is_file())
    h = sha256(b"".join(f.relative_to(inc).as_posix().encode() + b"\0" +
                        sha256(f.read_bytes()).digest() for f in headers))
    if len(headers) != 29 or h.hexdigest() != NP_HEADERS:
        raise ValueError("wrong NumPy headers")
    decls = {}
    for name, (path, pin) in DECLS.items():
        if name.startswith("numpy/"):
            check(root / path, pin)
            decls[name] = root / path
    kernels = native(sources(src))
    modules = {**MODULES, **{k: "hdbscan." + k for k in kernels}}
    manifest = dict(scope="hdbscan_040", guest_count=0, hosted=False, upstream=REF,
                    source_manifest_sha256=MANIFEST, modules=list(modules.values()),
                    builder_sha256=digest(Path(__file__)), helper_objects=fixed,
                    python_sources_sha256=PINS["hdbscan_sources.py"],
                    kernels={name: sha256(code).hexdigest() for name, code in kernels.items()},
                    recipe_inputs=312, numpy_headers_sha256=NP_HEADERS,
                    cython_utility_sha256=SHARED, reader_sha256=meter.READER,
                    reference_sha256=meter.CLASSICAL, meter_sha256=PINS["meter_forest.py"],
                    wasm_import_signatures_sha256=meter.IMPORTS)
    return manifest, sdk, cross, table, recipe, fixed, inc, decls, kernels, modules


def build(root, classical, reader, work, record, inputs):
    stamp, sdk, cross, table, recipe, fixed, inc, decls, kernels, modules = inputs
    src = work / "inputs"
    for name, path in decls.items():
        out = src / name
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, out)
        check(out, DECLS[name][1])
    (src / "hdbscan").mkdir()
    py = root / "tools/python/bin/python3"
    cython = root / "tools/pylib/bin/cython"
    env = dict(os.environ, PYTHONPATH=str(root / "tools/pylib"), PYTHONDONTWRITEBYTECODE="1")
    if invoke([py, "-B", "-c", "import Cython; print(Cython.__version__)"], work, env).strip() != b"3.3.0":
        raise ValueError("wrong Cython")
    cc = [sdk / "clang", "--target=wasm32-wasip1", "-Oz", "-g0", "-fno-openmp", "-U_OPENMP",
          "-ffunction-sections", "-fdata-sections", "-ffp-contract=off", "-DNDEBUG",
          "-ffile-prefix-map=" + str(root) + "=/wasi-python-build",
          "-ffile-prefix-map=" + str(work) + "=/lx-hdbscan",
          "-D_WASI_EMULATED_SIGNAL", "-D_WASI_EMULATED_PROCESS_CLOCKS",
          "-D_WASI_EMULATED_GETPID", "-DNPY_NO_SIGNAL",
          "-I" + str(cross), "-I" + str(root / "Python-3.15.2/Include"), "-I" + str(inc)]
    objects = {}
    for name, data in kernels.items():
        pyx = src / "hdbscan" / (name + ".pyx")
        pyx.write_bytes(data)
        check(pyx, stamp["kernels"][name])
        # Use upstream directives rather than overriding wraparound or cdivision.
        invoke([py, "-B", cython, "-3", "--no-docstrings", "--module-name", modules[name],
                "-I", src, "--shared=scipy._cyutility", "-o", name + ".c", pyx], work, env)
        obj = name + ".o"
        invoke([*cc, "-c", name + ".c", "-o", obj], work)
        symbols = invoke([sdk / "llvm-nm", "--defined-only", obj], work)
        if not any(line.split()[-2:] == [b"T", b"PyInit_" + name.encode()]
                   for line in symbols.splitlines()):
            raise ValueError("wrong init symbol")
        if any(s.startswith((b"omp_", b"__kmpc_", b"GOMP_"))
               for s in invoke([sdk / "llvm-nm", "-u", obj], work).split()):
            raise ValueError("unexpected OpenMP")
        objects[obj] = digest(work / obj)
    stamp["objects"] = objects
    save(record / "objects.json", stamp)
    (work / "register.c").write_bytes(table.read_bytes() + table_extension(modules))
    invoke([*cc, "-c", "register.c", "-o", "register.o"], work)
    compact = work / "compact.wasm"
    recipe[recipe.index("python.wasm")] = str(compact)
    pos = recipe.index("Modules/inittab.o")
    recipe[pos:pos+1] = ([work / "register.o"] + [classical / n for n in fixed] +
                         [work / n for n in objects])
    invoke([*recipe, "-Wl,--strip-all", "-Wl,--threads=1", "-Wl,--compress-relocations"], cross)
    stamp["compact_sha256"] = digest(compact)
    ref = classical / "metered.wasm"
    check(reader, meter.READER)
    reference = meter.pinned(ref, meter.CLASSICAL)
    stamp["reference_loops"] = meter.walk(reference, meter.boundaries(reader, ref), 35808, audit=True)
    meter.require(stamp["reference_loops"] == 74023, "classical audit")
    del reference
    code = meter.pinned(compact, stamp["compact_sha256"])
    count, _ = meter.num(meter.layout(code)[3][1])
    meter.require(30000 <= count <= 40000, "function count")
    marks = meter.boundaries(reader, compact)
    data = meter.walk(code, marks, count, audit=False)
    del code
    path = work / "metered.wasm"
    with path.open("xb") as f:
        f.write(data)
    loops = meter.walk(data, meter.boundaries(reader, path), count, audit=True)
    meter.require(loops > 500 and len(marks) == count + loops, "all function and loop sites required")
    subprocess.run(["node", "-e", "if(!WebAssembly.validate(require('node:fs').readFileSync(process.argv[1])))process.exit(1)",
                    path], check=True, timeout=30)
    check(path, meter.digest(data))
    stamp.update(functions=count, loops=loops, metered_bytes=len(data),
                 metered_sha256=meter.digest(data), memory=[640, 1536], status="PASS")


def main(a):
    root, classical, src, support, reader, work, record = (p.resolve() for p in
        (a.root, a.classical, a.source, a.support, a.reader, a.work, a.record))
    inputs = link_inputs(root, classical, src, support, reader)
    stamp = inputs[0]
    if not a.build:
        print(json.dumps(dict(stamp, stage="inputs_only")))
        return
    if work.exists() or record.exists() or work == record:
        raise ValueError("fresh work and receipt directories required")
    if (shutil.disk_usage(work.parent).free < 192 * 1024**2 or
            shutil.disk_usage(record.parent).free < 1024**2):
        raise ValueError("not enough space for work and receipts")
    record.mkdir()
    save(record / "started.json", stamp)
    start = time.monotonic()
    try:
        work.mkdir()
        build(root, classical, reader, work, record, inputs)
    except Exception as error:
        stamp.update(status="FAIL", reason=type(error).__name__)
        raise
    finally:
        stamp.update(elapsed_s=round(time.monotonic() - start, 3))
        save(record / "link-result.json", stamp)
        print(json.dumps(stamp))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "classical", "source", "support", "reader", "work", "record"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--build", action="store_true")
    main(parser.parse_args())
