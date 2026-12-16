# Original ASE minimum image in skew periodic cells and slabs

Verified original ASE 3.25.0 public `ase.geometry.find_mic` on one
triclinic cell and three displacements under both fully periodic and
slab conditions. It uses the same official wheel and local offline WASI
runtime as [ASE Argon](../ase-argon-project/). Hosted Sites and the rest
of ASE are outside this proof.

| Input displacement (Å) | Fully periodic shortest image (Å) | Slab shortest image (Å) |
| --- | --- | --- |
| (3.822, 0.49, 0) | (0.022, -0.51, 0) | (0.022, -0.51, 0) |
| (0.1, 0.2, 4.9) | (-0.1, 0.1, -1.1) | (0.1, 0.2, 4.9) |
| (8.12, -0.17, 6.3) | (-0.08, -0.27, 0.3) | (0.12, -0.17, 6.3) |

Independent minima use integer milliångström components: the zero-image
L1 norm bounds the optimum's Euclidean norm. Therefore each residual
Cartesian component is at most this bound in absolute value. For the
triangular cell, back-substituting z, then y, then x yields finite
integer limits for every possible optimum. The independent enumeration
uses exact squared lengths and verifies a strict next-candidate gap in
each box. This does not depend on ASE's Minkowski reduction. The first
input's fractional coordinates (0.49, 0.49, 0) illustrate why per-axis
rounding alone is not valid in a skew cell. Coordinates and lengths
match the independent result within 1.847e-15 Å and 8.883e-16 Å,
respectively.

This ordinary project had one claim, exit 0, observed stop, and two
equal read-only result lookups. Guest used 148,155,222 of 650M fuel,
under the unchanged 96 MiB cap, and ran in 1.488 s. Exact input
and all retained receipts are checked in as text.
`python pack.py >mic.json` reconstructs the pinned input archive.
No repeat guest is required to verify the recovered result:

```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"], end="")' > recovered.json
node oracle.mjs recovered.json
```

Project: `9dfe03fbe48e576e59bb4f45694445721698282d0529db8f3bc1a3799ad9a736`.
START: `4e6caac5e7a4cf3c8aa3db2d7df9274913dc2bb1bd034baa428c788cc462a8ac`.
Terminal: `e1de59c52e47456d5aad20d75294c3e183279e750e3ae70f87cfbe22f4617079`.
Stdout: `7d9f3be2a429121b58f7b33df5014b140916abe6ec601c20717137217ec7aa8a`.
No runtime, binaries or Sites changed.
