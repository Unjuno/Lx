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

## Five representative WASIp1 candidate roles

The source stage above is a required local input. `python3 -IB target_candidate.py plan` emits the path-free role/flag profile. `python3 -IB target_candidate.py overlay --stage /absolute/source-stage --output /absolute/new-private-overlay` copies the exact stock parallel umbrella and applies only the reversible WASI no-thread scheduler guard. This is a source-only operation, not compilation.

`python3 -IB target_candidate.py compile --stage /absolute/source-stage --sdk /absolute/wasi-sdk --cp-headers /absolute/python3.13-header-dir --pybind /absolute/pybind11-root --output /absolute/new-private-output` verifies the fixed stage receipt and source/header bytes, two known SDK target archives and reported compiler version, then compiles only the five named roles into private outputs. The Linux x86_64 **build host** is explicit; the **target** is wasm32-wasip1. A child-local network-denial policy and named input checks are required. Exact SDK dependencies beyond the fixed anchors are observed, not claimed to be independently pinned before compilation. No package import, link, guest, original L19 PASS or Site activation occurs.

Evidence: four stock representative roles compiled under the candidate profile. The stock parallel umbrella failed because `sched_getcpu` was unavailable; the exact guard adaptation selected the existing no-thread CPU-ID fallback and the same role then compiled. The original failure is retained. These are actual compile-only measurements, not full runtime closure. pybind11 2.13.6 is an official candidate, not an exact recovered historical version. The original DuckDB v1.3.0 MIT notice is included; the only published upstream-derived change is the generic preprocessor guard transformation. No bundled third-party source, raw native outputs, or distribution rights for the bundled package are included here.

## Four Python binding provider candidates

An additional finite stock group covers `src/pyconnection.cpp`, `src/pyrelation.cpp`, `src/pyresult.cpp` and `src/pyrelation/initialize.cpp`. These identify the actual source owners for measured prior direct callable references such as connection initialization, Execute, RegisterPythonObject, FetchAll, ImportCache, GetArrowType, relation Initialize and Aggregate. All four genuine roles previously produced Wasm relocatable objects (2,903,130 bytes), and independent bytes-in analysis matched all eight prior references to unique strong definitions by exact Wasm type. The result Fetchall definition was separately measured; it was a source-route candidate, not a prior direct reference. These are compile-only results, not a full package link, SQL execution, import, original L19 result or hosted Site update.

```sh
python3 -IB target_candidate.py plan-bindings
python3 -IB target_candidate.py compile-bindings --stage /absolute/source-stage \
  --sdk /absolute/wasi-sdk --cp-headers /absolute/python3.13-header-dir \
  --pybind /absolute/pybind11-root --output /absolute/new-private-binding-output
```

The binding group compiles only these four stock roles and does not construct or apply the scheduler overlay. It uses the same exact source-stage receipt, measured header pins, SDK anchors, candidate C++11 flags and bounded offline child policy as the representative five. It verifies both SHA-256 and Git source identities and records actual dependency pins. SDK headers outside the anchors remain observed, not fully provenance-pinned. New outputs are not independently machine-decoded by this CLI and their identity is not promised identical across build paths. The existing `plan`/`compile` representative five remains unchanged in role scope.

## Residual binding candidates

Five additional stock Python binding source roles previously produced 1,020,771 bytes of actual independently checked Wasm relocatable objects. The current typed evidence joins 17 prior CODE function-index role-symbol references (14 distinct names) to exact unique strong definitions and actual CODE frames. This is not prior opcode proof or transitive linker closure. The five roles are exceptions, connection type creation, Python import cache, replacement scan, and NumPy result conversion; the earlier representative five and binding four plans are unchanged.

```sh
python3 -IB target_candidate.py plan-binding-residuals
python3 -IB target_candidate.py compile-binding-residuals --stage ./duckdb-source-stage \
  --sdk ./wasi-sdk --cp-headers ./cpython-target/include/python3.13 \
  --pybind ./pybind11 --output ./new-private-residual-output
```

