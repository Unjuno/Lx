"""The fixed pyDOE3 1.0.4 two-factor Cartesian design, without that package."""

from hashlib import sha256
from itertools import product
import json
import struct

EXPECTED_SHA = "4e09fca913200e58ebba20334e6c1fa560fd1b11601874406853613a7637f8a7"


def full_factorial_fixture():
    # Product makes its last range fastest; the old design makes factor 0 fastest.
    rows = [[float(a), float(b)] for b, a in product(range(3), range(2))]
    raw = b"".join(struct.pack("<2d", *row) for row in rows)
    digest = sha256(raw).hexdigest()
    if len(rows) != 6 or len(raw) != 96 or digest != EXPECTED_SHA:
        raise ValueError("factorial design differs from pinned pyDOE3 reference")
    return {"shape":[6,2],"rows":rows,"f64le_bytes":len(raw),"f64le_sha256":digest}


if __name__ == "__main__":
    print(json.dumps(full_factorial_fixture(), sort_keys=True, separators=(",", ":")))
