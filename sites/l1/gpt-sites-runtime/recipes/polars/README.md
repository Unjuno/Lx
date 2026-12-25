# Polars 1.30.0 / WASIp1 source preflight

This recipe belongs to the existing LX GPT Sites runtime. It authenticates the exact public source inputs for the legacy L19 Arrow/Polars/DuckDB calculation. It is not an alternative implementation of the calculation, a built Python extension, a linked artifact, or a runtime certification.

## Reproduce

Python 3.11 or later is sufficient for the source verifier; it does not import or execute Polars or install dependencies.

```sh
cd sites/l1/gpt-sites-runtime/recipes/polars
python3 -m unittest discover -s . -p 'test_*.py'
python3 verify-source.py --archive /path/to/polars-1.30.0.tar.gz
# Or explicitly fetch this exact public source distribution:
python3 verify-source.py --download
# Or verify a previously downloaded official Rust distribution manifest:
python3 verify-source.py --rust-manifest /path/to/channel-rust-nightly.toml
# Optional explicit metadata-only fetch; no Rust component archive download:
python3 verify-source.py --download-rust-manifest
```

`--archive -` also accepts an exact-size sdist from standard input. The verifier checks the complete compressed source archive, expanded TAR, all 2,880 regular-file metadata entries, and the 66 selected source roles (2,259,759 bytes of selected content). It rejects duplicate or escaping names, nonregular entries, size or digest differences, and selected Git blob or normalized mode mismatches. It never extracts files. Network requests are opt-in, HTTPS, bounded, and do not follow redirects. Unit tests use synthetic archives explicitly and are not a substitute for running the verifier on genuine source.

The published source distribution is pinned by [PyPI 1.30.0](https://pypi.org/project/polars/1.30.0/) and its release commit. The published `crates/polars-python/Cargo.toml` is 6,516 bytes, distinct from the 6,495-byte release-tree blob; the verifier retains the actual published version. The manifest identifies sources whose upstream Git equality was not checked rather than assuming it.

## Stage private inputs without executing them

`stage-inputs.py` accepts exact previously downloaded public archives. It never downloads or runs Rust/Cargo, a build script, or an installer. It checks the same published compressed and expanded source pins, all selected source identities and a fixed workspace selector. The workspace has 1,938 regular files (13,422,353 bytes), excluding 942 archive files not needed for this metadata workspace. For the four Rust component archives, it verifies the complete compressed pins, bounded TAR inventory, exact official component/manifest records and the individually pinned 149 installed payload roles. No distribution is performed.

```sh
python3 stage-inputs.py workspace --archive /path/to/polars-1.30.0.tar.gz --output /private/fresh-polars-stage
python3 stage-inputs.py toolchain --archive-dir /path/to/four-rust-archives --output /private/fresh-rust-stage
```

Use fresh, non-symlink output directories; the script creates owner-only directories and files (0700/0600, executables 0700). It emits a path-relative receipt only after all checks. A failed partial stage has no successful receipt and must not be used. The script's tests use synthetic archives; the corresponding exact genuine private stages and independent readbacks were actually measured separately. Neither implies a runtime PASS.

## Why WASIp1 remains a target preflight

The genuine fixture uses `pl.from_arrow(t).group_by('k').agg(pl.col('v').sum()).sort('k')` and converts the resulting series to a Python list. Its source-level path goes from eager methods through LazyFrame collection to the in-memory engine when the Auto sink is not a file or partition. The actual group-by/partitioned and sort executors are among the selected sources.

The published root crate defaults to `all` and `nightly`. The binding's base Polars dependency itself enables 66 features; a no-default-features build is not automatically a small or equivalent implementation. The published non-Emscripten Wasm pool uses direct installation but delegates join, spawn and scope to Rayon. [Locked Rayon-core 1.12.1](https://docs.rs/rayon-core/1.12.1/rayon_core/) documents a sequential fallback for implicit global pool creation on unsupported thread targets, but nonblocking spawn may not run. [Rust's WASIp1 target documentation](https://doc.rust-lang.org/stable/rustc/platform-support/wasm32-wasip1.html) likewise distinguishes the no-thread target from WASIp1-threads. These are source and documentation observations, not evidence of a working guest.

The fixed nightly (2025-04-19) distribution manifest gives a candidate x86_64 Linux host compiler/Cargo/stdlib and wasm32-wasip1 std set of 142,247,908 compressed bytes. All four exact official archives and the selected 149-file private toolchain payload (665,215,265 bytes) were independently verified. The actual isolated Rustc 1.88.0-nightly and Cargo 1.88.0-nightly reported WASIp1 single-thread target metadata, panic abort and static relocation. No installer script or global installation was used. The genuine Cargo local metadata lists 23 workspace packages with no resolved dependency graph. An offline locked target tree could not check out the pinned PyO3 fork. A subsequent bounded online locked attempt fetched both pinned Git sources and the registry index, but Cargo refused to change the published lock. The original lock remains exact. A diagnostic private alternate lock reduced 544 recorded packages to 440 (104 removed, zero new identities, 22 remaining dependency records changed); a real offline tree then stopped at the first missing crate archive. This is not active dependency resolution. Target allocator/provider closure, native extension initialization, static registry, strict link and the original calculation remain separate prerequisites. Do not treat the verifier's source-only success as a native build or runtime PASS.

Only public input URLs, content pins, source-role identities and technical constraints are committed. License notices and distribution review remain required for any later executable or upstream-material delivery. The recipe does not change deployment, workflow permissions or the live Site.

## Canonical Python runtime-source data (not a wheel)

The fixed published pyproject selects Maturin and `py-polars/Cargo.toml`, without a Python source or module-name override. The [Maturin v1.3.2 source](https://github.com/PyO3/maturin/blob/v1.3.2/src/project_layout.rs) and [v1.8.3 source](https://github.com/PyO3/maturin/blob/v1.8.3/src/project_layout.rs) select the pyproject directory by default unless the alternate src layout exists. The published archive has neither src-layout marker, and the actual Cargo target name is `polars` (`cdylib`). Therefore use the root `polars/` archive package, not the duplicate `py-polars/polars/` alias.

```sh
python3 stage-inputs.py runtime-data --archive polars-1.30.0.tar.gz --output ./private-polars-python-data
```

The command verifies the fixed official sdist and complete logical TAR inventory, validates the two genuine packaging controls, and stages 185 private Python/data leaves (3,492,434 bytes) beneath `site-packages/polars/`. LICENSE and the published PKG-INFO are preserved separately under `provenance/`; they are not an installed wheel or generated metadata. The duplicate alias has the same logical path, size and mode roster, but its raw bodies are not reread or assumed equal; existing known source-pin comparisons are reported. Every staged leaf is hashed and read back, without running Python package code. A failed stage is not usable without a successful receipt. The actual native module, CPython registry, final link, allocator and original guest remain separate HOLD gates.

The actual fixed sdist was processed with this CLI and its output independently verified: all 185 source/data leaves and both provenance files (16,017 provenance bytes) matched current SHA-256 and Git blob identities; three empty source leaves were verified by exact metadata. All 16 previously known cross-alias source pin comparisons matched. The source manifest records the path-free actual receipt member/provenance rows for subsequent comparison; the executable stage still authenticates the official archive and recomputes the rows rather than trusting them blindly. Local synthetic tests were 33/33, including 12 new runtime-data tests. This is an actual source-data stage **only**, not an import, native build, strict link or original calculation PASS.