This uses the same fixed stage receipt, exact 47 include directories, candidate SDK and header roots, bounded offline compile-only profile, and output evidence; SDK provenance remains partial. No source code, raw compiled object, complete link, package import, original L19 calculation or Site is supplied by this recipe.

## Secondary binding candidates

Six additional stock Python binding roles (importer, type, dataframe, pandas scan, Python dependency, NumPy array wrapper) previously produced 1,071,321 bytes of genuine independently verified Wasm relocatable objects. Fourteen prior CODE function-index role-symbol references matched exact unique strong definitions and actual CODE frames; this is not opcode-level proof or a full link. Existing representative, binding and residual groups remain separate.

```sh
python3 -IB target_candidate.py plan-binding-secondary
python3 -IB target_candidate.py compile-binding-secondary --stage ./duckdb-source-stage \
  --sdk ./wasi-sdk --cp-headers ./cpython-target/include/python3.13 \
  --pybind ./pybind11 --output ./new-private-secondary-output
```

Exact stage and header pins, bounded offline compile-only children, partial SDK provenance; no full native closure, import, original L19 result, guest or Site.

## Native engine unity provider candidates

Six genuine published stock unity compile roles cover common Arrow, common types,
column types, main chunk scan state, parser, and Arrow table functions.
Five stock objects succeeded and the initial common-types role failed with the
WASI SDK locale macro ERA colliding with the DuckDB enum. The narrowly scoped
WASI-only push/undef/pop insertion preserves all enum tokens and order; the
actual preprocessor yielded one enum ERA and no qualified ERA/numeric
expansion references in that unity, then one corrected genuine compile succeeded.
Earlier five objects were not replayed. All six prior objects total 2,084,053
bytes; independent actual strong function definitions and CODE frames matched
60 prior CODE function-index role-symbol references / 34 names. This is not
prior opcode proof or full link closure.

```sh
python3 -IB target_candidate.py plan-engine-unity
python3 -IB target_candidate.py overlay-era --stage ./duckdb-source-stage --output ./new-private-era-overlay
python3 -IB target_candidate.py compile-engine-unity --stage ./duckdb-source-stage \
  --sdk ./wasi-sdk --cp-headers ./cpython-target/include/python3.13 \
  --pybind ./pybind11 --output ./new-private-engine-output
```

The separate engine candidate group uses the same fixed source and header
inputs, the existing bounded offline compiler policy, and actual preprocessing
before the corrected role (the full temporary preprocessed output is consumed
and removed after lexical checking). No stock source or SDK header is mutated.
The MIT notice is unchanged. The public recipe is compile-only; no linked
DuckDB Python package, SQL execution, original L19 result, guest or Site is
claimed.


## Common, exception and function unity candidates

Three genuine stock unity source roles cover common types and enum utilities,
common exceptions, and function APIs. The common unity initially failed
because the WASI target lacks terminal-size ioctl support and the SDK locale
macro ERA collided with both the enum declaration and a qualified enum use.
The reversible, narrowly scoped WASI insertions use an 80-column formatting
default while retaining the existing isatty check and protect the exact
qualified enum row, in addition to the prior enum-header guard. The stock
unity wrapper is copied without modification. Non-WASI branches are unchanged.

The two other stock roles compiled separately; the corrected common unity was
compiled only after actual source preprocessing. The two stock objects total
461,455 bytes and the corrected object 1,490,817 bytes (1,952,272 bytes
combined). Independently measured exact strong function definitions, CODE
frames and Wasm types match 190 prior CODE function-index role-symbol
references (49 names), including 181 references / 44 names in the corrected
role. The corrected compile observed 1,359 distinct dependencies, 12 warning
lines and no error lines. This is not proof of all dependencies or prior
opcodes. The original failed attempt is retained; the other two objects were
not replayed. Prior objects are not supplied by this recipe. Its plan describes
these finite measured source-owner candidates. The 80-column value is an
observed preprocessing formatting default, not a measured terminal result.

