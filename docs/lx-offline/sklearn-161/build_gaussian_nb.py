"""Package a genuine GaussianNB candidate, without importing the estimator."""
import argparse
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_startup as startup

PROJECT = "d8695681057c9e2ee4752c458574fd53fef834eb56f2adf89f14450a357216e8"
EXTRA = {
    "sklearn/naive_bayes.py": "0bb2daab25d0b43f584527e6a588cb567fa92bbd",
    "sklearn/utils/multiclass.py": "8bdcca3197d1aac0a25d0d92be21c0da500df19b",
    "sklearn/utils/_unique.py": "0234058a92df49ca84772f567863c0e5203372b8",
}


def defer_preprocessing(raw):
    # The three preprocessing imports are only used by other, discrete classifiers.
    # Keep those real imports at their call sites. No stand-in implementations.
    def replace(old, new, count=1):
        nonlocal raw
        if raw.count(old) != count:
            raise ValueError(f"unexpected 1.6.1 call site: {old!r}")
        raw = raw.replace(old, new)

    replace(b"from .preprocessing import LabelBinarizer, binarize, label_binarize\n", b"")
    for statement, name, spaces, count in (
        (b"Y = label_binarize(y, classes=self.classes_)", b"label_binarize", 8, 1),
        (b"labelbin = LabelBinarizer()", b"LabelBinarizer", 8, 1),
        (b"X = binarize(X, threshold=self.binarize)", b"binarize", 12, 2),
    ):
        indent = b" " * spaces
        replace(indent + statement, indent + b"from .preprocessing import " + name
                + b"\n\n" + indent + statement, count)
    return raw


def build(source, target):
    original = startup.sources(source)
    startup.pack(original, startup.ORIGINAL)
    files = startup.portable(original)
    startup.pack(files, startup.PORTABLE)
    for path, blob in EXTRA.items():
        raw = (source / path).read_bytes()
        if hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() != blob:
            raise ValueError(f"wrong scikit-learn 1.6.1 input: {path}")
        if path == "sklearn/naive_bayes.py":
            patched = defer_preprocessing(raw)
            def bodies(code):
                return code[code.index(b"class _BaseNB("):code.index(b"class _BaseDiscreteNB(")]
            if bodies(raw) != bodies(patched):
                raise ValueError("modified reference or classifier implementation")
            raw = patched
        files[path] = raw
    data = startup.pack(files, PROJECT)
    if len(data) > 256 * 1024:
        raise ValueError("project mount too large")
    with target.open("xb") as f:
        f.write(data)
    print(startup.digest(data), len(data), target.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="local scikit-learn 1.6.1 source root")
    parser.add_argument("target", type=Path, help="new ZIP file")
    args = parser.parse_args()
    build(args.source, args.target)
