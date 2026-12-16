# Offline HiGHS C API certified freight fixture

This is a separate fixed-fixture candidate, not a replacement for the verified SciPy HiGHS profile or the ordinary LX data-job adapter. The proposed guest calls the genuine HiGHS 1.12.0 C API, with no Python runtime or pybind11 binding in the guest. It is not a general-purpose C API job service. The separate deny-only module passed one local offline WASI run, described below. This is not deployed at a Site.

The public [SciPy source recovery](../COLD-PUBLIC.md) provides the exact patched vendored HiGHS and the pinned WASI SDK. Use it through the corrected Meson configuration. Then build only the existing C++ static archive target; this path does not require the killed `highs_bindings.cpp` translation unit. Configuration may still require the original public toolchain prerequisites, including Python/NumPy compiler-side tools. Do not introduce a Linux runtime dependency. On the retained pinned graph, `ninja -t graph` found 709 dependency arcs and a compile of `highs_c_api.cpp`, but none of `highs_bindings.cpp`. The retained genuine thin archive exports `Highs_passLp`, `Highs_passMip`, `Highs_getSolution`, and version queries. A thin archive hash alone is not proof of its referenced members: keep the original member digest checks before using it.

## Proposed build (not executed end to end)

With `U` the authenticated source root and `OUT` a fresh disk-backed case directory, use the existing guarded upstream configuration environment (`SOURCE_DATE_EPOCH=1767225600`, no network wraps). From the directory containing this README:

```sh
B="$U/build/scipy-build"
S="$U/build/scipy-1.18.1/subprojects/highs/highs"
SDK="$U/build/tools/wasi-sdk-34.0-x86_64-linux"
NINJA="$U/build/tools/pylib/bin/ninja"
"$NINJA" -j1 -C "$B" scipy/optimize/_highspy/libhighs.a
python3 -BI fixture.py > "$OUT/freight-fixture.h"
python3 -BI preflight.py "$U" solve_freight.c "$OUT/freight-fixture.h"
"$SDK/bin/clang" --target=wasm32-wasip1 -O2 -std=c17 \
  -I"$S" -I"$B/subprojects/highs/highs" -I"$OUT" \
  -c solve_freight.c -o "$OUT/solve_freight.o"
"$SDK/bin/clang++" --target=wasm32-wasip1 -fwasm-exceptions \
  -Wl,-z,stack-size=1048576 -Wl,--max-memory=100663296 \
  "$OUT/solve_freight.o" "$B/scipy/optimize/_highspy/libhighs.a" \
  -lwasi-emulated-getpid -lwasi-emulated-process-clocks -lwasi-emulated-signal \
  -lwasi-emulated-mman -lsetjmp -lunwind -Wl,--fatal-warnings -o "$OUT/solve_freight.wasm"
```

Treat these as candidate build commands until the actual link, imports, memory declaration and meter pass. Do not add permissive unresolved symbols or unreviewed shims to force a link. A future authorized separate guest must have a durable start/terminal journal, explicit fuel/time/output limits, unchanged 96 MiB ceiling and no automatic replay. This code does not configure launch or hosted deployment.

## Independent numerical acceptance

`fixture.py` pins the two original sparse dataset bytes and checks the complete exact certificates before producing C arrays. Both problems have 31 rows, 60 columns and 120 nonzeros. The C runner issues original C API LP/MILP calls, requests one HiGHS thread and emits two records only for optimal solutions. On actual saved stdout run:

```sh
python3 -BI fixture.py --verify "$OUT/stdout.jsonl"
```

The independent checker requires every variable/row bound, integer constraint, recomputed objective, and equality to the exact certified optimum. Expected objectives are `18457/21` and `898`; the MILP proof covers all eight masks. C API output has a distinct schema and is never represented as SciPy output.

**Staging checks performed:** pinned SDK syntax-only compilation with warnings as errors passed; generated header SHA-256 `24bba6d4f6a492e2ee1a412922c5e1c2f10c174bd2a4c18af47c10c938668587`. The checker accepted values taken from the two already-verified archived calculations when put into test envelopes, and rejected a tampered fractional MILP variable. These are checker tests, not C API solver results. No change to the existing tested SciPy profile or Sites.

**Retained build-input admission passed without linking:** full ordered thin-archive member identity (176 objects, 8,249,402 bytes), 30 compiler dependencies, six SDK tools/config entries, and the then-proposed ten SDK linker inputs resolved by `clang++ -###`. A modified fixture header was rejected. The checker does not produce object code or start a solver. A successful cold build still needs its own admission on the rebuilt inputs.

**First strict native build (2026-12-16 04:43:55–04:43:56 UTC):** wrapper compiled successfully; object SHA-256 `a5f67bcfb3cfd262659edcefe62457a810c609e057ac19bcd42eb942831a7714`. Link rejected missing `__cpp_exception`, `__wasm_lpad_context` and `_Unwind_CallPersonality`; terminal SHA-256 `67f6485db51038c9652ddc3003a6792b6573f7d1a666ffe6f751b8090f6ab128`, linker log SHA-256 `5ec9c7feb14ebf7abd92c0d311b86c62d9d42385eb2bd8446c0fbc2080c0bb96`. No guest or successful Wasm link. The verified historical linker command includes `-lunwind`, and exact SDK EH `libunwind.a` (`7f54f7d31f7c31cf7921b7ea1c4addda6c72771eecf33a34cf491d8033d2feb9`) defines all three; the proposed correction adds only this pinned archive. The first blocked receipt is immutable. A corrected strict link remains a separate authorized attempt.

