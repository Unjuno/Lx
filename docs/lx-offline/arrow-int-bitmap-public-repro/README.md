# Public-only Arrow Int_util and BitmapAllButOne reconstruction

This source-only proposal adds two independent public original-leaf jobs,
one for `cpp/src/arrow/util/int_util.cc` and one for
`cpp/src/arrow/util/bitmap_builders.cc`. Each acquires the exact same
public Apache Arrow 20.0.0 and WASI SDK 34 archives and uses the existing
public stock recipe, separately measures one unexecuted stock cc1 command,
and only after its own fresh resource admission starts one compiler. It
then runs the separately guarded physical CODE check. No link or guest
executes.

The adapter loads the unchanged, exact public Float16 V6 implementation
(Git blob `76d558b1f5d85a8abccda009a203c9b10d82d0fb`) only after verifying
that blob. It changes only the three declarative role, expected symbol and
expected wire globals for the selected role. V6's guard, acquisition,
network/process policy, disk/output caps, exact observed cc1 validation,
PIDFD identity/release/deadlines, dependency proof and physical-code parser
are not copied or rewritten. V6's internal `float16.o` and `float16.d`
scratch names are opaque inherited control names, not a role claim. Each
job has its own distinct role-qualified root parent and a fresh exact V6
root basename; no previous run or other role's outputs are inputs.

## Public source authority

The public Apache Arrow 20.0.0 tag gives these two source definitions:

- `arrow::internal::IntegersCanFit(const Scalar&, const DataType&)`, not the
  distinct ArraySpan overload. The selected source file also contains that
  other overload, which is checked separately.
- `arrow::internal::BitmapAllButOne(MemoryPool*, int64_t, int64_t, bool)`.

The expected names are formed from the public Itanium C++ spellings. Their
expected wasm32 lowering includes the hidden result-object pointer for the
nontrivial class return; pointer and bool operands are i32 and int64_t
operands are i64. This is an expected public ABI shape, not a claim of
actual compiled type or exact byte identity. The adapter verifies the
actual selected archive leaf against its public tag Git blob and its exact
unique public definition opening before a compiler can run. The public
recipe flags, resource-dir, sysroot and stock compiler anchor are unchanged.
All emitted dependencies must actually match the exact acquired public
archive manifests; missing configuration or different tools is HOLD.

The inherited physical CODE proof requires the exact selected nonlocal
nonweak definition, actual function type and positive CODE body extent;
same-name nonlocal ambiguity is rejected independent of type and flags.
It reports only the newly generated object digest/size, physical CODE rows,
dependency summary and measured resource/stop evidence. The complete
object and logs are not uploaded. An owner-side comparison with another
independently held digest is intentionally external to this public
workflow. No original private object, expected owner-side hash, carrier,
private path/argv, token or previous execution record is an input. A match
of one physical symbol's type is not an object digest match, and a digest
match is not a strict link or formal numerical execution.

## Guard and run boundaries

The existing public V6 native/probe guard is reused without weakening:
5 GiB protected reserve, 896 MiB complete envelope, 16 MiB external
fresh cushion, 384 MiB child hard address space, 128 MiB controlling
process bound after spawn, distinct actual monitor/compiler CPU affinity,
100 ms gap/acquisition, 2 ms initial and then 25 ms absolute PIDFD
sampling, 120 s directly observed child deadline and exact original
transition/reaping bounds. Typed proof has its own 5.5 GiB protected
reserve, 640 MiB complete envelope, 16 MiB external cushion, hard 128 MiB,
30 s deadline and 32 MiB output cap. Dynamic, live/decline, disk and
post-release checks are preserved. All post-acquisition stages disable
network syscalls. A failed condition is HOLD without retry or a weaker
profile. Neither a public runner label nor a prior successful role is
fresh admission or evidence that the next role fits.

The proposed workflow supports one dedicated branch-push event on
`lx/arrow-int-bitmap-public-repro-v1`, with a two-entry fixed matrix
and independent fail-closed role jobs. Each role uses a new root and one
native invocation only. No workflow dispatch, PR trigger, automatic rerun,
paid/larger runner, cache, external artifact upload, secret or generative
service is used. A second branch push would be a new experiment and is not
authorized by this source-only proposal.

Source-only tests execute V6's unchanged synthetic guard/exit-transition
suite and additional role-specific synthetic Wasm fixtures for correct
wire, exact symbol, strong/nonlocal uniqueness, malformed extent and
duplicate candidates. No real archive acquisition, native compilation,
typed-object read or job execution occurs in the source-only tests.
