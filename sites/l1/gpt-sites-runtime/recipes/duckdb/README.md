# DuckDB 1.3.0 Python source preflight (WASIp1 candidate)

This is a build-host input verifier for the existing LX GPT Sites migration, not a new Linux service or a WASIp1 DuckDB package. The fixed original is `base/arrow-polars-duckdb`, line 19 of the historical Linux verification fixture (see [the legacy execution ledger](../../../../../docs/lx-offline/legacy-operation-ledger/legacy_execution_ledger.json); the original fixture itself is not in this checkout). It needs the genuine DuckDB Python 1.3.0 connection, Arrow registration, grouped SQL aggregation and single-thread setting; source identity alone does not demonstrate that behavior. The current native link, CPython extension ABI, Arrow C stream ownership, scheduler and filesystem/runtime provider closure remain unverified.

## Exact public input

Obtain `duckdb-1.3.0.tar.gz` from the [fixed PyPI release](https://pypi.org/project/duckdb/1.3.0/#files) separately. The verifier never downloads or extracts files. It checks the exact 11,617,648-byte SHA-256 and SHA-512 source distribution, the exact 73,410,560-byte decoded TAR stream, all regular file names/types and aggregate size (4,895 regular members, 63,942,657 bytes), and seven pinned source members' actual SHA-256 and Git blob IDs. These seven source rows were previously matched to official v1.3.0 Git blobs, including Python initialization, Arrow array-stream conversion and header, Arrow table functions, scheduler and configuration. The lock gives their precise paths. The source package is not a wheel or an installed runtime.

From the repository root, use an explicit absolute archive path:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb verify_source.py -- verify --archive /path/to/duckdb-1.3.0.tar.gz
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py test duckdb
```

The verifier fails closed on mismatches, nonregular archives, traversal, duplicate or linked members, or missing selected sources. It uses file-like archive reads only, not extraction. Successful output is source-preflight evidence, not target compilation or guest certification. Deterministic unit tests use synthetic fixtures and a fixed lock; they do not prove real source or native execution. No private runtime bytes, paths or upstream source bodies are included in this recipe.

## Materialize source candidates (offline)

`python3 -IB stage_source.py --archive /absolute/path/duckdb-1.3.0.tar.gz --output /absolute/path/new-private-source-dir`

Validates the same fixed published archive and exact five packaging controls. The staged stock non-jemalloc source roster uses the published setup.py selection, with a separate prospective `DUCKDB_NO_THREADS` / no-autoload profile. No compiler, Python package import, runtime execution or linking occurs. The source tree and per-file SHA/Git receipt are local private outputs. Do not publish that tree. Target-specific compilation and third-party distribution remain separate gates.
