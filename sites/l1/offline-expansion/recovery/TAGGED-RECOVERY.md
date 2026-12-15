# Fresh GitHub checkout: verify and prepare separate LX candidates

Choose the reviewed `lx-wasi-library-expansion-offline` GitHub commit
containing this directory, the sibling `bulk-intake/` directory and its `source-batch/` subdirectory. Check out that commit in a fresh worktree. The recovery
manifest pins the *earlier evidence* at 724a4a1f, so it verifies precisely
those tracked files even when these helpers appear in descendant commits.
It is not a claim about PR #1, main, or hosted support.

```sh
LX=/absolute/path/to/fresh/Lx
OFF="$LX/sites/l1/offline-expansion"
WORK=$(mktemp -d)
mkdir "$WORK/wheels"
python3 -I -S -B "$OFF/recovery/verify_recovery.py" \
  --manifest "$OFF/recovery/snapshot-724a4a1f.json" --repo "$LX" \
  > "$WORK/source-check.json"

# Explicit public HTTPS reads of exact independently pinned upstream tags.
# Replace --fetch-public with --local-cache /approved/cache to stay offline.
python3 -I -S -B "$OFF/recovery/restore_tagged_sources.py" \
  --lock "$OFF/bulk-intake/source-batch/source-lock.json" --fetch-public \
  --output "$WORK/upstream-git" > "$WORK/upstream-check.json" || true
# Try all source packages even after a partial upstream recovery.
python3 -I -B "$OFF/bulk-intake/source-batch/build_sources.py" \
  "$WORK/upstream-git" "$WORK/source-candidates" > "$WORK/source-prepared.json" || true

# If available, place only separately acquired official pinned wheel files
# in "$WORK/wheels" before this call; they are not Git source bundles.
python3 -B "$OFF/bulk-intake/prepare_batch.py" --repo "$LX" \
  --registry "$OFF/bulk-intake/candidates.json" --wheel-dir "$WORK/wheels" \
  --output "$WORK/wheel-candidates" || true
```

Do not infer success from a final shell exit in these examples, which
deliberately continue after a package-specific error. Inspect
`source-check.json` and its `unverified_external_groups`, then
`upstream-check.json` and `source-prepared.json` by package. The wheel
intake emits `wheel-candidates/batch.json` with a distinct
`not_acquired`, `rejected`, or `prepared_offline` status for each
approved pin. If no wheel materials were supplied, the registry is
available but there are **zero** prepared wheel ZIPs. A missing whole
report indicates that stage did not finish. 

Upstream recovery avoids checkout, hooks, submodules, credentials and setup.
It checks the peeled tag commit against the lock and stages a bare local
Git repository only after an exact match. A missing/wrong tag or a failed
fetch is reported for its own package; the other workers continue. The
subsequent source builder reads the checked Git objects, verifies original
license/source bytes, and makes separate ZIPs. No package import, native
extension build, dependency resolution, WASI qualification, installation,
or Site action is implied by this workflow.
