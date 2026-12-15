"""Offline oracle for fixed L1 stdout only. Does not attest a job or submit code."""
import hashlib
import json
import sys

MAX_BYTES = 4000
EXPECTED = {
    # AND: both singleton interventions yield zero, so each gets half the gain.
    "tree_attribution": {"baseline": 0, "phi": [0.5, 0.5], "pred": [0, 0, 0, 1]},
    # Each group has squared distances 1, 1, 2 to its centroid.
    "fixed_clusters": {"centers": [[-3.0, 0.0], [3.0, 0.0]], "labels": [0, 0, 0, 1, 1, 1], "sse": 8.0},
    # Projection of the unconstrained minimizer onto [0, 1], after rounding.
    "bounded_optimum": [[0.25, 5.0], [1.0, 6.0]],
}


def validate(case, raw):
    """Require the exact deterministic JSON line including its final newline."""
    if case not in EXPECTED:
        raise ValueError("unknown fixture")
    expected = json.dumps(EXPECTED[case], sort_keys=True, separators=(",", ":")) + "\n"
    if raw != expected.encode("ascii"):
        raise ValueError("wrong numerical output or incomplete capture")
    return hashlib.sha256(raw).hexdigest()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: check_science.py CASE < raw-stdout")
    try:
        digest = validate(sys.argv[1], sys.stdin.buffer.read(MAX_BYTES + 1))
    except ValueError as exc:
        sys.exit(f"FAIL: {exc}")
    print(f"PASS: numerical stdout only; sha256={digest}")
