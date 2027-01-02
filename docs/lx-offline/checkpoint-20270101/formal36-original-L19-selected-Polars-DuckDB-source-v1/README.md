# Original L19 selected native providers: Polars 1.30.0 and DuckDB 1.3.0

Inert **source-only candidates**, not artifacts, successful selected builds,
runtime deployments or formal scientific results. Both variants are default
OFF. Only the explicitly selected original same-guest Arrow–Polars–DuckDB
workload is in scope, not general full-feature replacements.

## Polars selected registration

Upstream [Polars py-1.30.0, ee0903b7d8cf4ddfa2a2f342d9ab44dea6e67399](https://github.com/pola-rs/polars/tree/ee0903b7d8cf4ddfa2a2f342d9ab44dea6e67399).
The existing [Polars MIT license](../formal36-polars130-static-wasip1-source/LICENSE.polars)
is byte-identical to that upstream LICENSE (SHA-256
`4d20ca90c471a6f3d736055da756db1ce24038c2869a4df5c78be5668dafa15b`).

The reversible patch changes exactly five upstream files:

| Path | Original SHA-256 | Patched SHA-256 |
| --- | --- | --- |
| `py-polars/src/lib.rs` | `78fd24583722f0035e3f619d173bce8075460b61fa26fecaad7b9acb3e690f3b` | `9984990f9f368d1fb3fde05a6afec19ca3460da39a54340dd4256f0c5a40b867` |
| `crates/polars-python/src/expr/mod.rs` | `4097340e7e77bac91561516d14cf86cb3da956daa21f9e6df351ed7d81b21d1f` | `6ccff36b30f4ee19e5281758fe969e02d39b7f9a44017a99c8be11dda91a6e14` |
| `crates/polars-python/src/series/mod.rs` | `141f561789a2c1ce2140e5051cf95712c915958005d9b140475fa3bf4444f117` | `93e89a3d061f8deeaf1738b68788427828729b131225ba6ffaee9369df63e11e` |
| `py-polars/Cargo.toml` | `e35a976da432337c0c5be86da5515a85ef2e420d4385bf50036f920f837379de` | `a26d1791bf7882fd5136f1184ab0b50fd01cb1b1a9cdb04ddb24acb2264de5cc` |
| `crates/polars-python/Cargo.toml` | `68ef1220f31553c252faf5dd653d96d0a282b25b286926eac35cba01e368d753` | `3da42d1d9076378f7f5a4b8cb10f67e9891f1b092739d24ce338fdc314d8f220` |

The new `lx_original_l19_selected` feature is not included by default
or by existing features. Explicit selection on wasm32 WASI forwards
only the empty corresponding `polars-python` feature; gates sixteen
root registration functions and five method-module groups (datetime,
list, rolling and string expressions, and NumPy ufunc methods); and
exposes the native partial-profile marker. These source groups are not
measurements of the active compiled methods or any byte savings.
Excluded operations are not fabricated or advertised as complete.

Verify the exact original bodies first, then use
`patch -p1 --dry-run --forward` from the genuine source root. The earlier
[static WASIp1 source and locks](../formal36-polars130-static-wasip1-source/)
are separate. Compose existing authentic derivatives only after checking
preimages and resulting source identities, not by assuming full-file
identity after multiple patches. Actual resolved Cargo graph, target
compiler, stock public import, real native method/marker availability,
same exact original scientific output and whole-runtime capacity
remain mandatory; no new Cargo.lock or binary is included here.

## DuckDB selected core-functions native provider

Upstream [DuckDB v1.3.0, 71c5c07cdd295e9409c0505885033ae9eb6b5ddd](https://github.com/duckdb/duckdb/tree/71c5c07cdd295e9409c0505885033ae9eb6b5ddd).
The existing [DuckDB license](../../../../sites/l1/gpt-sites-runtime/recipes/duckdb/LICENSE-DuckDB-1.3.0.txt)
is byte-identical to that upstream LICENSE (SHA-256
`7e17fd31249fa875cb3b1c5e05c6c3e99b75509f6a2804ca176c217834de1dcb`).

The supplied standalone CMake source consumes independently authenticated
actual stock sources and native material. It is not a DuckDB core archive.
The stock [configuration](https://github.com/duckdb/duckdb/blob/71c5c07cdd295e9409c0505885033ae9eb6b5ddd/CMakeLists.txt#L1174-L1200),
[static target](https://github.com/duckdb/duckdb/blob/71c5c07cdd295e9409c0505885033ae9eb6b5ddd/src/CMakeLists.txt#L97-L141)
and [extension defaults](https://github.com/duckdb/duckdb/blob/71c5c07cdd295e9409c0505885033ae9eb6b5ddd/extension/extension_config.cmake)
support a candidate real SQL-only core configuration. The genuine native
build candidate uses `BUILD_MAIN_DUCKDB_LIBRARY=ON`, `BUILD_PYTHON=OFF`,
`BUILD_SHELL=OFF`, `BUILD_UNITTESTS=OFF`, `BUILD_BENCHMARKS=OFF`,
`BUILD_EXTENSIONS=core_functions`, `SKIP_EXTENSIONS=parquet;icu;json;jemalloc`,
`DISABLE_EXTENSION_LOAD=ON` and `DISABLE_THREADS=ON` under an actual
authenticated WASIp1 SDK. These are proposed stock settings, not actual
configure output.

The new `LX_DUCKDB_L19_CORE_FUNCTIONS_ONLY` option is default OFF.
The selected mode requires genuine actual Python binding sources and
target CPython/pybind11, actual generated stock extension loader, and
independently verified stock CMake native provider-link manifest with all
fourteen actual ordered archive roles:

- `duckdb_static`, `core_functions_extension`
- `duckdb_fsst`, `duckdb_fmt`, `duckdb_pg_query`, `duckdb_re2`,
  `duckdb_miniz`, `duckdb_utf8proc`, `duckdb_hyperloglog`,
  `duckdb_fastpforlib`, `duckdb_skiplistlib`, `duckdb_mbedtls`,
  `duckdb_yyjson`, `duckdb_zstd`

Ordered repeats of the same role/path/digest are allowed. Distinct stock
roles cannot share an actual canonical archive path or digest; archives
with only the archive header are rejected. The actual system/SDK providers,
complete generated source/role custody, physical native ABI and ordered
strict final link remain required. A static binding archive does not
absorb transitive archives. Merely asserting successful native predicates
in a manifest cannot establish actual material.

Source baseline: official `duckdb-1.3.0.tar.gz` (11,617,648 bytes,
SHA-256 `09aaa4b1dca24f4d1f231e7ae66b6413e317b7e04e2753541d42df6c8113fac7`).
This checkpoint does not enable the separately reviewed
`DUCKDB_LX_WASIP1_TABLE_C_STREAM` option or include its source patch.
Keep genuine PyArrow Parquet and stock Table/Dataset behavior until
actual matched Table C-stream schema/chunk/null/lifetime and unchanged
original tests prove equivalence. Do not substitute DuckDB C-only or
a second guest for the real Python binding.
The previously preserved [CP315 dotted native registration source](../formal36-CP315-DuckDB-dotted-builtin-source-v1/)
remains a source prerequisite.

## Files

* Polars patch: 5606 B, SHA-256 `087bb42a1e387000f0cc3a0f0c15710a0d909bda87872d8f047888f64ad6eb66`.
* DuckDB CMake adapter: 16446 B, SHA-256 `50297fe6ca839dfb9e2c42b96e6dd5e29c116bbf6dfd01d5da9db0fe507588d5`.

No selected build, link, runtime output, native size fit or formal pass
is asserted. Preserve prior compatible profiles and their actual
whole-site acceptance conditions.
