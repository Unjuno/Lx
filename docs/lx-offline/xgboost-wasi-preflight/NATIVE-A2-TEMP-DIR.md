# A2 terminal and next WASI temporary-directory boundary

The 720-second-ceiling A2 build ran 2026-12-16 03:16:33 to 03:17:00 UTC, returned exit 1, and stopped at dmlc-core translation unit 002 (`src/io.cc`). The prior endian-failing translation unit 001 compiled. The next error was dmlc-core `include/dmlc/filesystem.h:108:20`: undeclared `mkdtemp`. No link, ABI test, or guest was reached.
- Branch input: `25f1ff415734c2073807cc8652fc250bf8c945e0`.
- Originally observed A2 start SHA-256: `70d3bd26827ecb07736de6171d623c501b287434b673f3180078b1cc4dee4461`.
- Originally observed A2 terminal SHA-256: `9788c96adc8c46cb7602b6218fdb50d30e9ddadfc96adcd9beeb4ad9ac065691`.
- Originally observed compiler diagnostic SHA-256: `83eb5f1ae5eff95f3f829fcb4d6664a5363304440f7cc4046280c0576c52ec35`.
- The old local journal directory disappeared with the cloud restart; this checked-in receipt preserves the previously observed outcome and hashes without pretending they were reread afterward.

WASI SDK 34 excludes mkdtemp from its public target header and its target libc archive does not define it. The XGBoost and dmlc production sources contain no TemporaryDirectory construction. Refuse construction explicitly only on WASI; preserve the original path on other targets. Target/native preprocessing of the exact patched header confirms the WASI refusal and zero unavailable call sites on WASI, and the original call with no WASI refusal on native. No learner, predictor or serializer source is changed. Do not define internal SDK macros, add directory capability, or simulate directory creation.

For cold recovery from the official Git commit archives, run `python3 from-archives.py xgboost.commit.tar.gz dmlc.commit.tar.gz pristine-src`. Either this or Git-object recovery restores precisely the same 425-file source manifest. The original pinned archive SHA-256 values are checked before reading member bytes and each selected file is separately checked by Git blob hash and size. The cold-recovered source and platform patch were verified without compiling any translation units.

A3 remains pending a bounded native slot. For ABI acceptance, use the already pinned static inspector and independently enforce 96 MiB / nonshared memory, exact WASI imports, no implicit start, and the approved meter. Do not execute the candidate without separate approval.
