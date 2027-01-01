# Public DuckDB 1.3.0 whole native archive closure candidate

This source-only proposal runs one deterministic public experiment, not a
production deployment, old private profile, or a claim of formal completion.
It uses the exact public DuckDB source, stage and target-candidate locks and
the original official PyPI 1.3.0 source package, together with the same
public, completely pinned WASI SDK 34 used by the proven Float16 V6 recipe.
There is one dedicated push-triggered standard public Ubuntu 24.04 job,
with no PR or manual trigger, automatic retry, cache, secret, executable
artifact upload or generative service.

The exact public staging script verifies and materializes the authenticated
source archive, then reads its exact packaging-control source list.
All 354 non-jemalloc native listed roles are selected in the original order,
including bundled dependencies and generated unity wrappers. The 37 Python
binding roles are intentionally outside this independently scoped native C API
archive candidate. There is no source glob selection or duplicate compilation
of included unity implementations. The public 47 include entries and exact
23 published flags are used; C translation units use the stock driver C
language (the C++-only standard option is omitted). No private flags or paths
are inputs. The configuration is public and distinct from any held profile.

The original source stage is preserved. A distinct build tree applies only
the four previously published, exact reversible WASI portability file variants
locked in the public target-candidate lock: scheduler GNU guard for WASI
without threads, ERA macro compatibility (header and qualified enum use),
and WASI printer 80-column fallback. Exact original and changed SHA/Git pins
are checked by the existing public transformation functions. These are not an
unmodified stock byte-identical build, and no semantic equivalence of the
printer fallback or any private runtime is claimed. Any other compile error
is HOLD, not a request to invent a stub, configure a weaker profile, retry, or
alter source.

Every role runs serially, with fresh internal/external admission and an exact
stock -### expansion, then one direct cc1 execution from that expansion. The
exact public V6 donor and the separately pinned V5 monitor derivative are
verified before use. The V5 derivative retains the reviewed V4 initial
zombie method and preserves V6 PIDFD same-deadline
exit transition and child policy, and adds only one narrow initial identity
terminal observation described below. Metadata retains the 384 MiB hard
address space and 896 MiB envelope. V3 uses the existing reviewed 2 GiB hard
address space and 3 GiB envelope only for actual native compilation, with no
change to the 128 MiB controlling parent, 5 GiB protected reserve, dynamic
memory inequality, 16 MiB external cushion, 100 ms gap/acquisition, 2/25 ms
sampling, 120 s child wall, 145/150 s controller/outer bounds or 32 MiB per-role
owned output. Fresh compile floor is 8 GiB plus the external cushion; this
profile is a distinct measured candidate, not a guarantee all roles fit. The
controller is also bounded to 128 MiB soft address space, one role at a time;
the heavy-tool envelope is separate. The complete public source/SDK manifests
are authenticated once; each emitted depfile is exactly rejoined to the named
unchanged current stat identity in these authenticated manifests, not re-read
body-by-body for every role. Source manifest membership and exact object bytes
are verified, with a conservative 16 MiB maximum per native object. No role advances after a HOLD. All processing after acquisition
uses the inherited no-network policy and only known explicit commands.
In the earlier public V2 run, the authenticated roster was accepted and the
first 16 units completed. The selected native child at ordinal 16 aborted
(return code -6), after a directly owned wait and PIDFD readiness. Its cause
was not established; previous successful units approached the old 384 MiB
limit, but this alone does not prove allocation failure. V2 retained no
artifacts, so a complete new archive must reconstruct the public prefix.
V3 preserves safe numeric failure observations and the exact public relative
role. Only after known selected-child release does it inspect at most 256 KiB
of selected stderr once; it emits only bounded size/hash and fixed diagnostic
pattern labels, never matched text, absolute paths or a causal OOM claim.
Unknown/overbound/unconfirmed diagnostics remain explicitly unknown.
The V3 public run advanced to 62 accepted units and reproduced the prior 16
object byte pins. It then stopped on unit 62 at the initial process identity
predicate, with a directly owned child return code 0. The exact failed
subpredicate (identity tuple difference or observed Z) was not captured.
V4 does not reinterpret that result as an exit race. Only an observed literal
Z with the exact previously owned full identity, selected fdinfo Pid and CPU
affinity and at least one prior complete sample may enter the existing
same-PIDFD pre-reap readiness/deadline/anchor/first-owned-wait route. It is an
incomplete attempt with no valid sample or memory credit. Live mismatch,
read/parser/affinity failure, wrong or late readiness, nonzero wait, second
identity failure, unknown release or any other existing guard is HOLD. The
existing strict ENOENT route, native2GiB profile, output/provenance checks,
postguard and all previous constraints stay unchanged. Exact source and
synthetic evidence may establish method correctness only, not V3's cause.

