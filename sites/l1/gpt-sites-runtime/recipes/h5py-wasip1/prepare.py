"""Pinned source preflight and declarative plan; never invokes a tool."""
import argparse
import hashlib
import json
import os
import re
import stat
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
PROFILE_SHA256 = "d709ebd9d88852950640c92f4128cbb656bd06255d54b3e3835f60b36553950e"
RECIPE_SHA256 = "4f95579eba4873c0e80a0c22c8fbc564d4b75c8077fd24919b211d35e0ba6585"
MODULES = ("defs","_errors","_objects","_proxy","h5fd","h5z","h5","h5i","h5r",
           "utils","_selector","_conv","h5t","h5s","h5p","h5d","h5a","h5f",
           "h5g","h5l","h5o","h5ds","h5ac","h5pl")
LZF = ("lzf/lzf_filter.c","lzf/lzf/lzf_c.c","lzf/lzf/lzf_d.c")
CYTHON_MAIN = (
    "import sys,os; tool=sys.argv.pop(1); sys.path.insert(0,tool); "
    "import Cython; assert Cython.__version__=='3.0.12' and "
    "os.path.realpath(Cython.__file__).startswith(tool+'/'); "
    "from Cython.Compiler.Main import main; main(command_line=1)"
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def relative(name):
    p = PurePosixPath(name)
    require(not p.is_absolute() and name == p.as_posix() and p.parts
            and all(v not in ("", ".", "..") for v in p.parts)
            and "\\" not in name and "\x00" not in name, "unsafe relative path")
    return p


def fingerprint(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)


def verify_file(path, row):
    """Hash one exact regular file through an opened descriptor; no follow."""
    path = Path(os.path.abspath(path))
    require(path.is_absolute(), "absolute path required")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parts[1:-1]:
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = nxt
        leaf = path.name
        require(bool(leaf), "file name required")
        f = os.open(leaf, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=fd)
        try:
            before = os.fstat(f)
            require(stat.S_ISREG(before.st_mode) and before.st_size == row["bytes"],
                    "file type or size mismatch")
            sha = hashlib.sha256()
            git = hashlib.sha1(("blob %d\0" % before.st_size).encode("ascii"))
            total = 0
            while total < before.st_size:
                b = os.read(f, min(1 << 20, before.st_size - total))
                require(bool(b), "premature EOF")
                total += len(b)
                sha.update(b)
                git.update(b)
            require(os.read(f, 1) == b"", "file grew")
            require(fingerprint(before) == fingerprint(os.fstat(f))
                    == fingerprint(os.stat(leaf, dir_fd=fd, follow_symlinks=False)),
                    "file changed")
            require(sha.hexdigest() == row["sha256"], "SHA-256 mismatch")
            if "gitBlob" in row:
                require(git.hexdigest() == row["gitBlob"], "Git blob mismatch")
        finally:
            os.close(f)
    finally:
        os.close(fd)
    return total


def validate_profile(p, recipe):
    require(p["schema"] == "lx.h5py-wasip1.source-profile/v1", "profile schema")
    require(recipe["schema"] == "lx.portable-recipe/v1"
            and recipe["id"] == "h5py-wasip1"
            and recipe["target"] == "wasm32-wasip1"
            and recipe["stage"] == "source-preflight"
            and recipe["runnable"] is False and recipe["siteActivation"] is False,
            "recipe boundary")
    require(p["publicInputs"] == recipe["publicInputs"], "public input mismatch")
    s, q, e = p["source"], p["profile"], p["measuredEvidence"]
    require(tuple(q["modules"]) == MODULES and tuple(q["lzfStockRoles"]) == LZF,
            "role roster mismatch")
    for rows, count in ((s["h5pySelectedFiles"],86),(s["numpySelected"],4)):
        require(len(rows) == count and len({r["path"] for r in rows}) == count,
                "source roster mismatch")
        for r in rows:
            relative(r["path"])
            require(type(r["bytes"]) is int and 0 < r["bytes"] <= 2**20
                    and re.fullmatch("[0-9a-f]{64}", r["sha256"]), "source pin")
            if "gitBlob" in r:
                require(re.fullmatch("[0-9a-f]{40}", r["gitBlob"]), "Git pin")
    require(sum(r["bytes"] for r in s["h5pySelectedFiles"]) == 729463,
            "source aggregate")
    abi = q["targetABI"]
    require(q["target"] == "wasm32-wasip1" and abi["CHAR_BIT"] == 8
            and abi["NPY_BITSOF_LONGDOUBLE"] == 128
            and abi["NPY_COMPLEX256_equals_NPY_CLONGDOUBLE"] is True
            and abi["sizeof_npy_complex256"] == 32
            and abi["runtimeNumPyImported"] is False, "target ABI boundary")
    require(e["targetObjects"]["roles"] == 24
            and e["targetObjects"]["typedInitializers"] == 24
            and e["externalCallableCandidates"]["providerClosure"] is False
            and e["sourceGeneratedC"]["nativeRuntime"] is False, "evidence boundary")


def load_profile():
    raw = (HERE / "profile.json").read_bytes()
    manifest = (HERE / "recipe.json").read_bytes()
    require(len(raw) == 22344 and hashlib.sha256(raw).hexdigest() == PROFILE_SHA256,
            "profile pin mismatch")
    require(len(manifest) == 3020 and hashlib.sha256(manifest).hexdigest() == RECIPE_SHA256,
            "recipe pin mismatch")
    p, recipe = json.loads(raw), json.loads(manifest)
    validate_profile(p, recipe)
    return p


def verify_sources(p, h5py_source, numpy_declarations):
    totals = {}
    for label, root, rows in (
        ("h5py",h5py_source,p["source"]["h5pySelectedFiles"]),
        ("numpyDeclarations",numpy_declarations,p["source"]["numpySelected"]),
    ):
        count = sum(verify_file(Path(root).joinpath(*relative(r["path"]).parts), r)
                    for r in rows)
        totals[label] = {"files":len(rows),"bytes":count}
    return totals


def make_plan(p):
    q = p["profile"]
    flags = q["targetFlags"]
    include = [item for role in q["includeRoles"]
               for item in ("-I", "<" + role.split("/")[0] + ">" +
                            ("/" + role.split("/",1)[1] if "/" in role else ""))]
    prefix = ["<SDK>/bin/clang"] + flags + include
    sourcegen, dep, compile_c = [], [], []
    for role in MODULES:
        generated = "<GENERATED_C>/" + role + ".c"
        obj = "<FRESH_OBJECTS>/" + role + ".o"
        call = [CYTHON_MAIN if a.startswith("<load pinned") else
                a.replace("{module}", role) for a in q["sourceGeneration"]["cythonCommandTemplate"]]
        sourcegen.append({"role":role,"argv":call,
                          "cwd":"<FRESH_H5PY_WORKING_COPY>",
                          "requires":"measured target ABI and official binding inputs"})
        dep.append({"role":role,"argv":prefix + ["-M","-MT",obj,generated]})
        compile_c.append({"role":role,"argv":prefix + ["-MD","-MF",obj+".d","-c",generated,"-o",obj],
                          "requires":"same active dependency graph as successful -M"})
    lzf = []
    for i, role in enumerate(LZF):
        obj = "<FRESH_OBJECTS>/lzf_" + str(i) + ".o"
        lzf.append({"role":role,"argv":prefix + ["-MD","-MF",obj+".d","-c",
                                                "<H5PY_SOURCE>/"+role,"-o",obj],
                    "requires":"actual h5z register_lzf demand" if i == 0 else
                               "actual filter compression/decompression typed demand"})
    return {"schema":"lx.h5py-wasip1.declarative-plan/v1",
            "executed":False,
            "apiGeneration":{"cwd":"<FRESH_H5PY_WORKING_COPY>",
              "env":{"HDF5_VERSION":"1.14.6","HDF5_MPI":"OFF","H5PY_ROS3":"0",
                     "H5PY_DIRECT_VFD":"0","HDF5_INCLUDEDIR":"<HDF5_TARGET_INCLUDE>",
                     "HDF5_LIBDIR":"<HDF5_TARGET_LIB>"},
              "argv":["python3","-B","-c","import setup_configure,api_gen; api_gen.run()"],
              "requires":"verified target version and serial provider; stock fresh working copy"},
            "cython":sourcegen,"dependencyOnly":dep,"compileOnly":compile_c,"stockLZF":lzf,
            "link":None,"runtime":None,"siteActivation":False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action",required=True)
    sub.add_parser("plan")
    source = sub.add_parser("verify-source")
    source.add_argument("--h5py-source",required=True)
    source.add_argument("--numpy-declarations",required=True)
    archives = sub.add_parser("verify-archives")
    for name in ("h5py-archive","cython-wheel","cpython-archive","sdk-archive"):
        archives.add_argument("--"+name,required=True)
    args = parser.parse_args(argv)
    p = load_profile()
    if args.action == "plan":
        result = make_plan(p)
    elif args.action == "verify-source":
        result = verify_sources(p,args.h5py_source,args.numpy_declarations)
    else:
        paths = (args.h5py_archive,args.cython_wheel,args.cpython_archive,args.sdk_archive)
        result = {r["role"]:verify_file(path,r) for path,r in zip(paths,p["publicInputs"][:4])}
    print(json.dumps(result,sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
