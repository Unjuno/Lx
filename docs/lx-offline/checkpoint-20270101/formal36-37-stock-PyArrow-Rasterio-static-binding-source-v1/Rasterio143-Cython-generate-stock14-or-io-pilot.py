#!/usr/bin/env python3
"""Create the 14 real Rasterio 1.4.3 Cython sources for a future WASIp1 build.

Generation only: no wheel, host GDAL discovery, native compilation or link.
Run in a selected bounded, owner-only actor over authenticated input trees.
Cython 3.3.0 is an explicit CP315 compatibility candidate, outside the
stock pyproject Cython ~=3.0.2 lock. Actual generation/ABI tests are required.
"""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

sys.dont_write_bytecode = True
ROLES = [
  [
    "_base",
    "rasterio/_base.pyx",
    0,
    46518,
    "8562b7d4705b66308a1a98646cd7380055098332"
  ],
  [
    "_io",
    "rasterio/_io.pyx",
    0,
    90628,
    "37b2193362f0c3baeae4edbf4e1481f1a547ad0d"
  ],
  [
    "_features",
    "rasterio/_features.pyx",
    0,
    27282,
    "0621d5b0359dc829ced26646d16183e9e5eb7e74"
  ],
  [
    "_env",
    "rasterio/_env.pyx",
    0,
    14865,
    "1b1953043b1736f197a2496a9e93d3d63ffe4e3d"
  ],
  [
    "_warp",
    "rasterio/_warp.pyx",
    1,
    61054,
    "ace77c84182226a450fe19d293f4fb93bc921a28"
  ],
  [
    "_fill",
    "rasterio/_fill.pyx",
    1,
    1709,
    "a29670be800f562c32c6644a847e3e79863e6b1a"
  ],
  [
    "_err",
    "rasterio/_err.pyx",
    0,
    9266,
    "45992f0bc5436939038ca870ae120b13a9b458eb"
  ],
  [
    "_example",
    "rasterio/_example.pyx",
    0,
    804,
    "339ba7772d4abefdcc26357f662aed75acb2b01b"
  ],
  [
    "_version",
    "rasterio/_version.pyx",
    0,
    2172,
    "17df508704501d0fad2f1f7cadfbcea3a76fd2d4"
  ],
  [
    "crs",
    "rasterio/crs.pyx",
    0,
    33725,
    "45075d5def80ca082bcfe0513de362cefeb91674"
  ],
  [
    "shutil",
    "rasterio/shutil.pyx",
    0,
    7290,
    "26a43041a70a5056482996d22a13ac5be5674007"
  ],
  [
    "_transform",
    "rasterio/_transform.pyx",
    0,
    13047,
    "d280c8adf288615b72d4ffee4baee19364c3a56d"
  ],
  [
    "_filepath",
    "rasterio/_filepath.pyx",
    1,
    8820,
    "2c57b9150c24c1bb340da6f0901091a948f727db"
  ],
  [
    "_vsiopener",
    "rasterio/_vsiopener.pyx",
    0,
    20224,
    "bce31cb370fa6d28324581ea7e3d116b886b32c2"
  ]
]
SETUP_SHA = "885ccdcb5ed1b7039d55484856572287f10ec1a967056600674fd2f6900f873f"
PYPROJECT_SHA = "085493f97158951ce9e93daceecab4fb7c8cefcfea2ef1126326624e65245a52"
CTE = {"CTE_GDAL_MAJOR_VERSION": 3, "CTE_GDAL_MINOR_VERSION": 9,
       "CTE_GDAL_PATCH_VERSION": 3}

def need(value, reason):
    if not value:
        raise RuntimeError(reason)

def path_text(p):
    s = str(p)
    need(re.fullmatch(r"[A-Za-z0-9_./+-]+", s) is not None, "unsupported path spelling")
    return s

def directory(value):
    p = Path(value)
    need(p.is_absolute() and p.resolve(strict=True) == p and p.is_dir(), "canonical input directory required")
    path_text(p)
    return p

def regular(p):
    path_text(p)
    need(p.resolve(strict=True) == p and stat.S_ISREG(p.lstat().st_mode), "canonical regular file required")
    return p

def pin(p, git=False):
    p = regular(p)
    before = p.stat()
    h = hashlib.sha256()
    g = hashlib.sha1(usedforsecurity=False) if git else None
    if g:
        g.update(("blob %d\0" % before.st_size).encode("ascii"))
    total = 0
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
            if g:
                g.update(chunk)
            total += len(chunk)
    after = p.stat()
    fields = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns")
    need(total == before.st_size and all(getattr(before, x) == getattr(after, x) for x in fields), "file changed")
    return {"bytes": total, "sha256": h.hexdigest(), **({"git": g.hexdigest()} if g else {})}

