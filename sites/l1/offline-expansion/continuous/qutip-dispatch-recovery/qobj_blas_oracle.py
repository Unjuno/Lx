"""Standard-library exact oracle: read the captured offline stdout on stdin."""
import json
import sys

matrix = [[[1., 2.], [3., -4.]], [[5., 6.], [7., -8.]]]
column = [[[1., 2.]], [[5., 6.]], [[3., -4.]], [[7., -8.]]]
operator = ["oper", [2, 2], [[2], [2]], matrix]
stack = ["operator-ket", [4, 1], [[[2], [2]], [1]], column]
expected = ["5.2.0", operator, stack, operator]
actual = json.load(sys.stdin)
if not isinstance(actual, list) or len(actual) != len(expected):
    raise SystemExit("invalid guest record")
for name, got, want in zip(("version", "input", "stack", "roundtrip"), actual, expected):
    if json.dumps(got, allow_nan=False) != json.dumps(want):
        raise SystemExit(name + " mismatch")
print("Qobj C-order vector and inverse match the exact oracle")
