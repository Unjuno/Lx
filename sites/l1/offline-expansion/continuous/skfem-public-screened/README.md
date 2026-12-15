# Public scikit-fem assembly and solve on archived LX WASI

This test uses the genuine public `skfem` namespace from the complete
[scikit-fem 11.0.0 Git tag](https://github.com/kinnala/scikit-fem/tree/f598e787feadcc63f077e41bf95d93a784f6c172),
not an isolated basis slice. All 135 Python files and original BSD-3-Clause
LICENSE are pinned by Git blob ID in [source-manifest.json](source-manifest.json).
The 143,459-byte source ZIP SHA-256 is
`fe0850140026bcb149f7ae50c9460e053621d1a341feb72e8664c3e892ee2525`.
It is a reconstructed source archive, not the official PyPI wheel; no upstream
files or release archives are redistributed here. Version provenance is the
verified tag; the unmodified module reports packaging metadata version
`unknown` because the ZIP has no installed distribution metadata.

## Workload

On a nonuniform rectangular triangulation (18 triangles, 16 P1 degrees of
freedom), solve the dimensionless screened Poisson equation
−∇·[(1+x+2y)∇u] + (2+x/8)u = 2+x+3y. Use boundary value x/2−y/4,
x grid (0,1,2,4), y grid (0,1,3,4), and bottom-left-to-top-right diagonals.
The actual producer calls public `MeshTri.init_tensor`, `Basis`,
`ElementTriP1`, the `BilinearForm` and `LinearForm` decorators, `asm`,
`condense` and `solve` with `solver_iter_pcg`. Matrix output is CSR; numbers
are serialized with matrix entries rounded to 12 decimal places.

An independent standard-library oracle evaluates exact simplex moments
∫ λᵅ = (2·area) · (∏ αᵢ!) / (2+∑αᵢ)! with rational arithmetic and solves
the four-row condensed system by exact elimination, without importing
the producer, scikit-fem, NumPy or SciPy. It compares all 256 entries,
16 loads and 16 nodal values, checks the boundary/free-node mapping and
recomputes free residuals. In x-major order, the four free values are
approximately [1.12868271589717, 0.592786295155157, 1.71285637290348,
1.17194063399776]. The integrated load and sum of matrix entries are 160
and 36, respectively.

## Recorded result

One archived CPython 3.15.2/NumPy 2.5.4 WASI guest exited 0 after
2.830 seconds, with observed stop, no stderr, and 407,608,974 fuel used
against a 520M ceiling. The cap was 96 MiB of linear memory (not peak
memory), 4,000 stdout bytes and 2,000 stderr bytes. No hosted transfer.
Host and WASI serializations differ only at floating-point rounding scale;
the exact oracle validated both.

| Measurement | WASI value |
| --- | ---: |
| Max matrix entry error | 3.34e−13 |
| Max load entry error | 5.68e−14 |
| Max solution entry error | 2.22e−16 |
| Independently recomputed free residual | 8.22e−15 |

- [Attempt](fem-attempt.json): `7a281aa117274349382944c5ca4f1a9fbaeebcd5c70704cce81e8eb7e033aa44`
- [Terminal](fem-terminal.json): `38380c38aff6c75848295a7894d74c05b4c151ecd70dcc860a91b1cad6bf81ea`
- Guest stdout: 2,435 bytes, SHA-256 `b4ff7649887344950a2f786222e8670baa5f0df7f5fa4611960d00a14e9b3fb0`
- Host stdout: 2,435 bytes, SHA-256 `ff85b048a73b320409f7f3fd6823275d655717cc89b071b6e7a90ec2f46c252f`
  (Python 3.12, NumPy 2.3.5, SciPy 1.17.0).

## Reproduce locally

In this directory, use the cited upstream checkout with unmodified,
LF-preserved sources and a clean host Python environment with NumPy and
SciPy but no installed scikit-fem metadata:

```sh
python3 -BI build_source.py "$UPSTREAM_CHECKOUT" "$PROJECT_ZIP"
python3 -BI screened_poisson.py "$PROJECT_ZIP" | python3 -BI oracle.py
```

Only for a separately authorized new bounded invocation, copy the exact
archive as `project.zip` into a dedicated existing journal directory.
Node 24 and the pinned archived loader and sparse profile are required:

```sh
node run_once.mjs "$ARCHIVED_WASI_RUNTIME" "$ARCHIVED_SPARSE_PROFILE" "$JOURNAL"
```

The runner refuses any existing attempt or terminal. Do not evade the
journal or replay a run that has an unknown stop. Receipt readback is
`python3 -BI verify.py`: 301 invalid records rejected; zero new guest runs.

This is evidence for the specified offline assembly and Dirichlet/PCG
workflow only, not package-wide portability, mesh-I/O or plotting,
autodiff/supermeshing, performance at large scale, or production LX/Sites.
