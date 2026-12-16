"""Extract the pinned UMAP 0.5.7 dense serial kernels; no Numba shim."""
import ast
import hashlib
import json
import sys
from pathlib import Path

SCOPE = {
    "umap/umap_.py": ("smooth_knn_dist", "compute_membership_strengths",
                      "make_epochs_per_sample"),
    "umap/layouts.py": ("clip", "rdist", "_optimize_layout_euclidean_single_epoch"),
    "umap/utils.py": ("fast_knn_indices", "tau_rand_int"),
}


def extract(root, manifest):
    parts = ["import numpy as np\n", "SMOOTH_K_TOLERANCE = 1e-5\n",
             "MIN_K_DIST_SCALE = 1e-3\n", "NPY_INFINITY = np.inf\n"]
    for path, identity in manifest.items():
        raw = (root / path).read_bytes()
        blob = b"blob %d\x00" % len(raw) + raw
        if (hashlib.sha256(raw).hexdigest() != identity["sha256"] or
                hashlib.sha1(blob).hexdigest() != identity["git_blob"]):
            raise ValueError("wrong upstream source: " + path)
        if path not in SCOPE:
            continue
        code = raw.decode("utf8")
        lines = code.splitlines(keepends=True)
        funcs = {node.name: node for node in ast.parse(code).body
                 if isinstance(node, ast.FunctionDef)}
        for name in SCOPE[path]:
            f = funcs[name]
            body = "".join(lines[f.lineno - 1:f.end_lineno]) + "\n"
            body = body.replace("numba.prange(", "range(")
            if name == "tau_rand_int":
                # Upstream return signature i4 truncates to signed int32.
                original = "return state[0] ^ state[1] ^ state[2]"
                if body.count(original) != 1:
                    raise ValueError("unexpected signed RNG return")
                body = body.replace(original, "return ((int(state[0] ^ state[1] ^ state[2]) + 2**31) % 2**32) - 2**31")
            elif name == "rdist":
                # Upstream explicitly accumulates in float32 via local types.
                body = body.replace("result = 0.0", "result = np.float32(0.)")
            if "numba." in body:
                raise ValueError("unhandled Numba dependency")
            parts.extend(("\n# From " + path + "\n", body))
    source = "".join(parts)
    ast.parse(source)
    return source


if __name__ == "__main__":
    root = Path(sys.argv[1])
    pins = json.loads(Path(__file__).with_name("umap-057-pins.json").read_bytes())
    sys.stdout.write(extract(root, pins))
