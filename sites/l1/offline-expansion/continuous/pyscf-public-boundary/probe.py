"""Passive PySCF 2.8.0 boundary audit for one exact archived LX WASI profile.

No package import, subprocess, compilation, WebAssembly instantiation or I/O
outside the supplied checked-out sources and archived runtime inputs.
"""
import ast
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import struct
import sys
import tomllib
import zipfile

TAG = "acfb757507f6697074cba1999da5376965d3f2d2"
UPSTREAM = {
    "pyscf/__init__.py": "63cd54a4f9fd4ac97826c5814167d938aaa14356",
    "pyscf/__config__.py": "8c1779e60a5e47e5dc5fe6e062e7c0256cb4dec4",
    "pyscf/lib/__init__.py": "4e5449115687a4b8374b6a734606060a38ea7171",
    "pyscf/lib/numpy_helper.py": "3b4a5e531f61d455fd4dd56718d51abed0b0dacb",
    "pyscf/lib/misc.py": "2f19f4450766681b78985648992a6947513a09d0",
    "pyscf/lib/np_helper/CMakeLists.txt": "f21615e8cc9804dcf6a5e542a269fcd9c28b4343",
    "pyscf/lib/gto/CMakeLists.txt": "2bdfebfb43120b3affee107701898455a6275cc2",
    "pyscf/gto/moleintor.py": "6072e89f0cbaa515356b102cee982d9a16c0215d",
    "pyproject.toml": "f1c1a0783f1bc683ed3052ee2c1590b544205aa8",
    "pyscf/symm/cg.py": "1db33b67cd95b6edeaf2b8d90068d0c15c865597",
}
PROFILE = {
    "wasm": "bb878c60818deec9fc1fccbba1879b1a72ace341633ad28131740086095d2066",
    "zip_gz": "31fcbe2afc2f6297c52b00c71664528c99466ecded448b739b980f2175ffe559",
    "zip": "1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362",
    "loader": "4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5",
    "config_c": "a57b52e557edd104ed56c313005fe380906ebc265a6437c85015a16f8974fd30",
    "setup_stdlib": "92746ab21e6db55c06364d94f6f79b5f2db4c548aa203aaa282a038e4aeac9a6",
    "libpython": "951f3346912a5c3cf5b46e6671a9ee36818c84435742f54088e6405327cba475",
    "libdl": "eca3a69d4b765c8074a7a24b23a0a32d2cab294a75443b4f5d57ac3445644ac1",
    "stdlib_ctypes": "0169e7476bd22f9d4c4f502219f1f0e6ba8ca963e3a7aa2401af6aefcaa71fbf",
    "numpy_ctypeslib": "739bd4529aa07a4f02f59a3464aad2f537dec1d4c9ce99d52f7be6845c1a0142",
    "ctypes_shim_init": "ede1fbdbafc8255586bc4c65e1d445daf937741863b266143a2faf0d442285d8",
    "ctypes_shim_types": "66b0d4baa95e222b428e3f10b3d45ccd274e7c072129019b7783c41f107b3d93",
    "ctypes_shim_init_pyc": "e5f0042470acaea2c4015a6a24a79df80b73fcad9291996ec192af34ea57af77",
    "ctypes_shim_types_pyc": "fb4beb09ff1ef78f30f6ede5e631e30dd3b45e56bf1ad882fde23952f1d3420b",
    "archive_recipe_70": "2a96fc7d6d5f1d1322f8f823ee48eca487c9c93b1168cef7599850046ed3fec3",
}


def check(test, detail):
    if not test:
        raise ValueError(detail)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path, key):
    data = path.read_bytes()
    check(sha(data) == PROFILE[key], "archive hash: " + key)
    return data


def gitfiles(root):
    result = {}
    for path, digest in UPSTREAM.items():
        raw = (root / path).read_bytes()
        key = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
        check(key == digest, "upstream Git blob: " + path)
        result[path] = raw.decode()
    return result


