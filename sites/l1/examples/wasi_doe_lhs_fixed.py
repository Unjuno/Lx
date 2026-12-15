"""Exact classic LHS for the fixed historical 8-by-3 MT19937 test, not a pyDOE3 module."""

from hashlib import sha256
import json
import numpy as np

EXPECTED_SHA = "d9eaa362e54cdb8ac670e774e0cf2e34330467286eeb6c918a21becd17678efe"


def classic_lhs_fixture():
    rng = np.random.RandomState(4)
    # This fixed eight-stratum grid has exact binary boundaries. Draw all
    # 24 offsets first, then permute the stratified values independently per column.
    offsets = rng.random_sample((8,3))
    strata = (np.arange(8, dtype=np.float64)[:,None] + offsets) / 8
    matrix = np.column_stack(tuple(strata[rng.permutation(8),j] for j in range(3)))
    if matrix.shape != (8,3) or not np.isfinite(matrix).all() or not (
        (matrix >= 0) & (matrix < 1)
    ).all():
        raise ValueError("invalid hypercube coordinates")
    indices = np.floor(matrix * 8).astype(np.int64)
    if any(sorted(indices[:,j].tolist()) != list(range(8)) for j in range(3)):
        raise ValueError("missing or duplicate strata")
    raw = matrix.astype("<f8", copy=False).tobytes(order="C")
    digest = sha256(raw).hexdigest()
    if len(raw) != 192 or digest != EXPECTED_SHA:
        raise ValueError("numeric values differ from the pinned legacy RNG fixture")
    return {"shape":[8,3],"seed":4,"rows":matrix.tolist(),
            "f64le_bytes":len(raw),"f64le_sha256":digest}


if __name__ == "__main__":
    print(json.dumps(classic_lhs_fixture(), sort_keys=True, separators=(",", ":"),
                     allow_nan=False))
