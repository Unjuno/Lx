# ImageIO and tifffile: non-lossy numeric TIFF in archived LX/WASI

Two separate **source-only import ZIPs** are prepared from the pinned official
ImageIO **2.38.2** and tifffile **2026.12.12** release trees. The two exact ZIPs
have sizes **66,167 B** and **224,464 B**, respectively, verified twice.
Neither is a PyPI wheel or a general dependency installation.

- The ImageIO Git tag pins commit `7f76ac4eff24bb07956974110d1a03a512980af2`.
  Direct Git tag fetch timed out, so the necessary release files were recovered
  individually via GitHub Contents and checked against their Git blob IDs.
  The ZIP contains unmodified captured Python source and the original BSD
  license. It adds only the minimum `METADATA` derived from the pinned
  `pyproject.toml` that ImageIO's unmodified import needs to identify version
  2.38.2. ImageIO still declares NumPy and Pillow for its complete package.
  The PyPI publication page names a different source commit with a 2.38.1
  field in the corresponding tree; this does not establish the wheel's
  contents. No wheel was loaded or compared.
- The tifffile Git tag pins `dd50937018a11e07a42a8ed966932153947eb9bd`.
  Its exact original TIFF core and fallback module are retained along with
  its original BSD license. A trial ZIP of all tracked package files was
  264,134 B and exceeded the 262,144 B archive cap; the candidate deliberately
  omits other optional providers, CLI modules and metadata resources.
  The source dependency is NumPy >=2.1. Its optional native imagecodecs
  and other extras are not qualified here.

## Rebuild from independently verified source files

In a fresh reviewed LX checkout, set `GROUP` to this directory.
The L1 helper accepts this source lock for public GitHub tag recovery.
A tag that cannot be recovered is reported without stopping the other package.
Both ZIPs can also be prepared independently from exact Git exports.

```sh
LX=/absolute/path/to/Lx
GROUP="$LX/sites/l1/offline-expansion/bulk-intake/imageio-tiff"
RUN=$(mktemp -d)
RECOVERY="$LX/sites/l1/offline-expansion/recovery"
fetch_code=0
python3 -I -S -B "$RECOVERY/restore_tagged_sources.py" \
  --lock "$GROUP/source-lock.json" --fetch-public --output "$RUN/git" \
  > "$RUN/fetched.json" || fetch_code=$?
export_code=0
python3 -I -S -B "$GROUP/export_locked_git.py" "$RUN/git" "$RUN/src" \
  > "$RUN/exports.json" || export_code=$?
prepare_code=0
python3 -I -S -B "$GROUP/prepare.py" "$RUN/src" "$RUN/zips" \
  > "$RUN/prepared.json" || prepare_code=$?
printf 'fetch=%s export=%s prepare=%s\n' "$fetch_code" "$export_code" "$prepare_code"
```

When Git transfer is unavailable, export the `metadata.source` and
`members[].source` paths from the exact official repo and commit in the lock
(e.g. GitHub Contents), preserving their named paths under
`$RUN/src/imageio/` or `$RUN/src/tifffile/`. The preparation checker uses
the pinned file length, original Git SHA and SHA-256 on every read and
does not infer identity from a filename. It never imports the source.
Neither external checkouts, generated ZIPs, nor original wheel data are
committed here.

A damaged ImageIO member must be rejected; an unchanged tifffile source
must still produce the exact same ZIP. Compare `prepared-evidence.json`
and the per-package receipts. A different exact ZIP digest must not be
passed to the archived canary.

## Actual fixed operation

The bounded sample is one uncompressed 4×5 uint16 gray TIFF image. It
includes 0, 255, 256, 32,767, 32,768, and 65,535. Tifffile alone writes
and reads it, ImageIO invokes its explicit tifffile plugin, and each API
reads output from the other. This ImageIO fixture depends on tifffile and
existing NumPy; passing it does not qualify other ImageIO backends.

The independent byte oracle reads the TIFF header/IFD and verifies
compression **1** (none), 16-bit unsigned samples, one strip, the exact
40 pixel bytes and their SHA-256. Its small hand-authored control also
rejects compressed-tag, truncated and changed-pixel fixtures. The operation
explicitly disables Pillow, imagecodecs, imagecodecs_lite and OpenCV
imports. It does not count any native codec, format, or compression mode
as supported.

```sh
python3 -I -S -B "$GROUP/test_fixture_oracle.py" -v
node "$GROUP/verify_archived_wasi.mjs" "$RUN/zips" "$ARCHIVED_PREFLIGHT_DIR"
```

Host replay and archived CPython 3.15.2/WASI agreed on the exact **245 B**
expected output. On the archived run: exit 0, empty stderr, **303,045,527
fuel**. This was a local test-only read-only ZIP mount, not a Site request,
not a deployed change, and not a hosted runtime resource measurement.
