# Bazel 7.4.1 exact verified STORE2 bootstrap-only source

This source is the V6 narrow follow-up to the official header metadata
diagnostic. It keeps the previously reviewed bounded stock bootstrap-only
controller. The dedicated workflow acquires only the exact official public
Linux x86-64 Bazel 7.4.1 binary (59,580,428 bytes, SHA-256
`c97f02133adce63f0c28678ac1f21d65fa8255c80429b588aeeba8a1fac6202b`).

The previous metadata-only observation found 616 matching central/local header
pairs: 13 stored entries with method 0 and flags 2, and 603 deflate entries
with method 8 and flags 2. Neither a new general ZIP parser policy nor an
installation admission follows from those observations alone.

- The ordinary public parser and ordinary flag check remain strict.
- The one new method/flags pair (stored 0, exact numeric flags 2) is checked
  only by the selected exact-release parser after the full authenticated
  same-descriptor SHA-256 and identity rejoin. No other flag combination or
  unsupported method is newly accepted.
- Central/local flags and method equality, declared stored sizes, descriptors,
  name and structural checks, overlap, bounded streamed CRC/size, and physical
  logical precharge limits are the old checks, not substitutes for them.
- If exact streamed precharge succeeds, the existing bounded stock version
  actor and installed-tree checks may run once, under the existing finite
  2 GiB/CPU1/64-PID, swap-zero, network-closed containment. A successful
  metadata observation does not imply this later native actor or release.
- No rules archive, host metadata/configure, SDK, target analysis, compiler,
  guest or automatic retry is selected. The first-created branch event only
  activates the separate workflow; previous branches are unchanged.

This directory preserves source and reproduction procedure. Any actual native
bootstrap, exact installed members, guard and owned-release result must be
measured and reviewed separately.
