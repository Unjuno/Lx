"""Build the original and separately patched scikit-learn 1.6.1 startup ZIPs.

Input: a local upstream 1.6.1 checkout, or the exact historical source ZIP.
This script does not fetch, import the package, compile, link or run a guest.
"""
import argparse
import hashlib
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

LICENSE = "scikit_learn-1.6.1.dist-info/licenses/COPYING"
ORIGINAL = "e7aa61942c6fef186fcd44ab16bc919eb70bb41c845b57e28139ea3889b225b6"
PORTABLE = "aa1461d097ba1d187aa8f274e2b198185fae1ae434153c9a23829c74964c0275"

# Relative paths and Git blob IDs: https://github.com/scikit-learn/scikit-learn/tree/1.6.1
PINS = {
    "COPYING": "e1cd01d5845788ea1db826d10d37bb24e71d1bbb",
    "sklearn/__check_build/__init__.py": "e50f5b7ec512f2cbd9c55f48d06aac06bb902615",
    "sklearn/__init__.py": "34aaea702787cce1989eeca58272ebc901549b13",
    "sklearn/_config.py": "05549c88a9ddc896b67fe19ee2fe43ff443d31d0",
    "sklearn/_distributor_init.py": "d66d5d36955c1ca5debf5821e2a2f265ef1f98ed",
    "sklearn/base.py": "3343caa05ca02cc5de1b807a466ddbca54da0343",
    "sklearn/exceptions.py": "1c9162dc760f9e0e6975e4bfd33c7bc3da8b5373",
    "sklearn/externals/__init__.py": "97cda1858d5655b4179183372d271299298c62be",
    "sklearn/externals/_packaging/__init__.py": "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    "sklearn/externals/_packaging/_structures.py": "837e3a7946d70355b46606d20a4b6c0f038b0815",
    "sklearn/externals/_packaging/version.py": "0f1e5b833699c38690679515bb788820de4168b0",
    "sklearn/utils/__init__.py": "58bce9cfd6fe47314a1136cdc5b69eadb498c93c",
    "sklearn/utils/_array_api.py": "e8e0aa3db1fc050b9b1329970f36aa5218abe9ea",
    "sklearn/utils/_available_if.py": "b0da84189d1f3f40a24906ea6811ab436027051c",
    "sklearn/utils/_bunch.py": "a11e80e366135d181bb9f4b4c37639726f874588",
    "sklearn/utils/_chunking.py": "6cb5bb819cec7f49f43f26b207e0b61defb3b8db",
    "sklearn/utils/_estimator_html_repr.css": "0a8c277845cb14d269bccdbb0a6fd10b4a20c584",
    "sklearn/utils/_estimator_html_repr.py": "90a700a26ce9cb8d2283887b6e8fc07987c4f6a1",
    "sklearn/utils/_indexing.py": "6b4b4779db2697530c36c6a4e0e0e2edbd92fe96",
    "sklearn/utils/_joblib.py": "03c10397eea1c46346490de6d4d93757c56bb82c",
    "sklearn/utils/_mask.py": "da21c8e68b72d35b4ba907c47630502f7556c92f",
    "sklearn/utils/_metadata_requests.py": "cb2fb03050c39e2fc546c6da441618281d4c299d",
    "sklearn/utils/_missing.py": "daeb9ba68cc1cc0a73cb5f1ce19bd8eff13045b9",
    "sklearn/utils/_param_validation.py": "53c9eeee65af49a2d29bda16f0dbd7daf2f5fda9",
    "sklearn/utils/_set_output.py": "963e5e5bf6d77308112eca662f70da4f5550e7d5",
    "sklearn/utils/_show_versions.py": "cbdece30db326723de7a99fc7590b5748622e0b5",
    "sklearn/utils/_tags.py": "ffb654c83637b05a1e1c626b1fa9d1888afaea41",
    "sklearn/utils/class_weight.py": "899e0890e6da18358f2bded48785c523ca017a83",
    "sklearn/utils/deprecation.py": "35b9dfc8a47f6e3839f5ba10421afc7a847867d3",
    "sklearn/utils/discovery.py": "40d5b5f8cf7140a615a82cf0d121a3e31d2e6b1a",
    "sklearn/utils/extmath.py": "b4af090344d74b8193d495696fd51cc361a09ea9",
    "sklearn/utils/fixes.py": "56f18c98f44d1fa16314bb7a850f19c5694fbbee",
    "sklearn/utils/metadata_routing.py": "e9f86311a4a212ac48e3542574048f1f79fd5cfe",
    "sklearn/utils/parallel.py": "da7ad69ffc3bf20643cc56cd8386c388eeffbd91",
    "sklearn/utils/validation.py": "7b227be44b77d810ffb647294f4e68f5245c94d5",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(data, expected, label):
    if digest(data) != expected:
        raise ValueError(f"{label} SHA-256 mismatch: {digest(data)}")
    return data


def archive_path(name):
    return LICENSE if name == "COPYING" else name


def sources(source):
    if source.is_file():
        data = checked(source.read_bytes(), ORIGINAL, "input ZIP")
        with ZipFile(BytesIO(data)) as z:
            files = {p: z.read(archive_path(p)) for p in PINS}
    else:
        files = {p: (source / p).read_bytes() for p in PINS}
    for p, raw in files.items():
        blob = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
        if blob != PINS[p]:
            raise ValueError(f"wrong scikit-learn 1.6.1 source: {p}")
    return {archive_path(p): raw for p, raw in files.items()}


def pack(files, expected):
    output = BytesIO()
    with ZipFile(output, "w") as z:
        for path, data in sorted(files.items()):
            info = ZipInfo(path)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = ZIP_DEFLATED
            z.writestr(info, data, compresslevel=9)
    return checked(output.getvalue(), expected, "built ZIP")


def portable(files):
    out = dict(files)

    def replace(path, old, new):
        if out[path].count(old) != 1:
            raise ValueError(f"expected one exact replacement: {path}")
        out[path] = out[path].replace(old, new)

    # This subset never calls _mode. Keep its real dependency at the point of use.
    fixes = "sklearn/utils/fixes.py"
    replace(fixes, b"import scipy.stats\n", b"")
    replace(fixes, b"def _mode(a, axis=0):\n", b"def _mode(a, axis=0):\n    import scipy.stats\n\n")

    # Ask the package loader for the actual bundled CSS, not a host filesystem path.
    html = "sklearn/utils/_estimator_html_repr.py"
    replace(html, b"from pathlib import Path\n", b"from pkgutil import get_data\n")
    replace(
        html,
        b'    return Path(__file__).with_suffix(".css").read_text(encoding="utf-8")',
        b'    return get_data(__package__, "_estimator_html_repr.css").decode("utf-8")',
    )
    return out


def build(source, target):
    files = sources(source)
    archives = {
        "original-startup.zip": pack(files, ORIGINAL),
        "portable-startup.zip": pack(portable(files), PORTABLE),
    }
    target.mkdir(parents=True, exist_ok=False)
    for name, data in archives.items():
        with (target / name).open("xb") as f:
            f.write(data)
        print(digest(data), len(data), name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("new_directory", type=Path)
    args = parser.parse_args()
    build(args.source, args.new_directory)
