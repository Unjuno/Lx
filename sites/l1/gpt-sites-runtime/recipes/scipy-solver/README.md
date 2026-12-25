# SciPy 1.15.3 WASIp1 solver reconstruction

This is a **portable offline reconstruction recipe**, not a hosted deployment.
It is in the existing GPT Sites runtime tree so future native WASI material can
be reproduced for that integration. Nothing here activates an executor,
changes a Sites revision, or runs a guest. No upstream source, generated C,
compiled object, private local path, or archive is published by this recipe.

## Evidence boundaries

- The official SciPy 1.15.3 source archive and 152 selected roles are pinned
  by SHA-256 and Git blob hash; these include 136 Fortran roles, seven
  controls, six required headers and three notices.
- 48 reversible source patch stages (45 distinct source roles, 226 exact line
  operations) were measured and independently verified. Diagnostic one-element
  arrays preserve genuine IVOUT/VOUT read-only behavior; complex operations
  use the real f2c typed intrinsic contract; the serial CGS helper receives
  caller-owned workspace through its separate eight-argument helper.
- All 136 genuine host f2c source generations completed and were independently
  verified, 2,058,494 bytes of generated C. The generated-source pins are
  recorded for **cold reproduction**, not a reason to rerun completed local
  work. The reconstruction CLI has eight deterministic offline tests, all 226 measured line operations and five source transforms were checked against held exact evidence, and its Wasm contract parser was checked against the five actual independently verified target objects. Its
  complete cold build with the supplied upstream archives has not been
  rerun solely to duplicate this evidence.
- Five representative target C17 objects (ARPACK `ssaupd` and PROPACK
  `s/d/c/z lansvd`) were independently measured: 33,120 bytes, public
  i32-returning parameter counts 18/25/25/27/27, six scoped COMMON data U
  references with actual relocations. These five pass APROD through; they
  do not prove direct callback invocation, the other 131 target objects,
  a final archive, link, a scientific answer, or a hosted runtime.
- The current exact F2PY module callbacks for all four PROPACK precisions are
  local Wasm functions of type i32×8 → void. The source census identified
  8 direct APROD caller roles (12 call sites), 140 COMMON declarations across
  90 roles, 44 lexical global-name collision candidates, and two
  precision-specific `bbcom_` storage definitions requiring distinct
  ownership. Target caller adaptation, family namespace closure and typed
  numerical/runtime provider closure are separate prerequisites.
- No old native archive byte equivalence, formal L1 execution, original
  PyMC sample, or Site certification is implied. Any later distribution
  requires its own complete upstream/license/notice gate.

## Local commands

Use Linux x86_64 with Python 3, a locally built **trusted stock f2c 20240504**
from the fixed archive in `recipe.json`, a C preprocessor (the measured host
uses GCC 14), and the pinned WASI SDK 34.0 Linux x86_64 distribution. The
upstream f2c archive SHA-256 is the observed authenticated archive pin;
the published independent checksum was MD5, not an upstream SHA-256.
The f2c executable is explicitly supplied rather than downloaded or built
by this script. Output C pins enforce the actual reproduction boundary.

```sh
python3 -B reproduce.py check-manifest
python3 -B -m unittest discover -s . -p 'test_*.py'
python3 -B reproduce.py verify-source scipy-1.15.3.tar.gz

# Set F2C_SOURCE_ARCHIVE to the verified local archive named by its pin.
# Explicit cold source generation only; choose a new private output directory.
python3 -B reproduce.py sourcegen scipy-1.15.3.tar.gz \
  --f2c-source-archive "$F2C_SOURCE_ARCHIVE" \
  --f2c ./tools/f2c --cpp ./tools/cpp-14 \
  --out solver-generated

# Explicit five representative Wasm C17 compiles only, not a link.
python3 -B reproduce.py compile-representatives solver-generated \
  --sdk ./wasi-sdk \
  --sdk-archive wasi-sdk-34.0-x86_64-linux.tar.gz \
  --f2c-header ./f2c.h --out solver-target-five
```