def allow_under(path, roots):
    p = regular(path.resolve(strict=True))
    need(any(p.is_relative_to(root) for root in roots), "dependency outside selected source/tool material")
    return p

def stock_roster(root):
    need(pin(root / "setup.py")["sha256"] == SETUP_SHA, "stock setup.py mismatch")
    need(pin(root / "pyproject.toml")["sha256"] == PYPROJECT_SHA, "stock pyproject mismatch")
    tree = ast.parse((root / "setup.py").read_text(encoding="utf-8"))
    candidates = [x.value for x in ast.walk(tree) if isinstance(x, ast.Assign)
                  and len(x.targets) == 1 and isinstance(x.targets[0], ast.Name)
                  and x.targets[0].id == "extensions"]
    need(len(candidates) == 1 and isinstance(candidates[0], ast.List), "stock extension list missing")
    seen = []
    for item in candidates[0].elts:
        need(isinstance(item, ast.Call) and isinstance(item.func, ast.Name)
             and item.func.id == "Extension" and len(item.args) == 2
             and len(item.keywords) == 1 and item.keywords[0].arg is None
             and isinstance(item.keywords[0].value, ast.Name), "unexpected stock extension expression")
        name, sources = [ast.literal_eval(x) for x in item.args]
        opts = item.keywords[0].value.id
        need(name.startswith("rasterio.") and isinstance(sources, list) and len(sources) == 1
             and opts in ("ext_options", "cpp_ext_options"), "stock extension shape")
        seen.append([name.split(".")[-1], sources[0], int(opts == "cpp_ext_options")])
    need(seen == [row[:3] for row in ROLES], "whole 14-role stock roster mismatch")
    for _, src, _, size, git in ROLES:
        p = pin(root / src, git=True)
        need(p["bytes"] == size and p["git"] == git, "exact upstream pyx mismatch: " + src)

