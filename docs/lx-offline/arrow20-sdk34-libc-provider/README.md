# Public Arrow20 / WASI SDK34 strict libc provider gate

This is a single new public-only experiment. It does not repeat the macro,
declaration syntax or llvm-nm metadata actors from the preceding platform
gate. That gate accepted the wasm32/WASIp1 macros and chosen header call
shapes; its remaining archive metadata classifier stopped at an unknown
header shape. A declaration is not a definition or a functional implementation.

## Scope and authorities

The exact preceding public source is pinned byte-for-byte and its unchanged
V4 monitor, original V6 public input recipe, official Arrow20 and WASI SDK34
archive pins, bounded archive extraction and network isolation are reused.
Only this new dedicated branch triggers the job, once on its first push
attempt. The selected installed `bin/wasm-ld` is resolved to its exact
canonical public SDK archive member and rejoined to its extracted manifest
pin and stat identity. The exact `wasm32-wasip1/libc.a` is the sole link
operand, rejoined to its public archive manifest hash/stat and archive magic
before the actor. No libdl.a, libpthread.a, other library, arbitrary linker
script, generated/handwritten probe object, dynamic library, replacement
function, weak-permission linker flag, native compiler, or guest is used.

SDK34's public LLVM source revision is
`895aa2c896ada719451be2e3673c83da8ddf1141`: [Driver.cpp](https://github.com/llvm/llvm-project/blob/895aa2c896ada719451be2e3673c83da8ddf1141/lld/wasm/Driver.cpp)
explicit required exports force lazy extraction, [Options.td](https://github.com/llvm/llvm-project/blob/895aa2c896ada719451be2e3673c83da8ddf1141/lld/wasm/Options.td)
provides the fixed options (including one thread), and
[Writer.cpp](https://github.com/llvm/llvm-project/blob/895aa2c896ada719451be2e3673c83da8ddf1141/lld/wasm/Writer.cpp)
has the explicit missing-required-export error.
[Symbols.cpp](https://github.com/llvm/llvm-project/blob/895aa2c896ada719451be2e3673c83da8ddf1141/lld/wasm/Symbols.cpp)
and [InputFiles.cpp](https://github.com/llvm/llvm-project/blob/895aa2c896ada719451be2e3673c83da8ddf1141/lld/wasm/InputFiles.cpp)
define trace and archive-member spelling. The public wasi-libc source
revision `f3e872871c6fb77db9727a18ab812a1a8f6e85ce` has explicit source
lists and a separate `libdl.a` unsupported implementation; that library is
not selected as a replacement. Source lists alone do not prove a binary
provider absent.

## One actual strict link

Direct selected SDK linker (canonical lld uses `-flavor wasm`), wasm32,
one thread, no entry, fatal warnings, report all unresolved symbols.
Each exact required exported function is demanded explicitly:
`pthread_atfork`, `dlopen`, `dlsym`, `dlerror`.
No undefined-permission flag or custom implementation is added.

The unchanged V4 PIDFD monitor has a fresh independent guard, hard 384 MiB
child and 128 MiB parent, protected 5 GiB, 896 MiB envelope, one assigned
CPU each, 2ms first-second then 25ms absolute cadence, existing terminal
transition checks, actual direct owned wait and PIDFD-ready evidence. Full
inherited output accounting includes scratch and controls, at most 32 MiB
for this one role and the original aggregate/reservation ceilings. No
threshold is relaxed. The existing fixed stage label metadata is only the
monitor's control filename; the public result counts one linker actor.
A successful direct release is emitted before any post-link parser, so a
parser HOLD cannot hide successful child telemetry.

If link RC0, the linked image (at most 1 MiB) is read only under a fresh
128 MiB parent / protected 5.5 GiB typed proof guard with the existing
640 MiB typed envelope, before/after/final HWM and wall limits. The parser
requires unique exact function exports, no import or start section,
no relocatable linking/reloc custom sections, and non-import physical
CODE frames with these expected wasm32 signatures:

* pthread_atfork: three i32 callback pointers -> i32
* dlopen and dlsym: two i32 operands -> i32
* dlerror: no operands -> i32

The direct definition trace for each exact name must uniquely identify a
member of the sole stock input archive that was also actually extracted
in the fixed why-extract table. One member can supply multiple functions.
Only fixed public symbol names, public member-name digests, actual wire,
body extents/digests, and bounded resource/identity observations are
printed. Unrecognized trace grammar, imports, link/parser condition or
duplicate/missing physical root is HOLD, not inferred compatibility.

If the stock linker returns nonzero, only exact V4 selected-child nonzero
RC1 with a clean direct wait/PIDFD and exact successful saved/emitted
control rejoin may admit explicit observed fixed missing-export names.
Never accept a late-recovered cap or unknown release. Other diagnostic
lines are counted, not copied or interpreted. The job stays HOLD/nonzero;
a particular missing-export diagnostic does not imply all providers or
all SDK libraries are absent. No complete cause is inferred from unknown
diagnostic text.

No linked module is executed or uploaded. Structural provider proof is
not runtime function behavior, private artifact equivalence, Arrow whole
archive closure, Polars integration or formal L1 completion. No secrets,
private input, expected private digest, cache, artifact, paid service,
extra network after acquisition or manual rerun is requested.