def top_import(tree, name, member=None):
    for n in tree.body:
        if isinstance(n, ast.Import) and member is None and any(i.name == name for i in n.names):
            return n.lineno
        if isinstance(n, ast.ImportFrom) and n.module == name and any(
                member is None or i.name == member for i in n.names):
            return n.lineno
    raise ValueError("not an eager import: " + name)


def load_for(tree, receiver, filename):
    for n in tree.body:
        if (isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
                and ast.unparse(n.value.func) == receiver and len(n.value.args) == 1
                and isinstance(n.value.args[0], ast.Constant) and n.value.args[0].value == filename):
            return n.lineno
    raise ValueError("not an eager load: " + filename)


def parse_ar_symbols(raw):
    check(raw.startswith(b"!<arch>\n") and raw[8:24].strip() == b"/"
          and raw[66:68] == b"`\n", "GNU 32-bit archive index")
    nbytes = int(raw[56:66])
    count = struct.unpack_from(">I", raw, 68)[0]
    first_name, stop = 72+4*count, 68+nbytes
    check(first_name <= stop <= len(raw), "bad archive symbol index")
    names = raw[first_name:stop].split(b"\0")
    check(len(names) > count and all(names[:count]) and not any(names[count:]), "bad archive symbols")
    return set(names[:count])


def read_u32(raw, start):
    value = 0
    for i in range(5):
        check(start+i < len(raw), "truncated Wasm LEB")
        byte = raw[start+i]
        value |= (byte & 127) << (i*7)
        if byte < 128:
            check(value <= 0xffffffff, "Wasm size overflow")
            return value, start+i+1
    raise ValueError("Wasm LEB too large")


def read_name(raw, start):
    length, begin = read_u32(raw, start)
    end = begin + length
    check(end <= len(raw), "truncated Wasm name")
    return raw[begin:end].decode(), end


def wasm_metadata(raw):
    check(raw[:8] == b"\x00asm\x01\x00\x00\x00", "not core Wasm v1")
    position, imports, custom = 8, None, []
    while position < len(raw):
        section = raw[position]
        size, start = read_u32(raw, position+1)
        position = start+size
        check(position <= len(raw), "truncated Wasm section")
        if section == 0:
            name, end = read_name(raw, start)
            check(end <= position, "custom section name overrun")
            custom.append(name)
        if section != 2:
            continue
        check(imports is None, "duplicate import section")
        imports = []
        count, cursor = read_u32(raw, start)
        check(count <= 64, "unexpected import count")
        for _ in range(count):
            module, cursor = read_name(raw, cursor)
            name, cursor = read_name(raw, cursor)
            check(cursor < position and raw[cursor] == 0, "non-function host import")
            _, cursor = read_u32(raw, cursor+1)
            imports.append((module, name))
        check(cursor == position, "import section length")
    check(imports is not None and len(imports) == 42, "unexpected archived imports")
    return imports, custom