The generated output budget is 6 GiB aggregate across the batch, including
root plan/plan-pin, root scratch/output, all units, stage controls, markers,
archive/link controls and generated scratch; exact authenticated source/SDK
inputs are outside that output budget. Single combined per-stage reservations
cover the full owned-stage output ceiling plus both bounded controller logs.
Every stage observes the aggregate live and after its direct wait, and the
archive receipt is precharged and postchecked. Supervisory timeout explicitly
separates controller wait from unknown selected-descendant release and halts.
V4 subsequently accepted 65 units, including all 62 previous objects with
identical pins and dependency counts, then stopped at selected unit 65 with
an output-cap FileNotFoundError and known child release code -9. The exact
missing path and signaler were not captured; no compiler fault or rename is
asserted. V5 replaces path-list/lstat races for every selected role and the
supervisory global accounting with the same anchored directory-descriptor and
regular O_PATH/fstat inventory. It retains at most 256 regular handles for
the active role and its logs (role maximum 152, output 16 and scratch/receipt
128), with bounded directory depth 16; completed groups are exact immutable
stat rejoined. Current and previously pinned vanished identities are charged
conservatively at max observed/current size and max observed aliases until
controller release. Only a known owned mutable disappearance/rename may
permit one complete stable re-enumeration. Newly observed unpinned loss,
fixed file/directory/root change, unknown generation change, symlink,
repeated instability or any sampled cap breach is HOLD. No entry is simply
skipped; every complete sample remains within its original 100 ms acquisition
window and every supervisory inventory pass has a 2 s bound inside the
existing outer deadline. The child hard file-size cap is rejoined live;
aggregate 6 GiB, role 32 MiB, 16 MiB native file cap, heavy log bounds and
combined reservations are unchanged. These are conservative sampled and
reserved bounds, not a claim of continuous kernel disk quota. V5 has no
old path-scan fallback, no new compiler flags, no actor retry, no privilege
or mount change, and no unmeasured -fno-temp-file option.

V6 corrects three independently reproduced V5 source-test failures without
changing the compiler, monitor, guard, output cap, or archive/link behavior:
first and second observed flat output listings reject over 16 entries before
filtering, vanished known identities conservatively retain all encountered
categories, a valid snapshot ends only after the final anchored root rejoin
has also completed inside the same deadline, and an inventory-close failure
forces a nonzero controller exit even if the fixed diagnostic cannot be
written. The earlier V4 actual failure and its unknown cause are unchanged.

The V6 hosted execution stopped before acquisition at the pure wrapper test.
A separate V7 pure-only diagnostic reproduced a fixed inventory Hold at the
combined directory replacement fixture (public source line 406), on Ubuntu
24.04 / Python 3.12.3. Its inner first rejection code was not captured.
The fixture both introduced an unlisted root entry and replaced the existing
scratch directory, so either exact root-membership or directory-identity
rejection is correct depending on directory enumeration order. Local pure
V6 completed on Debian/Python 3.13.5. V8 changes only the synthetic fixture
expectation: it accepts precisely those two HOLD codes, tests both explicit
first-entry orders independently, rejects unknown HOLD and successful return,
and retains the separate exact directory-identity test. No live inventory,
compiler, resource, timeout, output, PIDFD, archive or strict-link behavior is
changed. The earlier actual V6 failure and 65-unit V4 measurement are not
reclassified by this source test correction.

V8 accepted 68 native units, with all prior 65 object/dependency pins identical
and one measured bounded role inventory re-enumeration. Unit 68 stopped on
selected process-executable ENOENT and same-deadline PIDFD settlement not
ready; later cleanup owned wait was RC0, but no original readiness, first
owned wait or postguard was proven. The prior event shape and remaining
window were not captured. V9 tests a distinct precision-only hypothesis:
prepare the Linux x86_64 ppoll ABI before the settlement timing observation,
and make one nanosecond-resolution wait on the same selected PIDFD within
exactly the original absolute deadline, not a longer grace. Empty, other
mask/FD, syscall error, late readiness, late stop or late first owned wait
still HOLD; incomplete attempts receive no sample credit. Fixed bounded
settlement event shape/timing may now survive a failed attempt. This source
change does not prove the V8 cause (including the former integer-ms floor),
and does not change compiler arguments, role/aggregate limits, memory reserve,
ordinary sampling cadence, child wall, postguard or cleanup requirements.

The deterministic regular archive has a distinct 2 GiB output cap and a single guarded archive
actor, with unique object basenames and exact member-byte/index verification.
The archive and link actors keep their separately scoped resource profiles:
2 GiB hard address space, 3 GiB total envelope, 5 GiB protected reserve and
16 MiB external cushion, same identity, live/post guard, gap/wall, no child
creation, exact pre-reap PIDFD transition and direct wait. Output files and
logs are separately bounded. The final linked module cap for this diagnostic
is 256 MiB, not an LX deployment limit. The overall controller has a finite
5.5-hour bound within the standard hosted runner six-hour job limit; no
parallel compilers or fallback profile.

After a complete archive, one small public stock C API link root calls
DuckDB open/connect/query/result/cleanup APIs. It is compiled but not
executed. The pinned stock driver generates the exact wasm-ld command,
requiring strict unresolved-symbol reporting, GC, fatal warnings and one
linker thread. A conservative reviewed operand/option grammar permits only
exact command entry/SDK CRT, source root and archive operands, and known SDK
archive names with exact canonical manifest-stat rejoin. SDK -l options
require a unique actual archive in reviewed SDK-only search directories.
Relative, unknown, script, response-file, allow-undefined, ignore,
import-dynamic, no-inhibit or trapping-stub substitutions are rejected.
Unrecognized actual stock driver expansion is HOLD, not an inferred success. Archive members are lazy, no whole-archive
blanket, and the stock entry/constructor/registration link semantics are
preserved. The linked physical sections and actual host import/export wire
metadata are inspected, requiring the stock WASIp1 import domain and no
named undefined-function stubs; any unknown or unsupported feature is HOLD.
Output is bounded public diagnostics and SHA/size/member/closure results only.
The standalone C API link cannot prove the private Python/Arrow registration,
original same-guest numerical workflow, metering, site capacity or fit.

Source-only selftests verify the public locks, roster/duplicate rejection,
source role selection, command/dep/link metadata and archive/wasm parser
synthetics. They do not acquire archives, compile, link, run guests, or
publish. The actual full archive and strict link remain unmeasured until a
separately authorized run succeeds.
