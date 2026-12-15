"""Build an isolated dense HDBSCAN 0.8.40 port; no network, native loader or JIT."""
import ast
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent


def inputs(root):
    pins = json.loads((HERE / "sources.json").read_bytes())
    sources = {}
    for path, pin in pins["files"].items():
        raw = (root / path).read_bytes()
        if (sha1(b"blob %d\0" % len(raw) + raw).hexdigest() != pin["git_blob"] or
                sha256(raw).hexdigest() != pin["sha256"]):
            raise ValueError(f"source mismatch: {path}")
        sources[path] = raw.decode("utf-8")
    return sources


def blocks(src, names):
    """Select top-level Cython definitions from the exact pinned source only."""
    sections = re.split(r"(?m)(?=^cp?def )", src)
    found = []
    for section in sections:
        m = re.match(r"cp?def [^(\n]*?\b(\w+) *\(", section)
        if m and m[1] in names:
            found.append((m[1], section.rstrip()))
    if [name for name, _ in found] != names:
        raise ValueError("definition selection differs")
    return "\n\n".join(body for _, body in found)


def plain(src):
    """Replace typed declarations, casts and array views; retain algorithm loops."""
    # Pointers alias their own arrays, not externally supplied memory.
    src = re.sub(r"\(<np\.(?:double|intp)_t\[[^>\n]+\]> \(\s*"
                 r"<np\.(?:double|intp)_t \*> ([\w.]+)\.data\)\)", r"\1", src)
    src = re.sub(r"\(<np\.(?:double|intp)_t \*> ([\w.]+)\.data\)", r"\1", src)
    src = re.sub(r"(?m)<np\.intp_t> ([^\n]+)$", r"int(\1)", src)
    src = re.sub(r"(?m)<double> ([^\n]+)$", r"float(\1)", src)
    src = src.replace("cdef class ", "class ")
    # Remove uninitialised C local declarations. Preserve initialised values.
    src = re.sub(r"(?m)^ +cdef [^\n(]*? (?=[*_\w])[*\w, ]+\n", "", src)
    src = re.sub(r"(?m)^( +)cdef np\.intp_t (\w+ = )", r"\1\2", src)
    # Strip function signature types only, never execution statements.
    def signature(match):
        header = re.sub(r"(?:np\.(?:ndarray(?:\[[^]]+\])?|intp_t|double_t)|"
                        r"list|set|tuple|void|dict) +", "", match[2])
        return match[1] + "def " + header
    src = re.sub(r"(?m)^( *)cp?def ([^(\n]*\([^:]*\):)", signature, src)
    return src


def module(src):
    link = src["hdbscan/_hdbscan_linkage.pyx"]
    tree = src["hdbscan/_hdbscan_tree.pyx"]
    reach = src["hdbscan/_hdbscan_reachability.pyx"]
    public = src["hdbscan/hdbscan_.py"]
    link_defs = ["mst_linkage_core", "UnionFind", "label", "single_linkage"]
    tree_defs = ["bfs_from_hierarchy", "condense_tree", "compute_stability",
                 "bfs_from_cluster_tree", "max_lambdas", "TreeUnionFind",
                 "do_labelling", "get_probabilities", "get_stability_scores",
                 "recurse_leaf_dfs", "get_cluster_tree_leaves", "traverse_upwards",
                 "epsilon_search", "get_clusters"]
    entry = next(n for n in ast.parse(public).body if getattr(n, "name", "") == "_tree_to_labels")
    chunks = [
        "# Modified for LX: HDBSCAN 0.8.40 dense-only NumPy port. See LICENSE and sources.json.",
        "# Leland McInnes, Steve Astels, John Healy. BSD-3-Clause.",
        "import numpy as np\nINFTY = np.inf",
        reach[reach.index("def mutual_reachability("):reach.index("cpdef sparse_mutual")],
        plain(blocks(link, link_defs)), plain(blocks(tree, tree_defs)),
        ast.get_source_segment(public, entry),
        (HERE / "fit_dense.py").read_text(encoding="utf-8"),
    ]
    body = "\n\n".join(chunks) + "\n"
    ast.parse(body)
    return body


def build(root, project):
    src = inputs(root)
    with ZipFile(project, "x") as out:
        for name, raw in (("LICENSE", src["LICENSE"].encode("utf-8")),
                          ("sources.json", (HERE / "sources.json").read_bytes()),
                          ("lx_dense.py", module(src).encode("utf-8"))):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            out.writestr(info, raw)
    print(project.name, project.stat().st_size, sha256(project.read_bytes()).hexdigest())


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