Archive members are selected by literal names and verified individually; no
`extractall` or install. The script uses private exclusive output creation,
bounded owned child process groups with network socket syscalls denied, the
same default f2c semantics, and the genuine WASIp1 SDK. A changed source,
patch anchor, generated C pin, SDK tool, dependency set, actual public Wasm
type, scoped COMMON relocation or expected representative object pin is a
HOLD, not permission to relax the checks. Tool and role failures are
retained in the fresh local output. The recipe never requests network
downloads, starts any guest, creates a native archive, or links a module.

The source roster and patch plan contain only public upstream names and
hashes, operation metadata, authored declaration/ABI checks, and measured
output hashes. Upstream sources and the genuine f2c header must be supplied
locally. The historical provider objects and full integration materials
remain separate prerequisites; this recipe supplies no fake replacements.

## Upstream license references

The patch manifest stores SHA-256 anchors of original lines, not their text.
The new local declaration/operation metadata is only the minimal reversible
recipe; no upstream Fortran source or generated C is included. Consult the
SciPy source distribution's `LICENSE.txt`, `LICENSES_bundled.txt`,
`scipy/sparse/linalg/_eigen/arpack/ARPACK/COPYING`, and
`scipy/sparse/linalg/_propack/PROPACK/license.txt`, plus the f2c source
package's `Notice`. The three bundled/solver notice files are individually
pinned in `sources.json`. This is not a determination that all notices for a
future linked module or public binary distribution are complete.

## Optional measured ABI candidate stage

The prior five target objects revealed 17 callable U/D mismatches against seven genuine LP64 numerical providers. The new five candidate sources make only exact, reversible call/prototype changes: preserve the numeric arguments; omit only unsupported hidden character-length arguments; use the real provider's void subroutine result or single-precision `slamch_` result. In addition, two genuine direct PROPACK callers (real `sgetu0` and complex `zlanbpro`) use the actual eight-argument void callback signature without changing any argument expression, including transpose/conjugate transpose. Their COMMON declarations use the same separate family namespaces. All seven new objects were compiled independently and their 17 exact numeric wires and three actual callback `call_indirect` type relocations verified. This does **not** close all other numerical provider imports of the two direct callers or all duplicate/global/data/provider roles.

The new entrypoint `abi_candidates.py` uses the existing generated output tree from the successful sourcegen stage, the same pinned toolchain/header, and a locally supplied matching LP64 archive. It verifies only the seven exact selected member bytes and genuine machine definitions at their recorded offsets, not whole-archive equivalence. No provider archive is shipped or downloaded. It builds separate candidate objects in a fresh output directory, and requires exact measured source/object hashes, callable types and relocation counts.

```sh
python3 abi_candidates.py check-manifest
python3 abi_candidates.py verify-providers "$LP64_ARCHIVE"
python3 abi_candidates.py compile "$GENERATED_ROOT" \
  --sdk "$WASI_SDK_ROOT" --sdk-archive "$WASI_SDK_ARCHIVE" \
  --f2c-header "$F2C_HEADER" --lp64-archive "$LP64_ARCHIVE" \
  --out "$ABI_CANDIDATE_OUTPUT"
```

No archive assembly, final link, guest execution, numerical SVD oracle, or GPT Sites activation occurs. The earlier candidate artifacts remain separate. This recipe includes no generated upstream C body or binary; the notice and future binary distribution gate above remains applicable.

### Full family candidate stage (optional, compile-only)

The complete 136-role measured family roster extends the seven representative ABI candidates. This stage uses exact public source generation and reversible candidate source transformations, scopes collisions among the five solver groups, separates the shared F2PY-owned COMMON storage from the two private precision workspace definitions, and applies only the measured eleven selected LP64 provider interfaces. No compiled artifact is included.

```sh
python3 -IB family_candidates.py check-manifest
python3 -IB family_candidates.py verify-source-plan "$GENERATED" --family all
python3 -IB family_candidates.py compile-family "$GENERATED" --family ARPACK --sdk "$WASI_SDK" --sdk-archive "$SDK_ARCHIVE" --f2c-header "$F2C_HEADER" --lp64-archive "$LP64_ARCHIVE" --out "$ARPACK_OUTPUT"
python3 -IB family_candidates.py compile-family "$GENERATED" --family PROPACK --sdk "$WASI_SDK" --sdk-archive "$SDK_ARCHIVE" --f2c-header "$F2C_HEADER" --lp64-archive "$LP64_ARCHIVE" --out "$PROPACK_OUTPUT"
```