```sh
python3 -IB target_candidate.py plan-common-unity
python3 -IB target_candidate.py overlay-common --stage /absolute/source-stage --output /absolute/new-private-common-overlay
python3 -IB target_candidate.py compile-common-unity --stage /absolute/source-stage \
  --sdk /absolute/wasi-sdk --cp-headers /absolute/python3.13-header-dir \
  --pybind /absolute/pybind11-root --output /absolute/new-private-common-output
```

The source-only overlay reproduces exactly four local leaves (stock wrapper,
two corrected source files and the prior corrected ERA header). The separate
compile group applies the overlay and an explicit stock include fallback only
to the common unity. It requires actual preprocessing to show the enum and
qualified ERA literals, no numeric expansion, the 80-column formatting return,
no active terminal-size ioctl token, and the genuine isatty check. Both the
preprocessor and compiler dependency sets must include all four overlay paths
and exclude all four corresponding stock paths. The original source stage and
SDK are not mutated. The existing five groups retain their independent scopes.
The original DuckDB MIT notice remains included; no complete source tree or
binary is distributed. This is not a full link, Python import, SQL execution,
original L19 result, guest or Site update.

## Additional binding and standalone PostgresParser candidates

Four genuine listed stock source roles cover Python value conversion, Python
objects, NumPy raw array wrapping, and the standalone C++ PostgresParser
wrapper. All four independently verified compile-only outputs total 683,723
bytes of actual Wasm relocatable objects (4,457 dependency entries, 28 warning
lines and no error lines). Thirteen prior CODE function-index role-symbol rows
(12 distinct names, 57 index relocations) matched unique strong actual
definitions, exact function wires and actual CODE frames. One additional
aggregate-only `PythonObject::Initialize` reference has a measured strong
provider with the exact wire and CODE frame; the aggregate did not retain its
caller. These are index relocation and provider-candidate measurements, not
opcode, transitive closure or execution proof.

```sh
python3 -IB target_candidate.py plan-binding-postgres
python3 -IB target_candidate.py compile-binding-postgres --stage /absolute/source-stage \
  --sdk /absolute/wasi-sdk --cp-headers /absolute/python3.13-header-dir \
  --pybind /absolute/pybind11-root --output /absolute/new-private-binding-postgres-output
```

This is a separate stock-only group using the same exact source-stage and
header pins, 47 include directories (including the stock libpg_query root and
include directory), explicit candidate WASIp1 C++11 profile and bounded offline
compiler policy. No overlay or previous group's recompile is selected. The
plan is source-owner metadata; the compile command requires the explicitly
provided local source and SDK/header roots, with the existing Linux x86-64
offline compiler host policy. The outputs are WASI-target objects, not a
linked DuckDB package or GPT Sites activation.

The original DuckDB MIT notice remains unchanged. For the third-party
PostgresParser/libpg_query role, the recipe contains only published stock paths,
hashes and independently measured role/type metadata. Third-party license
applicability is not yet established independently; distribution of that
third-party source, copied code, derivative binaries or an unverified license
grant remains on hold. No source or object is distributed here, and no complete
link, import, SQL execution, original L19 calculation, guest or Site is claimed.

## Cast/operator and storage buffer unity candidates

Two separate genuine stock unity sources cover cast/operator conversion and
storage buffer handles. Three independently verified stock include routes
connect the two wrappers to cast operators, string conversion and buffer handle
implementations. The public plan contains exact stock path, SHA-256 and Git
identity metadata for these roles and included implementations.

