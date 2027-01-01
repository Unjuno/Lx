# Public-only Arrow Float16 reconstruction

This single-role experiment independently obtains the pinned official public
Apache Arrow 20.0.0 and WASI SDK 34 archives, reconstructs the stock driver
recipe, measures one newly generated unexecuted cc1 command and (only after
fresh admission) starts that one compiler process. It emits a newly generated
object digest/size, measured physical CODE evidence and concise resource and
dependency summaries. It does not link or run a guest. No prior object,
private archive, path, argv, digest, expected private result, secret or
private execution record is input. The public recipe's path-dependent output
need not equal another build. A comparison with any independently held digest
is an owner-side operation, not a workflow input or result.

This is a source-only proposed experiment, not a demonstrated result. The
workflow has precisely one dedicated branch-push event; no PR or dispatch
trigger. It is intended for one approved final commit on
`lx/float16-public-repro-v6`. A rerun skips the job. A further push would be a
new experiment and is not part of this one. No paid/larger runner, external
artifact upload, cache, secret or generative service is used. Standard public
GitHub-hosted Ubuntu 24.04 is the only selected host. Public runner size is
not a substitute for measured fresh local conditions. The monitor pins itself
and the single compiler to distinct actual allowed CPU IDs; it does not
claim exclusive physical host cores. The acquisition stage verifies both
complete archive lengths and SHA-256 values from the existing public recipe.
It refuses other URL hosts and unexpected archive members, validates emitted
dependency files against the exact archive file manifest, and verifies the
public SDK compiler anchor. Missing host loader dependencies, unusual archive
layout, malformed metadata, failed isolation or an unsupported typed object
are HOLD, not automatically repaired.

The probe is a separate metadata-only stock `-###` invocation. Native and
metadata processes have hard 384 MiB address space and bounded CPU, wall,
file, process creation and network policies; the controlling Python process
has a 128 MiB soft limit before spawn and a 128 MiB hard limit after spawn.
Every post-acquisition stage disables network syscalls at the kernel boundary;
the actual compiler and typed proof also disallow process/thread creation.
The selected child is killed on parent death, and parent/outer deadlines
are bounded with a PIDFD cleanup and stable HOLD. Fresh protected reserve
is 5 GiB + 896 MiB envelope + 16 MiB external cushion; the dynamic total-minus-
available check, 5 GiB live floor, 896 MiB decline cap, actual identity,
absolute sampling deadlines and stricter same-filesystem combined disk
floors all fail closed. Acquisition and proof use no native compiler. Proof
has its own strict 5.5 GiB live reserve, 640 MiB envelope, 16 MiB external
cushion, dynamic every-check bound, hard 128 MiB, one actually selected CPU,
30-second deadline and 32 MiB output cap; an additional 640 MiB observed
available-memory decline cap is enforced. Native samples and owned output
are bounded at 6000 and 32 MiB including generated control records; the
120-second child wall is checked at the directly observed PIDFD exit as
well as at every live sample. H after a selected child attempt includes
bounded direct wait/PIDFD release evidence, with unknown release explicit;
no retry occurs. The actual allowed and selected CPU IDs/counts are reported.
A fixed failure-phase and allowlisted exception/errno code now distinguishes
controller failures without error messages, paths, tracebacks, or compiler
output. Original and cleanup failures are separate; completed valid sample
counts and measured telemetry are retained even on HOLD. The earlier public V4 attempt accepted metadata and stopped during native
monitoring after an executable-resolution ENOENT, with an owned RC0 exit;
which of the two resolutions failed was not known. This distinct method
splits those operands, rechecks the exact pinned public compiler anchor by
canonical resolution and stat identity, and can settle only selected-process
exe ENOENT after at least one prior valid sample. It observes one exact event
on the already selected PIDFD, within the remaining existing scheduled interval,
100 ms sample/gap and 120 s wall deadlines. The exact observed readiness and the actual monotonic final stop must both
fall within that same original deadline, with the ready observation ordered
before the final stop and before any owned wait or reaping. The first actual
owned-wait completion is also measured immediately and must be ordered
at or after that stop and at or before the same deadline. The incomplete
attempt never counts as a resource sample. A live, unknown, late, wrong event or changed anchor is
HOLD even if cleanup later observes exit. Regular direct wait RC0, final
resource guards and output checks remain mandatory. Native/typed proof requires
the original full metadata GO. Parent scope after acquisition is free of
repository or runner tokens (fixed clean environment). All stages are one-shot with no
automatic retries. The public digest/typed proof is emitted only after
verified dependency closure and exact one nonlocal, nonweak callable
definition with its actual function type and positive physical body extent.
The source-only self-test uses synthetic data and performs no real acquisition
or compilation. An output digest match, if independently assessed later, is
not proof of an entire link, guest or formal numerical regression.
