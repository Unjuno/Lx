"""Source closure for hdbscan 0.8.40's dense, precomputed, generic path."""
from hashlib import sha1, sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REF = "f0285287a62084e3a796f3a34901181972966b72"
MANIFEST = "6350bbbca081d671b597220d1b457b94d7607b0859cb187439f9889946b6957e"


def sources(root):
    raw = (HERE / "hdbscan-pins.json").read_bytes()
    if sha256(raw).hexdigest() != MANIFEST:
        raise ValueError("wrong hdbscan manifest")
    src = {}
    for name, pin in json.loads(raw).items():
        data = (root / name).read_bytes()
        if (sha256(data).hexdigest() != pin["sha256"] or
                sha1(b"blob %d\0" % len(data) + data).hexdigest() != pin["git_blob"]):
            raise ValueError(name)
        src[name] = data
    return src


def lines(data, *ranges):
    seq = data.splitlines(keepends=True)
    return b"".join(b"".join(seq[a-1:b]) for a, b in ranges)


def native(src):
    # No tree-metric vector variant, KD/Ball trees, sparse or prediction utilities.
    # Preserve upstream Cython directives; in particular wraparound must not
    # be globally disabled because get_clusters uses node_list[-1].
    return {
        "_hdbscan_tree": src["hdbscan/_hdbscan_tree.pyx"],
        "_hdbscan_linkage": lines(src["hdbscan/_hdbscan_linkage.pyx"],
                                  (1, 11), (13, 54), (175, None)),
        "_hdbscan_reachability": lines(src["hdbscan/_hdbscan_reachability.pyx"],
                                       (1, 10), (16, 61)),
    }


def python(src):
    def keep(*ranges):
        return lines(src["hdbscan/hdbscan_.py"], *ranges)
    # All numeric stages are from upstream; drop unused import-heavy dispatch
    # and reject unsupported settings instead of emulating them.
    text = (
        keep((1, 9), (11, 11), (13, 15), (20, 22), (24, 31)) +
        b"from ._hdbscan_reachability import mutual_reachability\n" +
        keep((58, 105)) +
        b'    if metric != "precomputed" or issparse(X):\n'
        b'        raise ValueError("dense precomputed distances only")\n'
        b'    distance_matrix = X.copy()\n' +
        keep((133, 171), (408, 414), (516, 536)) +
        b'    if (metric != "precomputed" or algorithm != "generic" or issparse(X)\n'
        b'            or core_dist_n_jobs != 1 or not np.isfinite(X).all() or kwargs):\n'
        b'        raise ValueError("dense finite serial precomputed generic jobs only")\n' +
        keep((703, 775), (899, 917), (1138, 1207)) +
        b'        if (self.metric != "precomputed" or self.algorithm != "generic" or issparse(X)\n'
        b'                or self.prediction_data or self.branch_detection_data):\n'
        b'            raise ValueError("unsupported fit options")\n'
        b'        check_precomputed_distance_matrix(X)\n'
        b'        clean_data = X\n' +
        keep((1236, 1252), (1274, 1275)))
    return {
        "hdbscan/__init__.py": b"from .hdbscan_ import HDBSCAN\n",
        "hdbscan/hdbscan_.py": text,
        "hdbscan/LICENSE.txt": src["LICENSE"],
    }
