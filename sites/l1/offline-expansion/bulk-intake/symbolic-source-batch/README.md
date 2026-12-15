# LX symbolic and slicing candidates (offline)

This new group uses the existing tagged-source recovery and bundle builder at
`264763f76943dd7d9b805a05a9b2c4278458a63f`. These are independently staged
**source ZIPs** from official release commits, not PyPI wheels. Historical
wheel hashes in [source-lock.json](source-lock.json) are separate references.
No package-wide WASI or hosted support is implied.

| Candidate | Package preparation | Operation evidence |
| --- | --- | --- |
| etuples 0.3.10 | pinned source ZIP, 27,848 B | Not executed; declare cons and multipledispatch separately |
| logical-unification 0.4.7 | pinned source ZIP, 20,936 B | Not executed; requires toolz and multipledispatch |
| slicer 0.0.8 | pinned source ZIP, 47,236 B | Host and archived WASI: alias-based slicing of two three-row lists |
| multipledispatch 1.0.0 | pinned source ZIP, 48,361 B | Host and archived WASI: specific integer/string dispatch, unsupported signature rejects; supplemental, not a new legacy-wheel pin |
| cons 0.4.7 | exact tag identified; Git object recovery timed out twice | No ZIP or run |
| miniKanren 1.0.5 | exact tag identified; Git object recovery timed out | No ZIP or run; runtime dependencies kept separate |

`prepare.sh` calls the pinned existing builder, which uses only tracked Python
source and original license bytes. The package directories are separate, and
a missing or wrong checkout does not prevent the remaining packages from
producing valid ZIPs. Dynamic distribution versions are tied to the exact
peeled release tag and source project metadata; a source ZIP does not
synthesize wheel metadata. build-system dependencies are not installed.
No package whose Git object recovery timed out is counted as prepared.
The local `archive-evidence.json` records exact source metadata blob IDs,
per-member checks and archive hashes for the four successful archives.

## From a reviewed checkout

```sh
LX=/absolute/path/to/Lx
OFF="$LX/sites/l1/offline-expansion"
GROUP="$OFF/bulk-intake/symbolic-source-batch"
BUILD="$OFF/bulk-intake/source-batch/build_sources.py"
RUN=$(mktemp -d)
recover_code=0
python3 -I -S -B "$OFF/recovery/restore_tagged_sources.py" \
  --lock "$GROUP/source-lock.json" --fetch-public --output "$RUN/upstream" \
  > "$RUN/recovery.json" || recover_code=$?
prepare_code=0
bash "$GROUP/prepare.sh" "$BUILD" "$RUN/upstream" "$RUN/zips" \
  > "$RUN/prepared.json" || prepare_code=$?
printf 'recover=%s prepare=%s\n' "$recover_code" "$prepare_code"
(cd "$RUN/zips" && sha256sum -c "$GROUP/EXPECTED-ARCHIVES.sha256")
```

Use `--local-cache /approved/repositories` in place of `--fetch-public` for
offline recovery from previously verified tagged Git repositories. A
nonzero exit identifies incomplete preparation; inspect the two JSON
receipts. The hash list covers only the four independently obtained
archives here; another valid tag recovery can prepare other rows later,
but its outputs and runtime dependencies require separate validation.
Nothing in the recipe registers or installs artifacts.

Optional archived replay of the two dependency-free operations, using the
older preflight runtime with the exact assets checked by the verifier:

```sh
node "$GROUP/verify_archived_wasi.mjs" "$RUN/zips" "$ARCHIVED_PREFLIGHT_DIR"
```

It checks both exact ZIPs, the mounted import location, fixed stdout and
the archived WASI/shim identities before accepting. Local CPython/WASI
3.15.2 returned 79 exact stdout bytes, exit 0, no stderr, and used
74,773,349 fuel. No hosted endpoint or dependency transfer was used.