def get_actual_depfile(c_file, cwd, roots):
    dep = regular(Path(str(c_file) + ".dep"))
    body = dep.read_text(encoding="utf-8")
    prefix = os.path.relpath(c_file, cwd) + ": \\\n  "
    need(body.startswith(prefix) and body.endswith("\n"), "Cython depfile format")
    parts = body[len(prefix):-1].split(" \\\n  ")
    need(parts and all(x and not any(c.isspace() or c in "\\:" for c in x) for x in parts), "unsupported depfile spelling")
    paths = sorted({str(allow_under((cwd / x) if not Path(x).is_absolute() else Path(x), roots)) for x in parts})
    need(len(paths) == len(parts), "duplicate resolved dependency path")
    return dep, paths

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rasterio-source", required=True)
    ap.add_argument("--numpy-pxd-root", required=True,
                    help="Authenticated source directory containing the actual numpy package .pxd files")
    ap.add_argument("--numpy-target-include", required=True)
    ap.add_argument("--gdal-target-include", required=True)
    ap.add_argument("--python-target-include", required=True)
    ap.add_argument("--python-target-config-include", required=True)
    ap.add_argument("--build-dir", required=True)
    ap.add_argument("--io-pilot-only", action="store_true",
                    help="Generate only the genuine _io role, not a full binding")
    args = ap.parse_args()
    root = directory(args.rasterio_source)
    np_src = directory(args.numpy_pxd_root)
    np_inc = directory(args.numpy_target_include)
    gd_inc = directory(args.gdal_target_include)
    py_inc = directory(args.python_target_include)
    py_cfg = directory(args.python_target_config_include)
    need(not os.environ.get("CYTHON_COVERAGE"), "coverage variant not selected")
    need(sys.version_info.major == 3, "host Python 3 required")
    stock_roster(root)
    for p in (np_inc / "numpy/arrayobject.h", np_inc / "numpy/ndarraytypes.h",
              gd_inc / "gdal.h", gd_inc / "gdal_version.h",
              py_inc / "Python.h", py_cfg / "pyconfig.h"):
        regular(p)
    np_pxd_candidates = [np_src / "numpy/__init__.pxd", np_src / "numpy/__init__.cython-30.pxd"]
    np_pxd = [regular(p) for p in np_pxd_candidates if p.is_file()]
    need(np_pxd, "selected actual NumPy source .pxd absent")
    out = Path(args.build_dir)
    need(out.is_absolute() and out.parent.resolve(strict=True) == out.parent
         and not os.path.lexists(out), "new canonical build directory required")
    path_text(out)
    source_roots = (root, np_src, np_inc, gd_inc, py_inc, py_cfg)
    need(not any(out.is_relative_to(p) or p.is_relative_to(out) for p in source_roots),
         "generated output overlaps selected input trees")
    import Cython
    import setuptools
    from setuptools.extension import Extension
    from Cython.Build import cythonize
    from Cython.Build.Dependencies import create_dependency_tree
    need(Cython.__version__ == "3.3.0", "selected Cython version mismatch")
    cython_root = directory(str(Path(Cython.__file__).resolve(strict=True).parent))
    need(not out.is_relative_to(cython_root) and not cython_root.is_relative_to(out),
         "generated output overlaps generator")
    out.mkdir()
    os.chdir(root)
    includes = [str(np_inc), str(gd_inc), str(py_cfg), str(py_inc)]
    selected_roles = [r for r in ROLES if r[0] == "_io"] if args.io_pilot_only else ROLES
    ext = []
    for short, source, cpp_opts, _, _ in selected_roles:
        flags = ["-Wno-unused-parameter", "-Wno-unused-function"]
        if cpp_opts:
            flags.append("-std=c++11")
        # Source distutils directives still determine the actual C/C++ mode,
        # as in stock setup.py. Target link flags are deliberately not fabricated.
        ext.append(Extension("rasterio." + short, [source],
                             include_dirs=includes.copy(), define_macros=[],
                             extra_compile_args=flags))
    generated = cythonize(ext, quiet=True, compile_time_env=CTE,
                          language_level=3, include_path=[str(root), str(np_src)],
                          build_dir=str(out), depfile=True, force=True,
                          nthreads=0, cache=False, exclude_failures=False)
    expected_names = ["rasterio." + r[0] for r in selected_roles]
    need(len(generated) == len(selected_roles) and sorted(x.name for x in generated) == sorted(expected_names),
         "selected generated stock role roster mismatch")
    gen = {x.name: x for x in generated}
    roots = (root, np_src, cython_root)
    tree = create_dependency_tree()
    results = []
    dependency_pins = {}
    for short, src, cpp_opts, _, _ in selected_roles:
        name = "rasterio." + short
        obj = gen[name]
        need(len(obj.sources) == 1, "additional generated source requires explicit review")
        c_file = regular(Path(obj.sources[0]).resolve(strict=True))
        need(c_file.is_relative_to(out) and c_file.suffix in (".c", ".cpp"),
             "generated C/C++ outside owned output")
        need((obj.language == "c++") == (c_file.suffix == ".cpp"), "actual generated language mismatch")
        dep, paths = get_actual_depfile(c_file, root, roots)
        tree_paths = sorted({str(allow_under((root / x) if not Path(x).is_absolute() else Path(x), roots))
                             for x in tree.all_dependencies(src)})
        need(paths == tree_paths and str(root / src) in paths, "depfile != actual Cython dependency tree")
        if short == "_io":
            need(any(str(p) in paths for p in np_pxd), "actual _io NumPy source .pxd not rejoined")
        props = {}
        for key in ("include_dirs", "define_macros", "undef_macros", "extra_compile_args",
                    "library_dirs", "libraries", "runtime_library_dirs", "extra_link_args",
                    "extra_objects", "depends"):
            props[key] = list(getattr(obj, key, None) or [])
        for path in paths:
            if path not in dependency_pins:
                dependency_pins[path] = pin(Path(path))
        results.append({"module": name, "source": src,
                        "generated": str(c_file), "body": pin(c_file),
                        "language": "CXX" if c_file.suffix == ".cpp" else "C",
                        "depfile": str(dep), "depfilePin": pin(dep),
                        "cythonDependencies": paths,
                        "actualExtensionProperties": props})
    schema = ("LX_Rasterio143_Cython_io_pilot_only_v1" if args.io_pilot_only
              else "LX_Rasterio143_Cython_generation_only_v1")
    receipt = {"schema": schema, "pilotOnly": args.io_pilot_only,
               "hostPython": sys.version, "cython": Cython.__version__,
               "setuptools": setuptools.__version__, "compileTimeEnv": CTE,
               "stockLockDeviation": "Cython 3.3.0 outside stock ~=3.0.2; actual compatibility not presumed",
               "targetIncludeRoots": includes, "actualRoles": results,
               "uniqueCythonDependencyPins": dependency_pins,
               "noNativeCompileLinkOrGuest": True}
    with (out / "rasterio-cython-roles.json").open("x", encoding="utf-8") as f:
        json.dump(receipt, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")

if __name__ == "__main__":
    main()
