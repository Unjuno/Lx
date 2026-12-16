"""Package the upstream SHAP 0.47.2 sklearn regression path alongside LX forests.

Data-only job. Unsupported maskers, JIT, serialization, alternate backends,
interactive plots and the Explanation object are intentionally omitted.
"""
import argparse
import ast
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pack_forest import lx, package as forest_package

PINS = {
    "shap/explainers/_tree.py": "a896a226726785e83f240a64d45564fda31fa7a1b96314740290a06e85d67bc2",
    "shap/explainers/_explainer.py": "3f42bbd37b09ce5f6a97e18820bf37530a98ad4a9330c0a0a0906c1d3333049e",
    "shap/utils/_general.py": "92e8d616549bfdc457f0bae713de049a3ba8211ee22337689742fa2fa624097e",
    "shap/utils/_warnings.py": "3204305af3d1b1a4fa532c1b68e8ec5d331c02add9f6d6a1772f39ff0ee47c16",
    "shap/links.py": "cdc3e05026e2ff2eb862bb2bb528775d0f8e6d4483bd0c228a59ce12622f6f22",
    "shap/utils/_exceptions.py": "bd582f1e9866db4bb2d35f10a699d85576e648a3a7f3038ba5678316e910ef7a"
}
LICENSE = "cf5c26305c632e5451b6eed7e0964a36c4cec1102f0c6467db063b3483a19127"


def pull(source, *ranges):
    lines = source.splitlines(keepends=True)
    return b"".join(b"".join(lines[a-1:b]) for a, b in ranges)


def modules(root):
    src = {k: lx.load(root / k, v) for k, v in PINS.items()}
    tree = src["shap/explainers/_tree.py"]
    # Keep the tree-path-dependent NumPy input and scalar raw regression
    # dispatch, including SingleTree, dense packing, native additivity and
    # prediction. Eliminate rather than emulate unsupported integrations.
    narrow = (
        pull(tree, (1, 2), (7, 10), (18, 25), (27, 28), (31, 35), (41, 90),
             (105, 138)) +
        b'        if data is not None or model_output != "raw" or feature_perturbation not in ("auto", "tree_path_dependent"):\n'
        b'            raise ValueError("raw regression with no background only")\n' +
        pull(tree, (217, 224), (227, 230)) +
        b'        self.data = data\n' +
        pull(tree, (247, 249), (273, 274)) +
        b'        self.data_missing = None\n' +
        pull(tree, (276, 290)) +
        lx.replace_one(pull(tree, (320, 327)), b"elif hasattr", b"if hasattr") +
        pull(tree, (434, 440), (444, 499)) +
        b'        if approximate or y is not None or not check_additivity or from_call:\n'
        b'            raise ValueError("exact, additive values only")\n' +
        pull(tree, (545, 548), (620, 651), (670, 702), (833, 859),
             (876, 930)) +
        lx.replace_one(pull(tree, (948, 965)), b"elif safe_isinstance", b"if safe_isinstance") +
        pull(tree, (1435, 1489), (1515, 1590), (1594, 1651), (1697, 1719),
             (1965, 1988)))
    base = (b"from .. import links\n\nclass Explainer:\n" +
            pull(src["shap/explainers/_explainer.py"], (26, 37), (86, 88)) +
            b'        if masker is not None:\n            raise ValueError("no maskers")\n'
            b'        self.masker = masker\n' +
            pull(src["shap/explainers/_explainer.py"], (162, 167)))
    general = pull(src["shap/utils/_general.py"], (1, 1), (6, 6), (8, 8),
                   (18, 33), (207, 262))
    result = {
        "shap/LICENSE.txt": lx.load(root / "shap/LICENSE", LICENSE),
        "shap/__init__.py": b'from .explainers._tree import TreeExplainer\n',
        "shap/explainers/__init__.py": b'"""Tree regression path only."""\n',
        "shap/explainers/_tree.py": narrow,
        "shap/explainers/_explainer.py": base,
        "shap/links.py": pull(src["shap/links.py"], (6, 10), (12, 17)),
        "shap/utils/__init__.py": general,
        "shap/utils/_warnings.py": src["shap/utils/_warnings.py"],
        "shap/utils/_exceptions.py": src["shap/utils/_exceptions.py"],
    }
    for name, code in result.items():
        if name.endswith(".py"):
            ast.parse(code, name)
    return result


def package(classical, dependencies, data, root):
    with ZipFile(BytesIO(forest_package(classical, dependencies, data, root))) as z:
        members = {k: z.read(k) for k in z.namelist()}
    members.update(modules(root))
    # Emit the same trained estimator's fit witness and attribution matrix.
    # Pack binary64s so 24 predictions + 48 attributions + bias fit stdout.
    before = b'    return dict(model="forest", sklearn=sklearn.__version__,\n                predictions=predictions.tolist(),\n                witness=base64.b64encode(witness).decode("ascii"))\n'
    after = b'''    import shap
    if not sys.modules["shap.explainers._tree"].__file__.startswith("/work/project.zip/"):
        raise RuntimeError("expected the pinned TreeExplainer source")
    if shap._cext.__spec__.origin != "built-in":
        raise RuntimeError("expected the original static SHAP kernel")
    width = len(job["train"][0])
    n = min(len(job["queries"]), 16, 48 // width)
    e = shap.TreeExplainer(model)
    v = e.shap_values(np.asarray(job["queries"][:n], dtype=np.float64))
    if v.shape != (n, width) or not np.isfinite(v).all():
        raise ValueError("invalid SHAP output")
    values = np.concatenate((predictions, np.ravel(e.expected_value), v.ravel()))
    return dict(model="tree_api", sklearn=sklearn.__version__,
                values=base64.b64encode(values.astype("<f8").tobytes()).decode("ascii"),
                witness=base64.b64encode(witness).decode("ascii"))
'''
    members["lx_model.py"] = lx.replace_one(members["lx_model.py"], before, after)
    ast.parse(members["lx_model.py"])
    return lx.encode(members)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "classical", "dependencies", "job"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--output", type=Path, help="save to a new project ZIP file")
    args = parser.parse_args()
    z = package(args.classical, args.dependencies, args.job.read_bytes(), args.root)
    if args.output:
        with args.output.open("xb") as file:
            file.write(z)
    print(json.dumps(dict(bytes=len(z), sha256=sha256(z).hexdigest(),
                          members=len(ZipFile(BytesIO(z)).namelist()), guest_count=0)))
