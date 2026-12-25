# Shared WASI native build preflight

This is a checklist, not a new runtime profile or permission to run a full
rebuild. The four [fixed legacy locks](../legacy-coverage-audit/README.md)
contain 114 unique distributions. Counting their recorded wheel tags gives 67
`none-any` and 47 Linux x86-64 platform wheels. The first group may still
import unavailable native dependencies; the second group is not directly
loadable in WASI. Neither count measures executable workflows.

## Share inputs, not independent full builds

1. Freeze one target and one isolated build owner with versioned upstream
   source, toolchain and metering inputs. The recorded native path uses WASI
   SDK 34. Find and verify the **target** CPython 3.15.2 headers/configuration,
   relocatable Python archives and object manifest, the matching NumPy 2.5.4
   C headers/native inputs, and the original link recipe before compiling.
   The [published linker recipe](https://github.com/Unjuno/Lx/blob/4dc75da89dade6f1db636a8d52b55b6fcc14a08a/sites/l1/offline-expansion/continuous/cvxpy-osqp/link_python.py)
   verifies 312 previously built input objects; the recipe alone does not
   supply them. A final already-linked WASM or a standalone reactor donor
   does not replace those inputs or the LX meter.
2. Make one shared dependency map. Examples: Statsmodels and SALib require
   the relevant authentic SciPy statistics/QMC closure; python-control
   requires the Signal/Interpolate closure; PyWavelets and scikit-image
   need native modules for the original Python paths. Package presence,
   pure-Python parsing, and a standalone C test are different gates.
3. Check available disk, memory, build time and input availability before
   acting. Start with one bounded compile/link check with original sources
   and matching ABI, then an independently certified fixed-case WASI run
   under recorded limits. If the exact inputs or the bounded route are
   missing, keep the blocker instead of starting duplicate cold builds.
   A formally hosted execution and same-result readback are later, separate
   checks. Do not install native wheels through the ordinary project path.

For scale only, the [recorded cold public build attempt](https://github.com/Unjuno/Lx/blob/4a272da8da817bc0f0c324aad493726c3340e9d4/docs/lx-offline/scipy-highs-milp/cold-source-terminal.json)
used two logical CPUs, took 1,040.418 seconds and increased peak disk use by
2,994,585,600 bytes, then exited 1 before any native HiGHS links or optimization
guests. The [failure analysis](https://github.com/Unjuno/Lx/blob/4a272da8da817bc0f0c324aad493726c3340e9d4/docs/lx-offline/scipy-highs-milp/COLD-PUBLIC.md#L49-L53)
documents a configuration blocker. This is neither a successful build time
nor a peak-memory measurement.

## SciPy 1.15.3 special modules: local compile-only checkpoint

A separate local WASI SDK 34 build targeted WASIp1 using CPython 3.13.18
and NumPy 2.4.6 headers. The [upstream Special build recipe](https://github.com/scipy/scipy/blob/e29dcb65a2040f04819b426a04b60d44a8f69c04/scipy/special/meson.build#L53-L64)
identified the original source roles. The generated `_ufuncs.c` (C17)
and `_ufuncs_cxx.cpp` (C++17), plus six original C++ support files,
compiled to relocatable WebAssembly objects. Independent object checks
found both module initializers and verified scoped typed references.

The combined link was held before invocation. Both generated objects
contain a strong hidden `wrap_PyUFunc_getfperr` with the same function type
but different object-local NumPy C API pointer storage. The `sf_error.cc`
companion contains a direct call relocation to this symbol. A matching
name and type do not establish the correct owner for one linked image;
that ownership and the remaining link inputs still need verification.

This checkpoint did not produce a combined linked module, demonstrate a
SciPy import or numerical result, or add a verified hosted Sites result.

## Portable recipes for the existing GPT Sites runtime

The [portable WASIp1 recipes](../../../sites/l1/gpt-sites-runtime/recipes/README.md)
provide separate source-preflight or compile-only entrypoints for the new
CPython 3.13.18 / NumPy 2.4.6 recovery candidates. They do **not** replace the
historical CPython 3.15.2 / NumPy 2.5.4 build described above, modify the fixed
legacy originals, or activate a new Site profile. Read each package recipe
before invoking it; the shared dispatcher checks the declared pin format, and
the package verifier checks the actual supplied input bytes.

From the repository root, validate the recipe manifests and run deterministic
local checks independently of any Site or native execution:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py check all
python3 -IB -m unittest discover -s sites/l1/gpt-sites-runtime/recipes -p test_run_recipe.py -v
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py test all
node --test sites/l1/gpt-sites-runtime/tests/check-native-recovery-inputs.test.mjs
```

The [shared native material contract](../../../sites/l1/gpt-sites-runtime/recovery/common-runtime-contract.json)
is an identity gate for owner-supplied operands, not a source download, a
substitute for the five missing historical solver archives, or a strict-link
certificate. It reports incomplete/rejected inputs separately; a matching
operand is not a verified original scientific calculation. The existing
[GPT Sites runtime material contract](../../../sites/l1/gpt-sites-runtime/material-contract.json)
remains unchanged and has its own authoritative input, owner, capacity,
rollback, and cutover gates. The existing GitHub Actions workflows are unchanged;
new recipe tests are local checks, not covered by an older CI success.


### Optional SciPy solver ABI candidate check

The [SciPy solver recipe](../../../sites/l1/gpt-sites-runtime/recipes/scipy-solver/README.md)
now includes an optional, separate seven-object compile-only candidate stage.
After the earlier exact source-generation stage, use its `abi_candidates.py`
entrypoint with a locally supplied LP64 archive with exact pinned selected members, SDK and genuine
f2c header. First check the manifest and the selected provider members:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/scipy-solver/abi_candidates.py check-manifest
python3 -IB sites/l1/gpt-sites-runtime/recipes/scipy-solver/abi_candidates.py verify-providers "$LP64_ARCHIVE"
```

The seven independently measured candidate objects address 17 numeric callable
wire mismatches and three direct callback call sites. These checks do not
certify the other unresolved imports, complete archive ownership, a final
link, numerical solver results, or a hosted original case. The candidate stage
does not overwrite the prior five representative objects. The new deterministic
solver tests are local checks; the existing archive-readback workflow does not
run them.


### Arrow source-profile reproduction

The [Arrow recipe](../../../sites/l1/gpt-sites-runtime/recipes/arrow/README.md)
now includes a separate `apply_profile.py` source-only entrypoint. On the exact
official Arrow 20.0.0 source tree, the locked eight profile roles and 34
reversible substitutions produce the checked integrated and ordinary
overlays, with upstream LICENSE/NOTICE and an explicit change record.
From the checkout root, use absolute paths for forwarded operands when
invoking the shared dispatcher:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow apply_profile.py -- \
  --source /path/to/verified-arrow-source --out /path/to/fresh-arrow-profile
```

The profile does not recreate generated configuration headers or complete
the target link, import, fixed L19 guest, distribution review, or Site
activation. It is a source transformation, not a new target runtime.
The local source-profile tests are separate from existing archive-readback CI.

### DuckDB and Polars source/toolchain inputs

The [DuckDB recipe](../../../sites/l1/gpt-sites-runtime/recipes/duckdb/README.md)
provides a bounded offline check of the exact 1.3.0 published source archive,
complete decoded TAR and seven upstream source anchors. The [Polars recipe](../../../sites/l1/gpt-sites-runtime/recipes/polars/README.md)
provides verification of 66 selected source roles and a separate private stage
for the 1,938-file metadata workspace and the 149-file fixed Rust toolchain
payload. Both require explicitly supplied inputs; the staging entrypoint does
not execute an installer or compiler.

The common recipe dispatcher can run these source-only tools with absolute
paths. For example, after downloading the exact published inputs independently:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb verify_source.py -- \
  verify --archive /path/to/duckdb-1.3.0.tar.gz
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run polars stage-inputs.py -- \
  workspace --archive /path/to/polars-1.30.0.tar.gz --output /private/fresh-polars-stage
```

Actual prior private source/toolchain checks do not establish a fully resolved
Cargo graph, target Python extension build, strict link, fixed L19 guest or
hosted Sites result. The new deterministic package tests remain local checks,
not additional steps in the existing archive-readback workflow.

### PySCF ordinary H2 selected-data verification

The [PySCF recipe](../../../sites/l1/gpt-sites-runtime/recipes/pyscf-ordinary-h2/README.md)
now has a read-only `verify-data` command. Supply the explicitly selected
stage, overlay directory or overlay ZIP; the verifier checks only the 72
runtime data files and four named notices against the fixed SHA/Git pins.
For example, from the repository root:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run pyscf-ordinary-h2 verify.py -- \
  verify-data --layout overlay-zip --input /path/to/selected-overlay.zip
```

The actual selected76 verification passed on the independently retained
ordinary-H2 data candidate. This checks neither unselected file identity nor
package import, complete installation, strict link, original L18/L75 science,
or full redistribution notices. The new deterministic tests run locally,
separately from the existing archive-readback CI.

### Optional complete SciPy solver family candidate stage

The [solver recipe](../../../sites/l1/gpt-sites-runtime/recipes/scipy-solver/README.md)
now extends the representative ABI check to the fixed 136-role ARPACK and
PROPACK source roster. Verify the exact generated source tree before any
separate compile-only operation. From the checkout root:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run scipy-solver family_candidates.py -- check-manifest
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run scipy-solver family_candidates.py -- \
  verify-source-plan /path/to/exact-generated-source --family all
```

The portable pure source transformations actually matched all 136 measured
candidate byte sequences. Independent native candidate evidence includes 135
new compiler objects and one retained exact earlier candidate, 24 public
callable definitions, 380 internal callable joins, 130 selected numerical
joins, and 12 actual APROD indirect-call type relocations. The first-family
candidate graph still has 512 unjoined callable occurrences across 120
names; subsequent finite provider ABI checks have revealed mismatches;
source corrections remain separate. Do not link or use
these candidates as a numerical runtime on this evidence alone.

The compile-only procedure needs operator-supplied genuine local SDK, header
and selected LP64 member bytes; no source or binary archive is redistributed.
No second full cold compile, historical archive equivalence, complete DATA
resolution, fixed original scientific guest, or hosted Site result is claimed.
The new deterministic tests remain local, separate from archive-readback CI.

### DuckDB source stage and PySCF source reconstruction

The [DuckDB source-preflight recipe](../../../sites/l1/gpt-sites-runtime/recipes/duckdb/README.md)
now offers a separate offline source stage that checks the fixed public sdist
and five packaging controls. Its actual verified private output contains
4,337 regular source/control files (59,913,118 bytes), 354 non-jemalloc listed
native sources, 37 Python binding sources and 47 include directories. This
is a source roster, not a completed target build. Supply an explicit archive
and a fresh private output directory:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb stage_source.py -- \
  --archive /path/to/duckdb-1.3.0.tar.gz --output /private/fresh-duckdb-source
```

The [PySCF ordinary H2 recipe](../../../sites/l1/gpt-sites-runtime/recipes/pyscf-ordinary-h2/README.md)
now includes a separate finite public source reconstruction plan from exact
fixed PySCF and libcint stock files. Its pure transformation actually matched
all 11 measured source roles and 43 reversible operations. The original
upstream PySCF LICENSE/NOTICE and libcint LICENSE and a prominent change record
accompany the recipe. Six other private authored/registry/CTS prerequisites
remain separate and are not distributed.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run pyscf-ordinary-h2 render_profile.py -- plan
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run pyscf-ordinary-h2 render_profile.py -- \
  render --pyscf-root /path/to/verified-pyscf --libcint-root /path/to/verified-libcint \
  --output /private/fresh-pyscf-profile
```

Both operations are source-only. The PySCF pure byte-level proof is not a
second full directory render, fresh CMake configure, target compile, strict
link or original science run; the DuckDB stage is not a Python extension
build. No distribution of reconstructed source, binary or Site activation
is authorized by these recipes. The new deterministic local tests remain
separate from the existing archive-readback CI workflow.

### SciPy measured provider corrections

The [SciPy solver recipe](../../../sites/l1/gpt-sites-runtime/recipes/scipy-solver/README.md)
now includes a measured changed-only provider correction stage. The exact
public pure algorithm matched all 41 ARPACK and 30 PROPACK corrected source
roles. Together with the 65 unchanged earlier candidates, the measured
136-role native candidate joins 380 internal callable and 642 external
callable role/symbol occurrences (130 distinct externally used names) with
zero direct wire mismatch or unjoined name. This finite direct boundary does
not establish transitive provider or DATA closure, strict final link, or a
scientific runtime result. The prior mismatch evidence is retained.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run scipy-solver provider_corrections.py -- check-manifest
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run scipy-solver provider_corrections.py -- \
  verify-source-plan /path/to/verified-generated-sources --family all
```

Use the recipe's explicit archive and SDK operands for its compile-only
candidate procedure; no second cold compilation, source/binary distribution,
full link, original science or hosted Site activation is claimed. The new
local deterministic tests are separate from existing archive-readback CI.

### Polars canonical Python runtime-source data

The [Polars recipe](../../../sites/l1/gpt-sites-runtime/recipes/polars/README.md)
now stages the canonical root Python package from the fixed published sdist.
The actual portable CLI and independent output inspection matched all 185
Python/data leaves (3,492,434 bytes) and the two separate provenance files
(16,017 bytes), with SHA-256 and Git blob identities. All 16 previously known
cross-alias pin comparisons matched. The duplicate archive alias is checked
for logical path/size/mode only; its bodies are not assumed equal or reread.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run polars stage-inputs.py -- \
  runtime-data --archive /path/to/polars-1.30.0.tar.gz --output /private/fresh-polars-python-data
```

This is source-data staging, not an installed wheel, package import, native
extension build, Cargo resolution, allocator closure, final link, original
calculation or hosted Site activation. Require the successful stage receipt;
upstream material distribution remains a separate license/provenance gate.
The new local deterministic tests are separate from archive-readback CI.

### DuckDB representative WASIp1 compile candidates

The [DuckDB recipe](../../../sites/l1/gpt-sites-runtime/recipes/duckdb/README.md)
now adds an explicit five-role candidate compile procedure. Four stock
roles compiled; the stock parallel scheduler failed on unavailable
`sched_getcpu`. A minimal reversible source guard selects the genuine
existing no-thread fallback for WASI, and the corrected fifth role compiled.
Independent current evidence verifies the actual five Wasm objects
(4,209,170 bytes), the true `PyInit_duckdb` and corrected scheduler callable
wires, and absence of the unavailable `sched_getcpu` reference in the
corrected object. The original failure is retained. The exact public pure
guard transformation was independently verified; this is not a second cold
compilation or a complete native extension build.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- plan
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- \
  overlay --stage /path/to/verified-duckdb-source --output /private/fresh-duckdb-overlay
```

The build host for the compile candidate is Linux x86_64; its target is
wasm32-wasip1, not Linux. Use explicit pinned SDK/header operands as
specified in the recipe. The original DuckDB MIT notice accompanies the
narrow guard recipe; no upstream source tree or native artifact is shipped.
No strict link, package import, original science, or hosted Site activation
is claimed. New deterministic local tests remain separate from existing
archive-readback CI.

### Arrow stock compute provider candidates

The [Arrow provider recipe](../../../sites/l1/gpt-sites-runtime/recipes/arrow/README.md)
now includes 52 exact stock C++ provider roles: 39 compute registry owners,
ten cast/core function providers and three selection helpers. These roles
previously produced actual Wasm relocatable objects (26,126,924 bytes).
Independent typed evidence matched 64 prior callable owner references by
exact definition and wire: 62 direct function-index references and two
prior address-only references. This is a finite provider candidate boundary,
not proof of complete transitive native closure or a final link.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- \
  plan-providers --group registry-baseline
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- \
  compile-providers --group cast-core --source /path/to/verified-arrow-source \
  --profile /path/to/verified-profile --arrow-config /path/to/exact-arrow-config \
  --sdk /path/to/wasi-sdk --arrow-archive /path/to/apache-arrow-20.0.0.tar.gz \
  --out /private/fresh-arrow-provider-output
```

The explicit candidate procedure uses the fixed official source archive and
selected source pins, verifies observed official source dependencies, and
checks the generated/profile inputs. SDK identity beyond pinned anchors
remains incomplete. Linux x86_64 is the build host, not the wasm32-wasip1
target. The recipe records compile-only outputs, not a second machine-symbol
verification or cold full build. No source/binary archive distribution,
package import, original L19 run or hosted Site activation is claimed.
Deterministic local tests remain separate from existing archive-readback CI.

### DuckDB Python binding provider candidates (1.3.0)

The four additional stock binding translation units are distinct from the five
representative candidates. Prior genuine compile-only evidence covers 4 objects
(2,903,130 bytes) and eight unique strong typed owner matches for measured direct
callable references. The result Fetchall definition is a separate source-route
candidate, not a prior direct reference. The original five-role scheduler result
and its corrective guard evidence remain separate.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- plan-bindings
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- \
  compile-bindings --stage /absolute/source-stage --sdk /absolute/wasi-sdk \
  --cp-headers /absolute/python3.13-header-dir --pybind /absolute/pybind11-root \
  --output /absolute/new-private-binding-output
```

The explicit binding group uses the same exact source-stage and candidate header
pins, flags and child-local offline policy, without the scheduler overlay. The
SDK provenance outside fixed anchors remains incomplete. The CLI does not itself
independently decode new machine symbols or prove link closure, Python import,
SQL execution, the original L19 result or Site activation. Deterministic recipe
tests and prior native evidence remain distinct from existing archive-readback CI.

### PySCF CTS record layout comparison (ordinary H2 candidate)

The exact owner-supplied CTS header and a genuine target Clang syntax-only
record-layout dump were compared by the public read-only comparator. Both
scoped record definitions agree with the independently measured historical
retained consumer DWARF: `ffi_type` size 12/alignment 4 and `ffi_cif` size
28/alignment 4, with ordered member names and offsets and the five-element argument-kind array
matching; the target dump also matches the fixed header's expected field types. The compiler diagnostic emitted no new object.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run pyscf-ordinary-h2 verify_cts_layout.py -- \
  --header /absolute/owner-local-cts-header --layout-dump /absolute/clang-layout-stdout
```

See the [PySCF recipe](../../../sites/l1/gpt-sites-runtime/recipes/pyscf-ordinary-h2/README.md)
for the syntax-only target invocation. The comparator consumes the exact header
pin and checks the supplied dump layout, returning its digest, not compiler
provenance. Actual private evidence and deterministic fixture tests are separate.
No private header/dump bytes, new-object DWARF, actual replacement, link, import,
original science, full distribution or hosted Site activation is claimed.

### Polars exact candidate cache and staticlib unit graph (1.30.0)

The offline target-preflight recipe now exposes separate read-only cache and
unit-graph verification. The 275 exact candidate registry archives were actually
acquired and independently checked: 26,091,419 compressed bytes, 151,023,616
expanded bytes and 13,644 logical members. The private diagnostic lock has 440
package records versus 544 in the unchanged published lock, with no new
identities. Neither the private lock nor cache is published.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run polars verify-target-preflight.py -- \
  cache --cache-dir /absolute/exact-candidate-crates
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run polars verify-target-preflight.py -- \
  unit-graph --graph /absolute/captured-unit-graph.json --alternate-lock /absolute/candidate/Cargo.lock \
  --workspace /absolute/polars-workspace --cargo-home /absolute/cargo-home
```

A genuine fixed-nightly offline staticlib unit-graph diagnostic (not a build)
produced 248 reachable units and 582 edges: 166 target/82 host units,
207 planned build/41 planned custom-build units, and 134 registry/5 fixed Git/19
local active package identities. The portable semantic verifier matched the
actual independently captured graph and candidate lock; the published lock
check is a distinct optional input. The previously measured cache input proof
is distinct from the new synthetic tests. No build script or source compilation
occurred. The measured release profile still declares panic unwind while target
metadata indicates panic abort; reconcile and recheck before an actual build.
Static provider closure, PyInit, registry, strict link, original L19 execution
and Site activation remain separate HOLD gates. No raw cache, private graph,
lock or path is included in the recipe.

### Arrow internal cast and residual provider candidates (20.0.0)

The stock provider recipe adds nine distinct source roles (one internal cast and
eight compute/array helpers) to its prior 52, retaining all prior source and owner
rows. The resulting 61 genuine previously compiled relocatable objects total
26,583,999 bytes. Independent prior typed evidence covers 92 unique expected
strong owner references: 90 CODE function-index relocation references and two
address-only references; function-index relocations are not an opcode-level
reachability or transitive closure claim.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- \
  plan-providers --group cast-internal --group compute-residual
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- \
  compile-providers --group cast-internal --group compute-residual \
  --source /absolute/verified-arrow-source --profile /absolute/verified-profile \
  --arrow-config /absolute/arrow-config --sdk /absolute/wasi-sdk \
  --arrow-archive /absolute/apache-arrow-20.0.0.tar.gz --out /absolute/new-private-output
```

The new plan selects nine roles and 28 expected owner rows, including exact
stock fixed-width array and chunked-array helper sources. This is an explicit
finite compile-only candidate under the same input pins and bounded offline
compiler policy. SDK full provenance remains incomplete. Local deterministic
tests and prior independently measured actual objects are separate from the
existing archive-readback CI. No full native closure, link, package import,
original L19 calculation or Site activation is claimed.

### Arrow row helpers and Acero provider candidates (20.0.0)

The provider recipe extends the retained 61 stock roles with six row helpers,
25 Acero roles and three compute-runtime support roles. Its 95 previously
compiled genuine relocatable objects total 29,939,991 bytes. Independently
measured prior owner identities total 134 (132 CODE function-index class and two
address-only), including 22 Acero residual identities recorded as prior
role-symbol occurrence counts, not relocation or opcode counts. A separate
14-definition strong Acero roster is not counted again. Core and Acero roles
use their respective measured export flags; neither a generic Linux target nor
full transitive provider closure is implied.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- \
  plan-providers --group row-helpers --group acero-residual
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- \
  compile-providers --group row-helpers --group acero-residual \
  --source /absolute/verified-arrow-source --profile /absolute/verified-profile \
  --arrow-config /absolute/arrow-config --sdk /absolute/wasi-sdk \
  --arrow-archive /absolute/apache-arrow-20.0.0.tar.gz --out /absolute/new-private-output
```

The mixed-profile plan selects 14 roles and 42 measured prior owner rows. The
explicit compile-only action uses per-role flags and the same exact source and
profile inputs, bounded offline children and partially pinned SDK provenance.
Deterministic tests are separate from the genuine prior objects and existing
CI. No new target machine-symbol re-verification, complete link, package import,
original L19 result or hosted Site activation is claimed.

### DuckDB residual Python binding provider candidates (1.3.0)

The additional five stock binding roles produced genuine prior Wasm relocatable
objects (1,020,771 bytes). Independent machine analysis matched 17 measured
prior role-symbol occurrences, covering 14 distinct callable names, to unique
strong definitions with exact Wasm type and CODE frame. The prior references
are CODE function-index relocations, not asserted opcode-level direct calls.
The representative five and prior binding four remain separate actions.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- plan-binding-residuals
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- \
  compile-binding-residuals --stage /absolute/source-stage --sdk /absolute/wasi-sdk \
  --cp-headers /absolute/python3.13-header-dir --pybind /absolute/pybind11-root \
  --output /absolute/new-private-binding-residual-output
```

The new finite stock group uses the same fixed candidate C++11 WASIp1 profile,
exact selected source/header inputs, and bounded offline child policy, without
constructing the scheduler overlay. SDK full provenance is incomplete. Prior
actual object evidence and new deterministic tests remain separate from existing
CI. No full provider closure, final link, import, SQL execution, original L19
result, distribution or Site activation is claimed.

### DuckDB secondary Python binding provider candidates (1.3.0)

Six more stock binding roles (importer, type, dataframe, pandas scan, Python
dependency and NumPy array wrapper) produced genuine prior Wasm relocatable
objects (1,071,321 bytes). Independent machine analysis matched all 14 prior
CODE function-index role-symbol references to unique strong definitions with
exact Wasm type and actual CODE frame. This does not establish the prior opcode
or a complete transitive link. Earlier representative, binding and residual
groups remain separate actions.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- plan-binding-secondary
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- \
  compile-binding-secondary --stage /absolute/source-stage --sdk /absolute/wasi-sdk \
  --cp-headers /absolute/python3.13-header-dir --pybind /absolute/pybind11-root \
  --output /absolute/new-private-binding-secondary-output
```

The additional group uses the same exact source-stage receipt, candidate
header inputs and bounded offline C++11 WASIp1 target profile without the
scheduler overlay. SDK provenance remains partial. Genuine prior measurements,
new deterministic local tests and existing CI are distinct. No complete link,
package import, SQL execution, original L19 result, distribution or hosted Site
activation is claimed.

### Arrow partition-lock and run-end-encoded helper candidates (20.0.0)

Two additional stock core/Acero roles bring the prior independently verified
provider candidates to 97 objects (29,967,739 bytes), with 142 exact prior
owner identities (140 CODE function-index and two address-only). The 14
separately observed strong definitions remain separate. Earlier 95 roles and
measured owners are retained without reclassification.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- \
  plan-providers --group acero-partition-locks --group compute-ree-helpers
```

The additional mixed-profile plan selects two roles and eight measured prior
owner rows. The same explicit compile-only provider action uses the distinct
core and Acero profiles and partially pinned SDK provenance. No full provider
closure, link, original L19 result, guest or Site is claimed.

### DuckDB six engine unity provider candidates (1.3.0)

Five stock native unity roles produced 991,891 bytes of genuine Wasm objects.
The sixth, common types, originally failed on a stock date-part enum's ERA
token colliding with the WASI SDK locale macro. A reversible two-insertion
WASI-scoped push/undef/pop overlay preserves the enum tokens. Real
preprocessing confirmed the literal enum token and absence of qualified ERA
or numeric-expansion tokens; the corrected role then produced 1,092,162 bytes.
The prior five successes were not replayed. Across all six, 2,084,053 bytes
and 60 prior CODE function-index role-symbol occurrences (34 distinct names)
independently matched exact unique strong definitions and actual Wasm types
and CODE frames. This is not prior opcode proof or complete transitive closure.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- plan-engine-unity
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- \
  overlay-era --stage /absolute/source-stage --output /absolute/new-private-era-overlay
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- \
  compile-engine-unity --stage /absolute/source-stage --sdk /absolute/wasi-sdk \
  --cp-headers /absolute/python3.13-header-dir --pybind /absolute/pybind11-root \
  --output /absolute/new-private-engine-unity-output
```

The separate source-only overlay does not modify the stock stage. The future
compile-only group applies its overlay only to the previously failed role and
requires actual lexical preprocessing before that compile; earlier groups
remain distinct. The original MIT notice remains included. Public deterministic
fixture tests, genuine prior compile results and existing archive CI are
separate; the new public compile action was not replayed. SDK provenance
remains partial. No native family closure, link, package import, SQL execution,
original L19 result, distribution or hosted Site activation is claimed.

### Polars WASIp1-only LZ4 source profile (1.30.0)

The separate LZ4 source profile checks the exact official registry archive
and all 219 source files, applies one reversible condition in `build.rs`
only for `wasm32-wasip1`, and preserves the original MIT wrapper notice.
A genuine representative C translation unit with the stock shim include
path used the three Rust-specific allocation shims; changing only that include
path used ordinary typed SDK malloc/free/calloc instead. This is a measured
representative compile, not Cargo-emitted native code or a full link.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run polars stage-lz4-wasip1-profile.py -- \
  --archive /absolute/lz4-sys-1.11.1+lz4-1.10.0.crate \
  --output /absolute/new-private-lz4-profile
```

The portable CLI was genuinely executed on a pinned copied official archive:
219 output files (1,705,647 bytes), 45 directories, independently verified exact
source pins/modes, inverse edit and notice. The output's `crate` directory is
the separate private Cargo path-patch candidate, not a modification to the
published lock or source. The independently measured private candidate lock
changed only the registry-to-local LZ4 identity (439 other records unchanged),
and the metadata-only graph retained 248 units and 582 edges with only three
LZ4 unit origin/source-role changes. A relocated genuine metadata-only graph
matched that patched graph. The existing stock verifier remains unchanged
and does not accept the patched graph as stock.

The source-only helper neither runs Cargo nor compiles. Deterministic local
fixtures and the existing archive CI are separate from the genuine measurements.
Actual Rust staticlib build, executed build scripts, PyInit, Python registration,
strict final link, original L19 calculation, distribution and hosted Site
activation remain unverified. No private graph, lock, source archive or compiled
artifact is published.

### Verify the measured Polars LZ4-patched graph

The separate read-only verifier checks both exact 440-package private diagnostic
locks, including the sole registry-to-local LZ4 identity/checksum change and
439 unchanged records. It recognizes only the three actual LZ4 derivative
unit roles, normalizing their package origins and source-role fields in memory
for comparison with the unchanged stock graph verifier. The actual patched
metadata graph remains distinct, with 248 units, 582 edges, 133 registry, five
Git, 19 workspace and one derivative active package; 142 of the original 275
candidate registry archives are inactive.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run polars verify-lz4-patched-graph.py -- \
  --graph /absolute/captured-patched-unit-graph.json \
  --stock-lock /absolute/stock-diagnostic/Cargo.lock \
  --patched-lock /absolute/patched-diagnostic/Cargo.lock \
  --workspace /absolute/polars-workspace --cargo-home /absolute/cargo-home \
  --derivative /absolute/lz4-wasip1-profile/crate
```

Use the actual absolute roots from the captured graph. The genuine portable
CLI verified the existing captured relocated graph (258,431 bytes) and exact
private diagnostic lock copies, returning the same stock comparison semantic
pin. Separate independent receipt readback matched the actual CLI result and
private lock metadata without rereading the graph or locks. The optional
`--published-lock` was not used in this CLI; prior unchanged-published-lock
evidence remains separate. No supplied graph or lock is rewritten. The 16
local deterministic fixture tests, separate neutral derived projection and
existing CI do not constitute native execution. No Cargo, Rustc, build scripts,
strict link, guest or Site change is performed by this verifier.

### Arrow Dataset and Python provider candidates

The two new stock groups extend the prior 97 roles to 108 genuine target
objects (32,587,245 bytes in the prior measured attempts). The five Dataset
roles produced 1,594,423 bytes and matched 25 prior role-symbol occurrences
covering 22 distinct strong typed owner names. The six Python roles produced
1,025,083 bytes and matched 20 distinct strong typed names, of which 16 had
prior CODE function-index relocation evidence and four had other relocation
evidence only. The new 42 owner identities bring the finite manifest roster
to 184, with 14 separately observed Acero definitions not counted again.
These are actual prior compile-only observations, not proof of call opcodes
or complete transitive closure.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- \
  plan-providers --group dataset-residual --group python-residual
```

The selected roles have distinct Dataset and Python export profiles. Future
compilation requires the exact listed archive and generated/header inputs;
the Dataset profile additionally names Thrift and Boost include roots, for
which newly selected unpinned dependencies fail closed. The Python profile
additionally requires the exact CPython and NumPy headers and other listed
generated API/header roles. Build-host restrictions and partial SDK provenance
remain explicit. See the recipe README for the full local input route.
No prior raw object or private source is published, and these plan/fixture
tests do not rerun source generation or compilation.

### DuckDB common, exception and function unity candidates

Three separate native unity roles were actually compiled: two stock successes
(461,455 bytes) and a corrected common unity (1,490,817 bytes), totaling
1,952,272 bytes. Independent Wasm type, strong-definition and CODE-frame
evidence matched 190 prior CODE function-index role-symbol references
(49 distinct names): 181/44 for the corrected common role and 9/5 for the
two earlier stock successes. Prior failures remain evidence, and the
earlier stock objects were not recompiled in the corrective attempt.

The source-only transform uses reversible, narrow WASI insertions to retain
the qualified ERA enum token and the existing isatty branch while selecting
an 80-column formatting default. This default was observed in preprocessing,
not measured as terminal behavior. The stock wrapper is unchanged and the
existing ERA header overlay is reused. Actual lexical preprocessing and
dependency evidence selected all four overlay paths and excluded their stock
counterparts; the corrected compile observed 1,359 dependencies, 12 warning
lines and no error lines.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- plan-common-unity
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- \
  overlay-common --stage /absolute/source-stage --output /absolute/new-private-common-overlay
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- \
  compile-common-unity --stage /absolute/source-stage --sdk /absolute/wasi-sdk \
  --cp-headers /absolute/python3.13-header-dir --pybind /absolute/pybind11-root \
  --output /absolute/new-private-common-output
```

The separate compile group applies the overlay and the explicit stock fallback
only to the corrected role; actual preprocessing and compiler dependencies
must meet the overlay gate. Existing five candidate groups retain their
separate scopes. The original MIT notice is unchanged. These recipes and
their local fixtures are not full native linkage, Python imports, SQL
execution, original L19 results, guest code execution or Site activation.
Existing archive CI remains separate.

### Arrow Dataset writer/init and Python helper candidates

The new two Dataset and three Python stock source roles extend the finite
provider manifest from 108 to 113 roles. Prior actual compile-only objects
total 32,965,141 bytes across those 113 roles. The two Writer/init objects
(208,244 bytes) matched six prior role-symbol rows across five distinct
strong typed owners: five CODE function-index rows (16 relocations) and
one legacy Initialize row for which no captured reference was available.
The three Python helper objects (169,652 bytes) matched 52 prior CODE
function-index role-symbol rows across 43 distinct strong typed owners
(167 relocations). Eight additional exact typed candidates (23 relocations)
are actual weak definitions (flags 5) with CODE frames and COMDAT membership,
not strong definitions or final linker decisions. The prior strong-only
target remains HOLD. Independent saved-artifact readback confirmed all
three exact native objects and the separate weak evidence.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- \
  plan-providers --group dataset-writer-init --group python-helper-residual
```

The plan selects five roles, 48 strong owner identities and eight separate
weak candidates. Across all 113 roles the manifest records 232 prior strong
owner identities (226 with CODE function-index evidence, six other-only)
and eight weak candidates, plus the previously separate 14 observed strong
Acero definitions. The plan and compile-only receipt/stdout retain
`priorStrongOnlyTargetHOLD` for selections containing the measured weak
candidates. Compilation alone cannot promote that prior typed gate or
determine the final linker choice. The distinct Dataset/Python source and
header profiles remain required. The public CLI checks pins and dependencies;
it does not re-decode the resulting Wasm machine symbols. Neither source
archives nor raw object bytes are published. Local fixture tests and existing
archive CI are separate from the actual prior target evidence; complete link,
original L19 result, guest and Site activation remain unverified.

### DuckDB additional binding and standalone PostgresParser candidates

Four separately selected genuine stock source roles cover Python value
conversion, Python objects, NumPy raw array wrapping, and the standalone
C++ PostgresParser wrapper. Prior actual compile-only output totaled
683,723 bytes of Wasm relocatable objects (4,457 dependency entries,
28 warning lines and no error lines). Same-attempt independent typed
machine evidence matched 13 named prior CODE function-index role-symbol
rows (12 distinct names, 57 relocations) to unique strong definitions
and exact Wasm wires and CODE frames. One additional aggregate-only
PythonObject::Initialize reference matched an actual strong definition,
wire and CODE frame; the aggregate did not retain its caller. This is
index relocation and provider-candidate evidence, not opcode, linker
closure or runtime proof.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- plan-binding-postgres
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- \
  compile-binding-postgres --stage /absolute/source-stage --sdk /absolute/wasi-sdk \
  --cp-headers /absolute/python3.13-header-dir --pybind /absolute/pybind11-root \
  --output /absolute/new-private-binding-postgres-output
```

This is a separate stock-only group with no overlay or prior-group replay.
The existing exact source-stage receipt, 47 include-directory roles, CPython
and pybind11 candidate header pins, SDK anchors, and bounded offline compiler
policy apply. The Linux x86-64 build host and wasm32-wasip1 target are distinct;
the SDK's complete provenance is not claimed. The public recipe contains
only stock source paths, SHA-256/Git identities and measured role/type
metadata; it does not supply third-party source, copied code or derivative
binaries. The original DuckDB MIT notice remains unchanged; third-party
PostgresParser/libpg_query license applicability is not independently
established and its distribution remains HOLD. Local deterministic
fixtures and existing archive CI are separate from prior native evidence.
No linked package, SQL execution, original L19 result, guest or Site is
claimed.

### DuckDB cast and buffer native unity candidates

The two genuine stock common_operator and storage_buffer unity roles were
independently measured as actual WASIp1 relocatable objects totaling 659,843
bytes, with 1,651 dependency entries, nine warning lines and no errors.
Three actual published wrapper include routes join cast operators, string
conversion and buffer handle implementations to those two unity sources.
The separate plan records six exact stock source/header identities by
SHA-256 and Git.

Twenty-three prior aggregate callable names matched exact unique strong
definitions, Wasm wires and actual CODE frames in their expected owners.
The earlier 29-role measured graph aggregate contained 50 role occurrences
and 920 CODE function-index relocations for those names; it did not retain
individual caller identities. Two different TryMultiply names, with 33
older aggregate relocations, were excluded rather than inferred as matched
providers. The actual same-capture typed follow-up found neither definition
in these two objects and observed exact unresolved wires with 30 and four
new CODE function-index relocations in common_operator. Those 34 new
references remain distinct from the older 33; neither global absence nor
final link selection is established.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- plan-cast-buffer
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- \
  compile-cast-buffer --stage /absolute/source-stage --sdk /absolute/wasi-sdk \
  --cp-headers /absolute/python3.13-header-dir --pybind /absolute/pybind11-root \
  --output /absolute/new-private-cast-buffer-output
```

The separate stock-only compile group verifies exact stage/source/input pins
and the three exact lexical include routes in the stock wrappers. The
existing 47 include roles, partial SDK provenance, candidate Python headers
and bounded offline Linux x86-64 compiler-host policy apply; target output
is wasm32-wasip1, not a Linux binary. No prior group or overlay is selected
by this command. The original MIT notice remains unchanged and the
PostgresParser/libpg_query distribution HOLD remains separate. No copied
source, raw object, full link, runtime import, SQL execution, original L19
result, guest or Site is supplied. Deterministic fixtures and existing
archive CI are separate from the prior actual machine evidence.

### Arrow Dataset projector and second scanner candidate (20.0.0)

The provider recipe now lists 115 distinct stock candidate roles and retains
the prior 113-role evidence unchanged. The 115 prior objects total
33,222,166 bytes. The newly selected projector and
scan_node objects were genuinely compiled for wasm32-wasip1 in
the existing Dataset CXX17 diagnostic profile: 19,896 and 237,129 bytes
respectively, with 623 and 814 current dependency entries. Independently
decoded and independently read back from private saved version zero,
the two objects supplied two exact strong callable identities:
CheckProjectable (two prior caller rows, three CODE function-index
relocations) and InitializeScannerV2 (one prior plan.cc caller row, one
CODE function-index relocation). These are measured candidate owner matches
with exact Wasm wires and physical CODE frames, not opcode execution or
linker selection.

The cumulative public recipe now records 234 measured strong owner
identities, 228 with prior CODE-index evidence and six other-only; the
separate 14 observed Acero definitions are not added again. The eight
previous independently measured weak-only Python owners and the prior
strong-only target HOLD remain unchanged. The selected two-stock-role
compile action does not recompile the earlier roles.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- plan-providers --group dataset-projector-scan-node
```

The plan is metadata-only; an explicit compile-providers invocation needs
the pinned caller-provided stock source, generated headers, integrated
variants and SDK roots described in the Arrow recipe README. The offline
Linux x86-64 compiler host is distinct from the WASIp1 target. A target
object and independently saved owner proof do not establish full link,
live registry behavior, Python import, the original calculation, guest
or GPT Sites execution. No raw object, third-party source or private
path is included in the public recipe.

### DuckDB scalar-operator stock unity candidate (1.3.0)

One genuine stock native wrapper for add/arithmetic/multiply/subtract
compiled to a 1,810,740-byte WASIp1 object with 1,093 dependency entries,
seven warning lines and zero errors. Independent current machine evidence
confirmed all four actual included implementation dependencies and two
exact strong TryMultiply definitions (flags 4) with matching Wasm wire
(i64, i64, i32) -> i32 and physical CODE indices 429 and 425. Six measured
prior caller/name rows from the 35-role graph carried 68 CODE function-index
relocations (63 and five respectively). The earlier aggregate-only 33
references and the two cast/buffer objects' 34 new unresolved references
remain distinct; the six caller identities are from the measured graph.

The same current machine capture was separately joined against 885 prior
unclosed aggregate CODE names (83,537 index relocations). Twenty-six
unique exact strong candidates covered 34 prior role occurrences and 181
prior index relocations, including the mandatory two above. This is not
26 additional providers, new individual caller identities, or a completed
36-role union or full link.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- plan-scalar-operator
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- \
  compile-scalar-operator --stage /absolute/source-stage --sdk /absolute/wasi-sdk \
  --cp-headers /absolute/python3.13-header-dir --pybind /absolute/pybind11-root \
  --output /absolute/new-private-scalar-operator-output
```

The new command selects the single stock wrapper, not the separately
included multiply.cpp implementation; verifies exact staged source and
Git pins, lexical wrapper include routes and actual four selected
dependencies; uses the existing 47 include directories on a bounded
offline Linux x86-64 compiler host targeting wasm32-wasip1. No overlay
or previous group is selected. The original MIT notice stays unchanged
and PostgresParser/libpg_query third-party distribution HOLD remains.
The public recipe contains hash-pinned source identities and measured
typed metadata only, no copied source or raw objects. Deterministic
local fixtures and existing archive CI are separate from the prior
actual compile; link, runtime import, SQL result, guest and Site remain
unverified.

### Arrow Python reader and benchmark candidates (20.0.0)

The new source-pinned `python-reader-benchmark` group extends the existing
115-role finite provider roster to 117 genuine stock candidate roles
(33,257,201 bytes across the prior actual compile-only objects). Two
previously compiled WASIp1 CXX17 Python-profile objects measured 881 bytes
(benchmark) and 34,154 bytes (IPC), with 811 and 857 dependency entries
respectively; both had zero warning and error lines. Their exact actual
strong definitions, wires and physical CODE frames were independently
decoded and independently read back from saved private version zero.

Three distinct prior measured callable identities matched the new owners:
Benchmark_PandasObjectIsNull, PyRecordBatchReader::Make and
CastingRecordBatchReader::Make, each with one prior CODE function-index
relocation. This records prior machine evidence, not execution of the
referred-to opcode or final archive selection. The cumulative public recipe
records 237 measured strong identities (231 with prior CODE function-index
evidence, six other-only); the earlier 14 observed Acero definitions are
separate and are not added again. The eight earlier independently measured
weak Python definitions and their strong-only target HOLD remain unchanged.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- plan-providers --group python-reader-benchmark
```

The metadata-only plan and explicit compile-providers action use the
existing Python provider profile and locked inputs. As documented in the
recipe README, the offline Linux x86-64 compiler host is distinct from
the wasm32-wasip1 target. The target CPython/NumPy headers and other
dependencies must be supplied from the named input roots; partial SDK
provenance is not a complete toolchain reproducibility claim. No copied
third-party source, raw object, private path, full link, COMDAT survival,
Python import, original calculation, guest or Site is supplied. Local
deterministic fixture results and existing archive CI remain separate
from prior actual target evidence.

### DuckDB function-cast and storage-statistics stock unity candidates (1.3.0)

Two further genuine stock native unity wrappers were previously compiled
for wasm32-wasip1, separately from the earlier scalar-operator candidate.
The function-cast object measured 2,458,937 bytes, with 1,117 dependency
entries, eleven warning lines and zero errors. The storage-statistics
object measured 156,096 bytes, with 1,070 dependency entries, three warning
lines and zero errors. Both prior actual objects were independently
machine-decoded and independently verified after private saved version-zero
readback. The actual strong definitions and physical CODE frames have the
same Wasm wires as the measured prior caller symbols; this is not execution
of the referred-to opcode, linker extraction or final survival.

For function-cast, the included default_casts.cpp stock implementation
supplied two exact HandleCastError definitions (two independent source
definition signatures, not its separate call site). Three measured prior
caller/name rows in the 36-role graph carried 105 CODE function-index
relocations to those two names. All nineteen genuine wrapper include
routes were verified in the actual dependency list. The same capture
separately intersects six unique prior unclosed aggregate names,
eight role occurrences and 118 CODE-index relocations, including the
mandatory two; no additional individual caller is inferred.

For storage-statistics, the included numeric_stats.cpp stock implementation
supplied six exact strong NumericStats definitions (Min, Max, HasMinMax,
CreateEmpty, SetMax and SetMin). Six measured prior caller/name rows in
the 36-role graph carry 134 CODE function-index relocations, and all nine
wrapper implementation dependencies were verified in the actual output.
The same capture separately matched ten unique strong exact candidates,
ten prior role occurrences and 162 prior CODE-index relocations, including
the mandatory six; four additional BaseStatistics identities remain
aggregate-only. These independently measured candidate matches are not
a 38-role full union or a final link. The separate LogicalType serialization
and BufferManager implementation owner HOLDs are not claimed as closed.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- plan-function-cast
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb target_candidate.py -- plan-storage-statistics
```

Each plan is metadata-only, and the corresponding explicit compile
action selects its one genuine stock wrapper, not a separately compiled
underlying implementation, overlay, or earlier group. The exact source
stage and input roots, 47 include directories, partial SDK provenance,
bounded offline Linux x86-64 compiler-host policy and wasm32-wasip1 target
remain separate. See the DuckDB recipe README for explicit absolute
operands and fresh private output directory. The unchanged original MIT
notice and separate PostgresParser/libpg_query distribution HOLD remain
applicable. No copied stock source, raw object, private input path,
full link, import, SQL/original calculation result, guest or Site is
supplied. Local deterministic fixtures and existing archive CI are
separate from prior actual target evidence.

### Arrow bit, decimal, datum, builder and buffer stock utility candidates (20.0.0)

The finite public provider roster adds six previously compiled stock utility
roles: `bit_block_counter.cc`, `bitmap_ops.cc`,
`bit_util.cc`, `bit_run_reader.cc`, `basic_decimal.cc` and `decimal.cc`.
The four bit utility objects measured 34,944 bytes in total and 2,361
dependency entries; sixteen measured strong identities matched 145 prior
caller/name rows with 4,879 CODE function-index relocations. The two decimal
objects measured 132,758 bytes and 1,292 dependency entries; 97 measured
strong identities matched 263 prior caller/name rows with 3,233 CODE
function-index relocations. Actual target objects, wire and CODE evidence,
and saved private version-zero readbacks were independently verified.
These candidate owner matches do not assert execution of the corresponding
opcode, archive extraction, final body survival or complete link.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- plan-providers --group bit-utilities
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- plan-providers --group decimal-utilities
```

The new `datum-builder-buffer` group adds the three previously compiled
stock roles `array/builder_base.cc`, `datum.cc` and `buffer.cc`. Their actual
objects measured 224,870 bytes in total, 2,072 dependency entries, four
warning lines and zero errors. Independent machine decoding and fresh
private saved-version-zero readback confirmed 29 distinct matching strong
definitions (flags zero), 258 measured prior caller/name rows, and 1,580
prior CODE function-index relocations. Three other measured free Builder
identities, across thirteen prior rows and 193 relocations, have no exact
D or U occurrence in these three current roles. Their owner target remains
HOLD in this finite cohort; no global absence or alternative owner is
inferred.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow arrow_recipe.py -- plan-providers --group datum-builder-buffer
```

The cumulative finite recipe is now 126 genuine stock candidate roles,
33,649,773 bytes across their prior actual compiled objects, and 379
measured strong owner identities (373 CODE function-index, six other-only).
The fourteen earlier observed Acero definitions remain separately counted;
the earlier eight weak identities are not promoted to strong.

Each metadata-only plan and explicit selected compile-providers action uses
the locked stock source and existing target core profile. The offline Linux
x86-64 compiler host remains distinct from the wasm32-wasip1 target; partial
SDK provenance does not establish the complete dependency environment.
Previously measured eight weak definitions remain separate from strong-only
owner matches and their strong target HOLD remains. No copied third-party
source, raw object, private input path, full link, COMDAT survival, Python
import, original calculation, guest or Site is supplied. Local fixture and
the existing archive CI results remain distinct from prior actual target
evidence.