The two actual WASI-target relocatable objects total 659,843 bytes (1,651
dependency entries, 9 warning lines and no errors). Independent actual typed
machine evidence found 23 unique strong definitions in their expected owners
with exact Wasm function wires and CODE frames. Those names came from a prior
29-role graph aggregate (50 role occurrences and 920 CODE function-index
relocations). Caller identities were not retained in the aggregate; no
individual caller, opcode, final link or runtime success is claimed. Two
separate TryMultiply names (33 prior index relocations) were excluded because
the selected multiply header provided declaration-only evidence for those
names; they are not treated as part of the 23-name strong match. The later
same-capture typed projection found no actual definition for either name in
these two objects, and measured two actual unresolved references from the
common_operator unity (30 and 4 CODE-index relocations, exact wires). These
34 new relocations are distinct from the older 33 aggregate references; no
global absence or final linker behavior is inferred.

```sh
python3 -IB target_candidate.py plan-cast-buffer
python3 -IB target_candidate.py compile-cast-buffer --stage /absolute/source-stage \
  --sdk /absolute/wasi-sdk --cp-headers /absolute/python3.13-header-dir \
  --pybind /absolute/pybind11-root --output /absolute/new-private-cast-buffer-output
```

The stock-only group uses the same fixed source-stage and candidate target
header/SDK pins, 47 include directories, bounded offline compiler policy and
Linux x86-64 build host with wasm32-wasip1 outputs. The actual include paths
and exact line coordinates are checked against the supplied stock wrappers,
and the included source pins are verified in the local stage. No previous
group or overlay is compiled in this action. The original DuckDB MIT notice
remains included. No raw source or derived binary is distributed, no complete
link/import/SQL execution/original L19 result/guest/Site is claimed, and the
separate PostgresParser/libpg_query third-party distribution HOLD is unchanged.

## Scalar-operator unity candidate

One genuine listed stock native unity wrapper includes add, arithmetic,
multiply and subtract implementations at lines 1, 3, 5 and 7. The selected
multiply.cpp stock source was independently verified against its exact
SHA-256 and Git identity, including the uint64_t and int64_t specialization
definitions at lines 153 and 190. The underlying implementation is not a
separately listed native role; compile the genuine wrapper only. All four
stock implementation include routes were observed in the actual dependency
file.

A single actual WASIp1 relocatable object (1,810,740 bytes) compiled in
29.833 seconds, with 1,093 dependency entries, 7 warning lines and no errors.
Independent current typed decoding found two strong definitions (flags 4,
physical CODE indices 429 and 425), both with the exact Wasm function wire
`(i64, i64, i32) -> i32`. Six actual prior caller/name rows in the
35-role graph had 68 CODE function-index relocations to those two names (63
and 5). These rows are actual measured caller identities, not the earlier
aggregate-only 33 references. The earlier two cast/buffer objects provided
a separate 34 unresolved relocations; the 35-role graph now includes both
sets and the additional measured prior caller reference.

The same machine capture was also joined against all 885 unclosed CODE
aggregate names (83,537 prior index relocations). The resulting 26 unique
strong exact candidates cover 34 prior role occurrences and 181 prior
index relocations, including the mandatory two names above. This is an
aggregate-only candidate intersection, not 26 additional providers, new
caller identities, opcode execution, or a completed 36-role union/link.
No full link, transitive closure, Python import, SQL execution, original L19
result, guest or Site success is established.

```sh
python3 -IB target_candidate.py plan-scalar-operator
python3 -IB target_candidate.py compile-scalar-operator --stage /absolute/source-stage \
  --sdk /absolute/wasi-sdk --cp-headers /absolute/python3.13-header-dir \
  --pybind /absolute/pybind11-root --output /absolute/new-private-scalar-operator-output
```

The stock-only action retains the fixed CXX11 WASIp1 compiler profile and
47 include directories on a Linux x86-64 build host. It verifies the exact
source-stage pins, selected wrapper and included multiply.cpp Git identities,
all four lexical include routes and all four actual dependency paths. It does
not compile an underlying implementation separately, apply an overlay, compile
earlier candidate groups, or produce a complete GPT Sites runtime module.
Only source paths, hash pins and independently measured typed metadata are
published; no raw source, binary, private paths or unverified third-party
license claims. The separate PostgresParser/libpg_query third-party
distribution HOLD is unchanged.

