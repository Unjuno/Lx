"""Rebuild the two measured CVXPY import slices from an offline v1.6.5 checkout."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from difflib import unified_diff
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

# cvxpy/cvxpy 855923ca93d8d28342e2c6340bdbe3790981198f (v1.6.5)
PREFIX = """cvxpy __init__ error settings
cvxpy/atoms __init__ atom
cvxpy/atoms/affine __init__ add_expr affine_atom binary_operators
cvxpy/constraints __init__ cones constraint exponential finite_set nonpos power psd second_order utilities zero
cvxpy/cvxcore __init__
cvxpy/cvxcore/python __init__ canonInterface cppbackend cvxcore
cvxpy/expressions __init__ cvxtypes expression leaf variable
cvxpy/expressions/constants __init__ callback_param constant parameter
cvxpy/interface __init__ base_matrix_interface matrix_utilities
cvxpy/interface/numpy_interface __init__ matrix_interface ndarray_interface sparse_matrix_interface
cvxpy/lin_ops __init__ canon_backend lin_constraints lin_op lin_utils
cvxpy/reductions/solvers/qp_solvers osqp_qpif
cvxpy/utilities __init__ canonical coo_array_compat deterministic grad key_utils linalg performance_utils scopes shape sign versioning
cvxpy/utilities/cpp __init__
cvxpy/utilities/cpp/sparsecholesky __init__"""
SOURCE_SET = "138d87496265654f57b7050041abdddad053f42c11b3a6d8d57b3b8eaebcb702"
ARCHIVE = "3a8dae84c8fef523bdcf67eaf1c9be7c31966b2b4fe3d60cdd177889bce5ffb7"


PATCH_SOURCE = "5956f99709598cb0908bc8ca705799b195aff3277a3c1c64bc535a26d5d9404d"
PATCH_ARCHIVE = "a5aa349b94dd6175955ae10f6eabe215b5b307d407bb699abfe6ad040b8d6410"


def build(root, lazy=False):
    names = ["LICENSE", "setup/versioning.py"]
    for line in PREFIX.splitlines():
        folder, *modules = line.split()
        names.extend(f"{folder}/{module}.py" for module in modules)
    if lazy:
        names.extend(p.relative_to(root).as_posix() for p in (root / "cvxpy/atoms").rglob("*.py")
                     if "tests" not in p.relative_to(root).parts)
        names.append("cvxpy/utilities/power_tools.py")
    files = {name: (root / name).read_bytes() for name in sorted(set(names))}
    digest = sha256()
    for name, raw in files.items():
        digest.update(name.encode() + b"\0" + sha256(raw).digest())
    if digest.hexdigest() != (PATCH_SOURCE if lazy else SOURCE_SET):
        raise ValueError("source set differs from the pinned CVXPY release")
    # Match the upstream release template without running the build system.
    template = files.pop("setup/versioning.py").decode().split('cnt = """', 1)[1].split('"""')[0]
    files["cvxpy/version.py"] = (template % dict(
        version="1.6.5", full_version="1.6.5", git_revision="Unknown",
        commit_count="Unknown", isrelease="True")).encode()
    if lazy:
        name = "cvxpy/lin_ops/canon_backend.py"
        old = files[name].decode()
        imp = "from scipy.signal import convolve\n"
        call = "            return convolve(lhs, x)\n"
        new = old.replace(imp, "").replace(call, "            " + imp + call)
        diff = "".join(unified_diff(old.splitlines(True), new.splitlines(True),
                                    fromfile="a/" + name, tofile="b/" + name))
        if diff != Path(__file__).with_name("lazy-convolve.patch").read_text():
            raise ValueError("unexpected port diff")
        files[name] = new.encode()
    data = BytesIO()
    with ZipFile(data, "w") as out:
        for name, raw in sorted(files.items()):
            out.writestr(ZipInfo(name), raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    if sha256(data.getvalue()).hexdigest() != (PATCH_ARCHIVE if lazy else ARCHIVE):
        raise ValueError("archive differs; check Python and zlib versions")
    return data.getvalue()


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4) or (len(sys.argv) == 4 and sys.argv[3] != "--lazy"):
        sys.exit("usage: build_prefix.py CVXPY_CHECKOUT OUTPUT_ZIP [--lazy]")
    archive = build(Path(sys.argv[1]), len(sys.argv) == 4)
    with Path(sys.argv[2]).open("xb") as stream:
        stream.write(archive)
    print(sha256(archive).hexdigest(), len(archive))
