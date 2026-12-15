# Machine-readable LX v70 workload catalog: 28 examples

[`catalog-v70-28.json`](catalog-v70-28.json) describes 28 examples and
29 hosted jobs in the [immutable 26be4bae matrix](https://github.com/Unjuno/Lx/blob/26be4baede494e92d504079175428e8bba0f5523/sites/l1/examples/README.md).
The [19-example baseline](CATALOG.md) and [24-example extension](CATALOG-24.md)
are separate snapshots. This edition keeps the same data schema. It is not
an executable, an access grant, a credential or blanket Linux/API parity.

Four new cases use the built-in runtime only. They require no upload,
external executor or optional package registration.

| Added case | Runtime imports | Fixed check |
| --- | --- | --- |
| Closed two-level evolution | Python standard library | σz expectation [1,−1], unit norms, and the analytical midpoint. No QuTiP solver API. |
| Full factorial design | Python standard library | 6 ordered rows for levels [2,3]; 96 canonical binary bytes. |
| Classic Latin hypercube | NumPy 2.5.4 | Seed 4 gives all 24 coordinates and eight distinct strata per column; 192 canonical binary bytes. No pyDOE3 import. |
| Gaussian and numeric derivative | NumPy 2.5.4 | Endpoint-duplicating σ=1 reflection and the derivative of x² at 2. Not the SciPy or numdifftools API. |

DOE canonical bytes are not stdout lengths: rows are serialized as
row-major little-endian float64. Each new case has a separate stdout
size and SHA-256 from its original owner-only hosted observation.
Independent offline runs of the four pinned sources matched these four
stdout pairs byte for byte. The catalog holds numerical results and
hashes, not raw hosted receipts, request IDs or private access details.

This edition also records the [newer ASE receipt evidence](https://github.com/Unjuno/Lx/blob/26be4baede494e92d504079175428e8bba0f5523/docs/lx-compatibility.json)
for the already documented 117-byte official Cu EMT fixture. The
exact ASE wheel and the existing directory payload were independently
read and hashed; no wheel is redistributed in this catalog. Data not
reported in the referenced evidence remains `null`.

Use the [baseline instructions](CATALOG.md) to check runtime, permissions
and exact inputs before a single reviewed submit. After an uncertain stop,
look up the original receipt and result without resubmission. No Site job
was submitted or restarted to prepare this catalog.