### Function-cast stock Unity candidate

One genuine stock `ub_src_function_cast.cpp` role produced an actual 2,458,937-byte WASIp1 relocatable, with 1,117 dependency rows, 11 warning lines and zero errors. Exact source routing identifies `default_casts.cpp` as the included implementation for two HandleCastError definitions; its lexical source proof and actual strong Wasm wire/CODE evidence are distinct. Three prior measured caller/name rows carried 105 CODE function-index relocations. Six separate same-capture strong aggregate candidate names covered eight prior role occurrences and 118 CODE relocations, including the mandatory two. No additional caller identity or whole-link claim.

```sh
python3 -IB target_candidate.py plan-function-cast
python3 -IB target_candidate.py compile-function-cast --stage /absolute/source-stage \
  --sdk /absolute/wasi-sdk --cp-headers /absolute/python3.13-header-dir \
  --pybind /absolute/pybind11-root --output /absolute/new-private-function-cast-output
```

The exact stock wrapper is the only selected compile role; the included implementation is not separately compiled. All 19 exact lexical wrapper routes and actual selected dependency paths are required. No overlay or previous group selected. Original MIT notice and prior third-party distribution HOLD unchanged. No raw object, source body, private path, full link, guest, or Site activation.

## Storage statistics unity candidate

One genuine listed stock native unity wrapper includes nine statistics
implementation files. The selected numeric_stats.cpp implementation
at wrapper line 11 has independently verified exact SHA-256 and Git
identity, with six target method definitions at lines 395, 402, 377, 19,
333 and 328 (Min, Max, HasMinMax, CreateEmpty, SetMax and SetMin).
The underlying implementation is not separately listed and is not compiled
as another native role. All nine stock implementation routes were observed
in the actual dependency file.

A single actual WASIp1 relocatable object (156,096 bytes) compiled in
10.530 seconds, with 1,070 dependency entries, 3 warning lines and no
errors. Independent current typed decoding found six unique strong
definitions (flags 4) with exact Wasm function wires and physical CODE
frames. Six actual prior caller/name rows in the 36-role graph from the
scalar-operator unity had 134 CODE function-index relocations (Min 51,
Max 49, HasMinMax 13, CreateEmpty 7, SetMax 7, SetMin 7).

The same machine capture was separately joined against all 872 prior
unclosed CODE aggregate names (88,472 prior index relocations); 10
exact unique strong candidates cover 10 prior role occurrences and 162
prior index relocations, **including the six mandatory names**.
Four additional BaseStatistics names are machine-only aggregate candidates,
not extra measured individual caller identities or source definition claims.
This is not a 38-role union, full link, transitive closure or runtime
result. The separate LogicalType Serialize/Deserialize lexical route
remains unresolved (two names, 12 prior references); no serialization
wrapper is compiled in this action.

```sh
python3 -IB target_candidate.py plan-storage-statistics
python3 -IB target_candidate.py compile-storage-statistics --stage /absolute/source-stage \
  --sdk /absolute/wasi-sdk --cp-headers /absolute/python3.13-header-dir \
  --pybind /absolute/pybind11-root --output /absolute/new-private-storage-statistics-output
```

The stock-only action retains the fixed CXX11 WASIp1 candidate compiler
profile and 47 include directories on a Linux x86-64 build host. It checks
the exact selected wrapper and included numeric_stats.cpp source identities,
nine lexical include routes and nine actual dependency paths. It does not
compile underlying implementations separately, apply an overlay, compile
earlier groups or produce a complete GPT Sites runtime module.
Only source path, hash and independently measured typed metadata are
published. No raw source or object, private paths or unverified third-party
license claims. The separate PostgresParser/libpg_query third-party
distribution HOLD is unchanged; no complete link/import/original SQL
result/guest/Site execution is claimed.
