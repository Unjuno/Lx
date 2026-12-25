# Modified source: LX WASIp1 profile for Apache Arrow 20.0.0

These are **source modifications**, not upstream Apache Arrow functionality. The profile is an LX technical adaptation for the existing WASIp1 target. Upstream source release: [Apache Arrow 20.0.0](https://github.com/apache/arrow/tree/apache-arrow-20.0.0). The complete upstream fixed-tag license and notice are included as `profile-LICENSE.txt` and `profile-NOTICE.txt`. The recipe ships only a transformation, not the complete original or modified source files, archives, or compiled artifacts.

The exact source-only profile changes are recorded as byte offsets, input-span SHA-256 and replacement text. Each original source whole SHA-256 and Git blob identity, every old span, and each resulting whole SHA-256 and Git blob identity must match. The eight output roles use 34 exact sequential transformations (21 integrated, 13 ordinary-I/O). The seven unique original stock files retain their opening upstream license headers. The ordinary I/O utility source is a second transform of the integrated utility source, not a second original.

| Modified source role | LX change |
| --- | --- |
| `cpp/src/arrow/util/io_util.h` | Expose the actual asynchronous-signal capability; gate unsupported handler operations on the WASI profile. |
| `cpp/src/arrow/util/io_util.cc` | Gate OS signal handling, then separately reject unsupported real pipe and shared file-backed mapping behavior in the ordinary profile; preserve ordinary file/stream behavior. |
| `cpp/src/arrow/util/cancel.cc` | Explicitly reject unsupported signal-registration paths; preserve regular cancellation and polling. No fabricated signal support. |
| `cpp/src/arrow/util/debug.cc` | Use an actual trap on the relevant WASI path, not a fake signal. |
| `python/pyarrow/includes/libarrow.pxd` | Bind the actual C++ signal-capability query for Cython. |
| `python/pyarrow/error.pxi` | Gate Python signal-module use and signal re-emission when unsupported; preserve cancellation/error behavior on ordinary supported paths. |
| `cpp/src/arrow/io/file.cc` | Explicit unsupported true memory mapping on WASI; preserve ordinary stream/file operations. |

The resulting local overlay carries the complete license and notice and this change description as sidecars. It is a pinned compilation input; do not redistribute generated full source or binaries on the basis of this source-only patch. Any separate redistribution must satisfy the applicable license requirements, including modification notices and relevant upstream attributions. Changing generated source bytes requires a separately measured profile and new pins.

The previous independently verified source-profile transformations and bounded compiler objects are evidence, not a new guest result. No native library link, full package runtime, original L19 certification, CI workflow change, or Site deployment is performed by this patch.
