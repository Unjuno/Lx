# Bazel 7.4.1 official embedded ZIP header metadata diagnostic

This directory contains the exact source-only V5.1 diagnostic and the previous
immutable bootstrap/host helpers used by its guarded controller. The dedicated
workflow selects only `stock-archive-flag-metadata-only`. It is not the stock
Bazel installation or host-configure route.

- Official input: Bazel 7.4.1 Linux x86-64 release binary, 59,580,428 bytes,
  SHA-256 `c97f02133adce63f0c28678ac1f21d65fa8255c80429b588aeeba8a1fac6202b`.
- One acquisition; same held file SHA-256 before bounded central/local ZIP
  metadata observation. The old strict install-precharge helper is unchanged.
- Numeric uint16 flags/methods, old predicate result counts, bounded public
  entry categories and install-key-prefix classification only. No member
  names, payload parsing, descriptor parsing, decompression, CRC check,
  extraction, stock Bazel process, install, host probe, target build or guest.
- Full file SHA and the bounded EOCD tail read physical wire bytes; this
  does not claim that the complete wire hash avoids reading member bytes.
- Local fixed and variable header extents are checked before their reads;
  a partial central-structure failure cannot trigger a provisional local
  read. The exact original non-deflate speed-hint predicate is separately
  reported from the stored-specific hint.
- The existing hard 2 GiB cgroup memory/zero swap/one CPU/64 PID profile,
  source pin loader, network-close policy, and direct baseline/release
  checks remain in effect. No automatic retry or cross-run artifact use.

The output, if admitted, is header metadata evidence only, never an install,
compiler, dependency or runtime acceptance. A later source correction, if
warranted by actual numeric evidence, must be reviewed and qualified separately.
The actual first-created-branch workflow is isolated to its named branch.