The recorded independent compile-only evidence is 136 exact candidate object pins (135 newly compiled and one independently verified retained prior candidate), 24 public strong callable definitions, 380 internal callable joins, 130 selected numerical callable joins, no duplicate strong symbol or internal callable mismatch, and 12 actual direct APROD indirect-call type relocations. The combined graph still has 512 unjoined callable role/symbol occurrences across 120 distinct names beyond the known eleven-provider and internal joins. This does not establish full DATA resolution, complete provider closure, historical archive identity, numerical behavior, linking, guest execution, or a GPT Sites activation. The cold command is a reproducible candidate procedure, not a claim of a second full cold reproduction. It fails closed against the measured exact source and object pins. License and third-party notice requirements already described above remain applicable; no source or binary archive is redistributed.

The pure public source algorithm was also executed on independently captured, exactly pinned derived source controls: all 82 ARPACK and 54 PROPACK candidate C sources were reconstructed from their generated stock identities and matched the measured final byte sequences. This is actual 136-role source reproduction evidence (not only synthetic fixture tests). It is distinct from a second cold native build. Further finite provider inspection is a separate closure task and can reveal genuine ABI mismatches in these preserved first-family candidates; do not link them on this evidence alone.

### Optional measured provider corrections (changed roles only)

The second candidate stage retains the independently measured first-family roster and corrects only 71 source roles whose actual caller/provider wire mismatch was measured. The remaining 65 exact earlier candidates are not recompiled by this command. The measured changes preserve non-length argument bytes, remove only exact trailing hidden-length literals where required by the actual pinned provider signature, change discarded subroutine result declarations to void, and preserve original double-expression consumer precision by explicit conversion after a genuine float-return provider call. The distinct f2c s_copy correction changes only its exact block-scope builtin declaration return type; all 74 actual source call bytes and four arguments remain unchanged.

```sh
python3 -IB provider_corrections.py check-manifest
python3 -IB provider_corrections.py verify-providers --lp64-archive "$LP64_ARCHIVE" --runtime-archive "$F2C_RUNTIME_ARCHIVE"
python3 -IB provider_corrections.py verify-source-plan "$GENERATED" --family all
python3 -IB provider_corrections.py compile-corrections "$GENERATED" --family ARPACK --sdk "$WASI_SDK" --sdk-archive "$SDK_ARCHIVE" --f2c-header "$F2C_HEADER" --lp64-archive "$LP64_ARCHIVE" --runtime-archive "$F2C_RUNTIME_ARCHIVE" --out "$ARPACK_CORRECTED"
python3 -IB provider_corrections.py compile-corrections "$GENERATED" --family PROPACK --sdk "$WASI_SDK" --sdk-archive "$SDK_ARCHIVE" --f2c-header "$F2C_HEADER" --lp64-archive "$LP64_ARCHIVE" --runtime-archive "$F2C_RUNTIME_ARCHIVE" --out "$PROPACK_CORRECTED"
```

Actual independent corrected target evidence covers 41 ARPACK and 30 PROPACK native roles. The second, exact 136-role machine evidence joins all 380 internal callable and 642 external callable role/symbol occurrences (130 distinct externally used names) with measured definitions, zero direct wire mismatch or unjoined name, 24 public callable definitions, eight callback callers with 12 actual APROD type relocations, 124 scoped COMMON uses and two unchanged private precision COMMON definitions. The prior 277 mismatch occurrences are measured and separately retained rather than erased. This finite direct solver boundary is not a complete transitive provider or DATA closure, a strict final link, a scientific runtime result, or a Sites activation. The cold commands reconstruct candidates and verify exact measured source and object pins; they do not claim a second full cold native execution. The input archives and native code are not distributed.

The exact public pure correction algorithm was then actually executed on the independently preserved 41 ARPACK and 30 PROPACK derived candidate source roles. All 71 corrected source bytes matched the measured final pins, with the earlier 12 source-shape holds retained separately. This pure source reproduction is distinct from the earlier target compilation and does not claim a new cold compiler run or final link.