def audit(upstream, archive, runtime):
    sources = gitfiles(upstream)
    top, lib, numbers, misc, ints = (ast.parse(sources[p]) for p in (
        "pyscf/__init__.py", "pyscf/lib/__init__.py", "pyscf/lib/numpy_helper.py",
        "pyscf/lib/misc.py", "pyscf/gto/moleintor.py"))
    eager = {
        "pyscf.__init__ delegates lib": top_import(top, "pyscf", "lib"),
        "pyscf.lib.__init__ delegates numpy_helper": top_import(lib, "pyscf.lib", "numpy_helper"),
        "pyscf.lib.numpy_helper imports ctypes": top_import(numbers, "ctypes"),
        "pyscf.lib.numpy_helper delegates misc": top_import(numbers, "pyscf.lib", "misc"),
        "pyscf.lib.misc imports h5py": top_import(misc, "h5py"),
        "pyscf.lib.numpy_helper loads libnp_helper": load_for(numbers, "misc.load_library", "libnp_helper"),
        "pyscf.gto.moleintor loads libcgto": load_for(ints, "lib.load_library", "libcgto"),
    }
    check(list(eager.values()) == [97, 24, 23, 26, 39, 38, 29], "upstream eager import order")
    misc_loader = next(node for node in misc.body if isinstance(node, ast.FunctionDef)
                       and node.name == "load_library")
    np_loads = [n.lineno for n in ast.walk(misc_loader) if isinstance(n, ast.Call)
                and ast.unparse(n.func) == "numpy.ctypeslib.load_library"]
    check(sorted(np_loads) == [97, 105], "NumPy loader route")
    eager["pyscf.lib.misc delegates NumPy native loader"] = min(np_loads)
    native_targets = ("pyscf/lib/np_helper/CMakeLists.txt", "pyscf/lib/gto/CMakeLists.txt")
    check("add_library(np_helper SHARED" in sources[native_targets[0]]
          and "target_link_libraries(np_helper ${BLAS_LIBRARIES}" in sources[native_targets[0]],
          "native np_helper/BLAS build")
    check("add_library(cgto SHARED" in sources[native_targets[1]]
          and "target_link_libraries(cgto cint np_helper" in sources[native_targets[1]],
          "native libcgto integral backend")
    metadata = tomllib.loads(sources["pyproject.toml"])
    check("h5py>=2.7" in metadata["project"]["dependencies"], "declared h5py dependency")

    tools = archive / "upstream-src/build"
    cpy = tools / "Python-3.15.2"
    build = cpy / "cross-build/wasm32-wasip1"
    config = load(build/"Modules/config.c", "config_c")
    setup = load(build/"Modules/Setup.stdlib", "setup_stdlib")
    ct = load(cpy/"Lib/ctypes/__init__.py", "stdlib_ctypes")
    np_ct = load(tools/"numpy-2.5.4/numpy/ctypeslib/_ctypeslib.py", "numpy_ctypeslib")
    origin = archive/"upstream-src"
    shim_init = load(origin/"recipes/ctypes_stand_in/__init__.py", "ctypes_shim_init")
    shim_types = load(origin/"recipes/ctypes_stand_in/_types.py", "ctypes_shim_types")
    archive_recipe = load(origin/"scripts/steps/70_zip.sh", "archive_recipe_70")
    check(b"ctypes_stand_in/__init__.py=ctypes/__init__.py" in archive_recipe
          and b"ctypes_stand_in/_types.py=ctypes/_types.py" in archive_recipe,
          "archived recipe stand-in mappings")
    check(all(word in shim_init for word in (b'"POINTER"', b'"CDLL"', b'"cdll"'))
          and b"cdll = LibraryLoader(CDLL)" in shim_types
          and re.search(rb"class CDLL:\s+def __init__\([^\n]+\n\s+raise OSError\(_MSG\)", shim_types),
          "shim permits names, not native CDLL calls")
    symbols = parse_ar_symbols(load(build/"libpython3.15.a", "libpython"))
    dll = parse_ar_symbols(load(tools/"tools/wasi-sdk-34.0-x86_64-linux/share/wasi-sysroot/lib/wasm32-wasip1/libdl.a", "libdl"))
    check(b'{"_csv", PyInit__csv}' in config and b'{"zlib", PyInit_zlib}' in config
          and b'{"_ctypes",' not in config and b"PyInit__ctypes" not in config,
          "missing built-in ctypes registration")
    check(re.search(rb"(?m)^#_ctypes _ctypes/", setup) is not None and
          b"PyInit__ctypes" not in symbols and {b"PyInit__csv", b"PyInit_zlib"} <= symbols,
          "compiled _ctypes absence, positive controls")
    check({b"dlopen", b"dlsym"} <= dll, "WASI libdl symbols")
    # The archived CPython 3.15 source uses lazy-import syntax unavailable
    # to host Python 3.11/3.12; inspect this exact insertion lexically.
    eager["unused stock CPython ctypes imports missing _ctypes"] = next(
        i for i, line in enumerate(ct.decode().splitlines(), 1)
        if line == "from _ctypes import Union, Structure, Array")
    check(eager["unused stock CPython ctypes imports missing _ctypes"] == 9, "ctypes import route")
    check(b"return ctypes.cdll[libpath]" in np_ct and b"load_library = _dummy" in np_ct,
          "NumPy ctypes behavior")

    loader = load(runtime/"site-wasi-runtime.mjs", "loader")
    check(b"['lib-dynload',new Directory([])]" in loader and
          b"x.module!=='wasi_snapshot_preview1'" in loader, "archive loader isolation")
    wasm = load(archive/"l1-scipy-special-sizeopt-abi.metered.wasm", "wasm")
    imports, custom = wasm_metadata(wasm)
    check(all(m == "wasi_snapshot_preview1" and n not in {"dlopen", "dlsym"} for m,n in imports)
          and not set(custom).intersection({"dylink", "dylink.0"}), "guest link surface")
    stubs = [name for name in ("dlopen", "dlsym") if (name+" not implemented").encode() in wasm]
    check(stubs == ["dlopen", "dlsym"], "final-binary native loader stubs")

    zip_bytes = load(archive/"research-integrated-scipy.zip.gz", "zip_gz")
    with gzip.GzipFile(fileobj=BytesIO(zip_bytes)) as g:
        library = g.read(32*1024*1024+1)
    check(sha(library) == PROFILE["zip"], "stdlib ZIP hash")
    with zipfile.ZipFile(BytesIO(library)) as z:
        names = set(z.namelist())
        wrapped_init = z.read("ctypes/__init__.pyc")
        wrapped_types = z.read("ctypes/_types.pyc")
    check(sha(wrapped_init) == PROFILE["ctypes_shim_init_pyc"]
          and sha(wrapped_types) == PROFILE["ctypes_shim_types_pyc"]
          and b"ctypes is unavailable on wasm32-wasi" in wrapped_init,
          "exact archive packaged the ctypes stand-in")
    actual = {name: any(x.split("/")[0] in {name, name+".py", name+".pyc"} or
                        Path(x).name.startswith(name+".") for x in names)
              for name in ("pyscf", "h5py", "_ctypes", "libnp_helper", "libcgto", "libcint")}
    check(not any(actual.values()) and {"ctypes/__init__.pyc", "numpy/ctypeslib/_ctypeslib.pyc"} <= names,
          "stdlib archive presence")
    return {
        "scope": "offline archived sparse WASI, static inspection only, default configuration",
        "status": "blocked_static", "guest_calls": 0, "public_pyscf_executed": False,
        "pyscf_tag": TAG, "pyscf_git_blobs_checked": len(sources),
        "pinned_archive_sha256": PROFILE,
        "eager_source_lines": eager,
        "installed_package_in_archive": actual,
        "bare_profile_missing": "pyscf",
        "first_evidenced_missing_dependency_if_pyscf_sources_supplied": "h5py",
        "ctypes_resolution": "archived stand-in supports imports and names; CDLL raises OSError",
        "native_ctypes_initializer_available": False,
        "native_shared_loading_supported": False,
        "required_shared_loader_route": "libnp_helper -> numpy.ctypeslib.load_library -> ctypes.cdll",
        "gto_follow_on": "libcgto links libcint and np_helper",
        "python_symbol_controls_present": ["PyInit__csv", "PyInit_zlib"],
        "python_ctypes_initializer_present": False,
        "exact_wasm_host_imports": len(imports), "exact_wasm_native_stub_strings": stubs,
        "previous_cg_spin_component_proof_preserved": True,
    }


if __name__ == "__main__":
    check(len(sys.argv) == 4, "usage: probe.py PYSCF_CHECKOUT ARCHIVED_PREFLIGHT WASI_RUNTIME")
    print(json.dumps(audit(*(Path(s) for s in sys.argv[1:])), sort_keys=True, separators=(",", ":")))
