# Original SymPy CAD cubic B-spline

Original SymPy 1.14.0 bspline_basis_set and symbolic differentiation
compute the position and tangent of a fixed 2D clamped nonuniform cubic
curve. The project returns every basis weight and derivative for all
five in-domain rational probes.

| Parameter | Position | Tangent |
| --- | --- | --- |
| 1/2 | (367/288, 227/144) | (103/48, 23/24) |
| 1 | (79/36, 29/18) | (19/12, −1/6) |
| 2 | (7/2, 2) | (7/6, 2/3) |
| 3 | (173/36, 43/18) | (19/12, −1/6) |
| 7/2 | (1649/288, 277/144) | (103/48, −49/24) |

The independent stdlib Fraction oracle uses Cox–de Boor recursion and
the degree-lowering derivative rule, verifies nonnegative basis
weights and partition of unity, and separately evaluates exact
four-point one-sided cubic derivatives with step 1/64. The sides
agree at both simple interior knots. The application refuses the
fixed decreasing-knot vector and the outside-domain parameter −1;
endpoint evaluation or arbitrary CAD input is outside this profile.

One ordinary offline LX project claim and run, physical stop observed,
two identical read-only recoveries, exit 0 and empty stderr.
299,551,128 of 650M fuel under unchanged 96 MiB. The 947-byte saved
stdout is byte-identical to genuine host SymPy. No executable or
hosted deployment is part of this evidence.

`python pack-project.py` reconstructs the exact admitted input.
To independently recheck the saved result without running a guest:

```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"],end="")' > recovered.json
python oracle.py recovered.json
```

START: `012dfa11c38fb5b9c899613440f0bc8dd3999e92d91800e3a8910df4abb9a607`.
Terminal: `0234d1c08e9d17bfcf46a1c2f91b955a156f0311c118c02ff150dd20465e28b2`.
Stdout: `2f18b74cd36a111197149a88f63842f2a86cc9bc545e3574c8f97be1bbddf88e`.
