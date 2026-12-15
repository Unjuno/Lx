# Bulk offline wheel intake

The registry tabulates old owner-approved *pins*, not available files, installed
packages, or evidence that a package can run in WASI. Use this command only
after recovering the exact public wheel bytes into a private local directory.
It does not download, install, import, compile, or execute wheel contents.

```sh
LX=/absolute/path/to/trusted/LX-checkout
INTAKE="$LX/sites/l1/offline-expansion/bulk-intake"
python3 -B "$INTAKE/prepare_batch.py" \
  --repo "$LX" --registry "$INTAKE/candidates.json" \
  --wheel-dir "$LOCAL_APPROVED_WHEELS" --output "$NEW_PRIVATE_OUTPUT"
python3 -B "$INTAKE/test_prepare_batch.py" "$LX" -v
```

The existing repository pure-wheel bundler processes each exact filename,
byte count and SHA-256 independently under its `resources` profile. Package
archives do not share a namespace, even if their paths overlap. The output
directory must not exist. If a candidate's exact wheel is missing, another
version or filename is never substituted. Unknown files in the input cache
are ignored. Invalid registry data are rejected before creating output.

Read the local `batch.json`:

- `not_acquired`: no exact pinned file at its expected name. No output ZIP.
- `rejected`: not a regular file, pin mismatch, broken wheel, or rejected by
  existing archive, compatibility or size checks. No ZIP for that candidate.
- `prepared_offline`: the existing bundler emitted a separate bounded
  import-only candidate and recorded its full ZIP SHA-256. Dependencies,
  including any declared `Requires-Dist`, have **not** been solved or qualified.
  This is not a license clearance, guest execution, install, or hosted claim.

Exit 0 represents at least one candidate prepared and no rejected inputs.
Exit 2 means an explicit rejection or blocked invocation; independent ZIPs
and `batch.json` survive ordinary per-wheel rejections. Exit 3 means no
pinned wheel prepared and none rejected. An incomplete run without
`batch.json` is not evidence. Never commit generated archives, live records,
or environment paths. A public Git source closure can be separately rebuilt
and verified, but its hash cannot satisfy a PyPI wheel pin.
