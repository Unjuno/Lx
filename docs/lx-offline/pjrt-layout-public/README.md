# Public two-header PJRT layout observation

This is a narrow, CPython-free C layout observation, not a JAX backend or a
scientific runtime. The same public source is compiled once per exact header
with the same official WASI SDK34 clang and wasm32-wasip1 target. It emits a
constant DATA record: 248 uint32 words, 992 bytes. The selected output must
contain one strong nonlocal DATA symbol named lx_pjrt_layout_v1, no function
body or relocation that changes the selected constant. A bounded parser
joins the symbol and segment to the actual physical object extent before
reporting its newly measured public words and digest.

The public files are pinned to the official JAX0.5.3-selected OpenXLA commit
df971129bd82e381954da0185b534220e21798a4 and IREE commit
358baa59dcf3a94ae3314e18828f9bc5de56fbf6. Their headers identify API 0.67
and 0.68 respectively, and contain the identical complete PJRT_Api field
body. The comparison accepts exact extracted records only if the API minor
word differs and all 247 other actual words match. It observes sizes,
alignment, structure-size constants and offsets for the complete API table
and 14 selected compile/client/execution/buffer/event structures. It does not
establish implemented methods, callback behavior or Python ABI compatibility.

A single dedicated first-attempt push workflow uses a standard public
ubuntu-24.04 runner. It does not upload artifacts, use caches or credentials,
or run an actual JAX import, native link or guest. It acquires only the verified
public SDK archive and two exact public headers; the probe and parsers are
repository source. Networking is denied after verified acquisition. The
pinned, previously reviewed public V6/V4 monitor and V2.2 complete role output
guard are reused. Each role has separate metadata, native and typed processes:
one stock driver -### with zero native output; one actual unchanged emitted
cc1 array; then one physical data extraction. Fresh resource admission,
384 MiB native child cap/5 GiB protected floor and original PIDFD monitoring,
known owned release, 128 MiB one-CPU proof/5.5 GiB protected floor, 32 MiB
role and 64 MiB aggregate generated output caps, complete dependency rejoin.
A failure stops the workflow without retry or alternative actor.

No pre-existing private object, expected private digest, data, path, or
credential participates. Only new public evidence and fixed bounded
diagnostics may be printed; no combined JAX/CPython, link, runtime,
WASM guest, original scientific success or formal admission is claimed.
