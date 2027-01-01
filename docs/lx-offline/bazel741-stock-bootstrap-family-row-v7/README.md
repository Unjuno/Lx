# Bazel 7.4.1 bootstrap-only held family diagnostic

This V7 source checkpoint preserves the exact official Bazel 7.4.1
authenticated STORE2 install-precharge parser and bounded stock version
bootstrap actor from V6. The dedicated route still acquires only the official
Linux x86-64 binary, 59,580,428 bytes, SHA-256
`c97f02133adce63f0c28678ac1f21d65fa8255c80429b588aeeba8a1fac6202b`.

The sole new behavior is a bounded diagnostic projection of the existing typed
`stock-bootstrap-actor` row already emitted by the same stage controller:

- Only on the exact matching outer child terminal H and after the direct
  stage-controller wait plus held log identity checks.
- Whole held stdout stays under its previous 16 MiB limit; the projection
  reads bounded complete ASCII JSON lines and requires exactly one matching
  actor row immediately preceding the fixed terminal H.
- Only fixed family status/code, rootStarts/RC, bounded sample counts,
  credited embedded Java sample count and actual known-release boolean are
  eligible. Malformed, duplicate, incomplete or unknown evidence is null.
  No raw output, stderr, path or arbitrary child message is published.
- The existing original stage acceptance, inner unknown-release boundary,
  actual authenticated stream/CRC checks and native guard remain unchanged.
  Diagnostic fields cannot authorize a second actor or infer an unobserved
  native start or release.

The one dedicated first-created branch event selects the bootstrap-only route.
No additional rules, SDK, host metadata/configure, target, compilation, guest
or retry is selected. Actual output and the existing installed-tree result
remain separately measured and reviewed; this source alone does not prove
a stock native bootstrap success.
