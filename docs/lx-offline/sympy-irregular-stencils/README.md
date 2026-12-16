# Original SymPy irregular-grid derivative stencils

Original SymPy 1.14.0 finite_diff_weights generates exact rational
coefficients for first and second derivatives at zero on two fixed,
mirrored five-point grids. This is a bounded data-only fixture, not
arbitrary expression evaluation or a claim of broad runtime coverage.

| Nodes | Order | Weights in node order | Signed moments (5, 6) |
| --- | --- | --- | --- |
| −2, −1, 0, 2, 4 | 1 | 1/6, −16/15, 3/4, 1/6, −1/60 | −16, −48 |
| −2, −1, 0, 2, 4 | 2 | 1/12, 8/15, −1, 5/12, −1/30 | −24, −104 |
| −4, −2, 0, 1, 2 | 1 | 1/60, −1/6, −3/4, 16/15, −1/6 | −16, 48 |
| −4, −2, 0, 1, 2 | 2 | −1/30, 5/12, −1, 8/15, 1/12 | 24, −104 |

The independent Python Fraction oracle checks degrees 0–4 of
sum(w_i*x_i^k); on five distinct nodes these constraints uniquely
identify the stencil. It derives the signed degree-5 and degree-6
moments separately from the nodal polynomial and its multiple by x.
If the nodes are offsets scaled by h, the moments contribute to the
approximation-minus-exact Taylor error as M_k h^(k-d) f^(k)(0)/k!
for derivative order d. These are algebraic checks, not measurement-error
guarantees.

One ordinary offline LX project job, CPython 3.15.2, immutable original
START and terminal, physical stop observed, two identical read-only
recoveries of the same job and manifest, exit 0, empty stderr. Used
229,012,209 of 650M fuel under the unchanged 96 MiB cap. Saved stdout
(252 bytes) is identical to upstream SymPy on the host. No binaries,
runtime changes or Sites deployment.

Rebuild the exact admitted ZIP with `python pack-project.py`.
Independently verify the saved result without replaying a guest:

```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"],end="")' > recovered.json
python oracle.py recovered.json
```

START: `fbb74ef730c10217ab2cf09266dca8b670b8bd6a21d69af53dcbd705a8b5302f`.
Terminal: `0ce2b9f2cc39b01658a43109f3ee104fdbaf31f127cc46318f8039b475ddb4b7`.
Stdout: `f52eac62a200b49796dabcac67a3ad442563cae47b9b750c2d177f13a34f5968`.