**Corrected link-only attempt:** [link-receipt.json](link-receipt.json) records a successful strict link, validation of raw and metered modules, and the separate **blocked** import admission. No new compilation or guest occurred. The ABI includes three forbidden capability imports: `environ_get`, `environ_sizes_get`, and `path_open`. Do not run that artifact or relax the gate.

Read-only disassembly of the pinned raw binary identifies the direct callers as SDK libc's local `__wasi_environ_get`, `__wasi_environ_sizes_get`, and `__wasi_path_open` wrappers. SDK `getenv` is used by locale selection and unwind diagnostic logging. `fopen` is called from HiGHS option logging, optional improving-solution output and explicit model/solution I/O. The fixed fixture supplies neither a log filename nor an improving-solution filename and never invokes files; this does not make the imports acceptable.

A candidate can deny these capabilities at the local ABI boundary instead of changing the optimization algorithm: provide local functions that report an empty environment and unconditionally return NOTCAPABLE for path opening, with no forwarding. For any separately reviewed implementation, keep the strict import gate unchanged and require that all three forbidden imports are actually absent after linking. Leave the original validated numerical profile alone. This is a design proposal, not a compiled capability trim or an approved guest.

## Separate deny-only candidate: static admission passed

[`deny_capabilities.c`](deny_capabilities.c) is the only candidate source addition. Compile it separately with the pinned WASI SDK (`--target=wasm32-wasip1 -O2 -std=c17 -Wall -Wextra -Werror`); supply the resulting object alongside the exact fixture object in the strict link command. Use only these extra linker arguments:

```text
-Wl,--wrap=__wasi_environ_get
-Wl,--wrap=__wasi_environ_sizes_get
-Wl,--wrap=__wasi_path_open
```

The new wrapper returns zero sizes for an empty environment and always returns NOTCAPABLE for path opening. It does not read a path, write an opened descriptor, call the host, or replace the solver. Source-to-IR inspection confirmed those behaviors, with all signatures checked against the exact SDK. The fixture object reproduced byte-for-byte and all genuine HiGHS members remained pinned. The separate [static admission receipt](deny-admission-receipt.json) records 11 WASI imports with all three forbidden imports removed, an explicit 96 MiB memory maximum, and complete entry/loop instrumentation. Existing denied imports remain denied. The raw and metered module both passed Wasm validation. **No guest or numerical execution has been performed for this new candidate.** A later guest needs an exact artifact pin, no preopened directories, no inherited environment, bounded input/output and time/fuel guards. The old rejected candidate remains rejected.

## Exact one-run host

`run_once.mjs` (SHA-256 `45c63d4a36b803eafd850aecc8f19118682370866aba55321dcd13f2525f725c`) admits only the 7,711,069-byte deny-only module. Node 24.24.0 check:

```sh
node --wasm-max-mem-pages=1536 run_once.mjs CANDIDATE.wasm verify
```

This actually passed on the exact admitted artifact: 11 exact imports, private 20/1536-page memory, no automatic start section, all seven verifier/data/certificate files pinned, independently certified fixture header match, **zero instances**. The host self-test checked no preopens, EOF standard input, bounded output, invalid descriptors/pointers, and refusal to start on a wrong artifact or an existing journal. Actual archived LP/MILP numerical records were checked independently; they do not represent a run of the new candidate.

A separately authorized invocation uses `run FRESH_JOURNAL` instead of `verify`. Only this mode may instantiate once after the durable start. It uses no inherited WASI environment or preopened directories, a deny-by-absence import table, a guest-specific worker with a 20-second wall ceiling, 650,000,000 function-entry/loop fuel ticks, 96 MiB declared linear-memory cap, and 4000/2000-byte stdout/stderr caps. The independent certificate must validate both results. An interrupted start with no terminal, or terminal of uncertain execution, cannot be automatically replayed. No host, connector, deploy or Network capabilities are available to the guest.

## Certified offline execution

The exact admitted deny-only module ran **once** under the pinned host. [Start](guest-started.json), [terminal](guest-terminal.json), [actual stdout](guest-stdout.jsonl). Independent exact bounds matched both recovered solutions: continuous LP **18457/21**, integer MILP **898** at activation `[1,0,1]`, with an integrality gap of **401/21**. Both models have 31 constraints, 60 variables and 120 nonzeros. The verifier checked variable/row bounds, integrality, objective consistency and the exact LP and all-eight-mask MILP proofs.

Exit 0, no stderr or trap, 0.432 s including worker overhead (certificate preparation occurred before launch), 3,332,040 of 650,000,000 fuel ticks, 778-byte stdout, final linear memory 2,752,512 bytes (42 pages; not host RSS), declared maximum 96 MiB. The raw guest output and terminal are preserved without re-encoding. This is the fixed freight experiment only: not the full SciPy API, an arbitrary data-job entry, a cold-from-source rebuild, or a hosted LX deployment.

Verify the captured output again without any guest:

```sh
python3 -BI fixture.py --verify guest-stdout.jsonl
```
