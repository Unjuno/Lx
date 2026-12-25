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

The fixed nightly (2025-04-19) distribution manifest gives a candidate x86_64 Linux host compiler/Cargo/stdlib and wasm32-wasip1 std set of 142,247,908 compressed bytes. All four exact official archives and the selected 149-file private toolchain payload (665,215,265 bytes) were independently verified. The actual isolated Rustc 1.88.0-nightly and Cargo 1.88.0-nightly reported WASIp1 single-thread target metadata, panic abort and static relocation. No installer script or global installation was used. The genuine Cargo local metadata lists 23 workspace packages with no resolved dependency graph. An offline locked target tree could not check out the pinned PyO3 fork. A subsequent bounded online locked attempt fetched both pinned Git sources and the registry index, but Cargo refused to change the published lock. The original lock remains exact. A diagnostic private alternate lock reduced 544 recorded packages to 440 (104 removed, zero new identities, 22 remaining dependency records changed); a real offline tree then stopped at the first missing crate archive. That first missing-archive stop was not active dependency resolution. The later actual staticlib graph is described below. Target allocator/provider closure, native extension initialization, static registry, strict link and the original calculation remain separate prerequisites. Do not treat the verifier's source-only success as a native build or runtime PASS.

Only public input URLs, content pins, source-role identities and technical constraints are committed. License notices and distribution review remain required for any later executable or upstream-material delivery. The recipe does not change deployment, workflow permissions or the live Site.

## Canonical Python runtime-source data (not a wheel)

The fixed published pyproject selects Maturin and `py-polars/Cargo.toml`, without a Python source or module-name override. The [Maturin v1.3.2 source](https://github.com/PyO3/maturin/blob/v1.3.2/src/project_layout.rs) and [v1.8.3 source](https://github.com/PyO3/maturin/blob/v1.8.3/src/project_layout.rs) select the pyproject directory by default unless the alternate src layout exists. The published archive has neither src-layout marker, and the actual Cargo target name is `polars` (`cdylib`). Therefore use the root `polars/` archive package, not the duplicate `py-polars/polars/` alias.

```sh
python3 stage-inputs.py runtime-data --archive polars-1.30.0.tar.gz --output ./private-polars-python-data
```

The command verifies the fixed official sdist and complete logical TAR inventory, validates the two genuine packaging controls, and stages 185 private Python/data leaves (3,492,434 bytes) beneath `site-packages/polars/`. LICENSE and the published PKG-INFO are preserved separately under `provenance/`; they are not an installed wheel or generated metadata. The duplicate alias has the same logical path, size and mode roster, but its raw bodies are not reread or assumed equal; existing known source-pin comparisons are reported. Every staged leaf is hashed and read back, without running Python package code. A failed stage is not usable without a successful receipt. The actual native module, CPython registry, final link, allocator and original guest remain separate HOLD gates.

The actual fixed sdist was processed with this CLI and its output independently verified: all 185 source/data leaves and both provenance files (16,017 provenance bytes) matched current SHA-256 and Git blob identities; three empty source leaves were verified by exact metadata. All 16 previously known cross-alias source pin comparisons matched. The source manifest records the path-free actual receipt member/provenance rows for subsequent comparison; the executable stage still authenticates the official archive and recomputes the rows rather than trusting them blindly. Local synthetic tests were 33/33, including 12 new runtime-data tests. This is an actual source-data stage **only**, not an import, native build, strict link or original calculation PASS.

## Exact dependency cache and staticlib unit graph (planning only)

`target-preflight.json` records the independent, path-free source-input and diagnostic facts. The published original lock remains unchanged. It has 544 package records; the separate private diagnostic lock has 440 (410 registry records), with 104 removed identities, no new identities, and 22 changed retained dependency records. The candidate lock is **not** committed as a replacement for the published lock. Supply the exact private candidate separately and verify its SHA-256 before using it. A different lock is a different experiment.

All 275 checksum-pinned candidate registry archives were actually acquired and independently verified without rerunning the previous successful downloads: 26,091,419 compressed bytes, 151,023,616 expanded bytes, 13,644 logical members and 139,969,450 regular bytes. The pre-feature candidate set is not the final active package list. The portable cache verifier takes an exact isolated directory of these archives, recomputes SHA-256 and bounded logical TAR framing, and rejects unsafe paths, duplicate members, link/sparse/special entries, unexpected modes, file-ancestor collisions and mismatches. It never downloads or extracts.

```sh
python3 verify-target-preflight.py cache --cache-dir /private/exact-candidate-crates
```

The fixed [Cargo source](https://github.com/rust-lang/cargo/tree/d811228b14ae2707323f37346aee3f4147e247e6) implements `--crate-type staticlib` and `--unit-graph` for `cargo rustc`. It constructs and serializes the unit graph before returning, prior to the BuildRunner. The actual diagnostic used the same fixed nightly, offline/frozen resolution, the private exact candidate lock, isolated cache/output, target allocator cfg `allocator="default"`, and a real Rustc guard that forwarded only fixed version or `--print` metadata invocations. Its four actual compiler invocations were metadata only. No source was compiled and no build script was run. The prior 18 derived source-cache trees were retained without deletion; Cargo freshly prepared 275 verified archives and every relative file path and size matched the independent archive inventories. Only target metadata was emitted, not a native library.

The measured command shape (retain `--unit-graph`, the exact fixed toolchain and offline/private isolation; this is not a build invocation):

```sh
cargo rustc --crate-type staticlib --frozen -Z unstable-options --unit-graph \
  --lockfile-path /private/candidate/Cargo.lock \
  --target wasm32-wasip1 --package py-polars --no-default-features \
  --features object --lib --profile release \
  --manifest-path /private/polars-workspace/py-polars/Cargo.toml
```

The actual graph has 248 reachable units and 582 edges. The root is `py-polars` 1.30.0, target crate `polars` as a `staticlib`, WASIp1, release profile, object feature. There are 166 target-platform and 82 host units. The 207 build and 41 run-custom-build entries are **planned units**, not executed jobs. The active package identities comprise 134 registry, five fixed Git and 19 local packages; 141 of the verified candidate registry archives are inactive in this measured graph. The graph propagated ABI3-py39 and extension-module to PyO3, its FFI and build-config crates. Its exact Rust cfg uses the genuine default allocator source branch. The fixed target configuration candidate describes CPython 3.13 static pointers at 32 bits; normal-GIL ABI3 clamps the effective limited API to 3.9. Configuration activation and actual build-script outputs remain unverified.

To verify a previously captured graph, supply the exact candidate lock and the caller paths **appearing in that graph**. The verifier normalizes unit roles and edges without embedding absolute paths or relying on numeric unit ordering. It can also check the exact original published lock separately. The verifier itself never starts Cargo or a compiler.

```sh
python3 verify-target-preflight.py unit-graph \
  --graph /private/cargo-unit-graph.json \
  --alternate-lock /private/candidate/Cargo.lock \
  --published-lock /private/polars-workspace/Cargo.lock \
  --workspace /private/polars-workspace \
  --cargo-home /private/cargo-home
```

The exact independently captured genuine graph and candidate lock were reused for the portable semantic verifier, with no original archive or graph body read again and no Cargo replay. The normalized graph pin is 246,952 bytes with SHA-256 `be51f35539daaee3c42c073d3a0b58abf96f339e5769b2de6e78408696b41cf7`. The 22 new local synthetic tests and three CLI help checks are separate from this genuine captured-graph verification; they do not establish the actual cache or guest by themselves.

The nominal measured release profile includes opt-level 3, thin LTO, line-tables-only debuginfo and `panic=unwind`, while the actual fixed WASIp1 target metadata specifies panic abort. Before any actual build, explicitly reconcile the profile and re-evaluate applicable graph/profile facts. Target build-script outputs, static Rust native providers, PyInit machine symbols, CPython module registration, strict final link and the original L19 calculation are still **HOLD**. No source archive, private raw graph, alternate lock, compiled artifact or Site change is included here.


## WASIp1-only LZ4 source profile

The stock dependency graph above remains the stock reference. The separate
`lz4-wasip1-profile.json` and `stage-lz4-wasip1-profile.py` reproduce one
narrow source-only candidate for `lz4-sys` 1.11.1+lz4-1.10.0. An actual
stock C translation unit under WASIp1 included the crate's wasm shim headers
and emitted callable `rust_lz4_wasm_shim_malloc`, `rust_lz4_wasm_shim_free`
and `rust_lz4_wasm_shim_calloc` dependencies. The independently observed
Rust source excludes that shim module for WASI. A separate actual
representative compile of the same C source, changing only the shim include
path, emitted the ordinary typed `malloc`, `free` and `calloc` dependencies
that matched genuine SDK definitions. All 50 strong C definition names and
types matched; the counts remained 53 code bodies and three data segments.
The object bytes differed. This is not a Cargo-emitted compilation or final
link proof.

The source profile replaces exactly one conditional in `build.rs`, only
for the literal target `wasm32-wasip1`:

```diff
-        || target.starts_with("wasm32-wasi")
+        || (target.starts_with("wasm32-wasi") && target != "wasm32-wasip1")
```

The other original WASI-prefix, unknown-unknown and Emscripten behavior is
not changed by this candidate. The exact original MIT wrapper notice is
included as `LICENSE.lz4-sys` and preserved in the reconstructed crate.
Bundled third-party source, dependency and binary distribution obligations
are separate; no upstream crate body, private graph, lock, or binary is
included in the repository.

Supply the pinned original registry archive explicitly; the CLI never
downloads or invokes Cargo, compilers, or staged code. Use an absolute
fresh private output directory:

```sh
python3 stage-lz4-wasip1-profile.py \
  --archive /private/lz4-sys-1.11.1+lz4-1.10.0.crate \
  --output /private/lz4-wasip1-profile
```

The full original compressed SHA-256, bounded logical TAR, all 219 original
source and resulting candidate file pins, complete directory roster and
the exact inverse of the sole edit are checked. The candidate is written
under `/private/lz4-wasip1-profile/crate`; its private `receipt.json` is a
sibling, and the CLI must exit successfully with `GO: true` before the
stage is usable. An actual genuine pinned copied archive passed this
portable CLI, producing 219 source files (1,705,647 bytes) and 45
directories. Separate independent current readback verified all 219
source SHA-256/modes, the 45-directory namespace, exact full inverse and
forward edit, unchanged MIT SHA-256/Git identity and receipt. The 20 local
synthetic tests and help check remain separate.

Use a separate private Cargo path patch (not the stock lock or source):

```toml
[patch.crates-io]
lz4-sys = { path = "/private/lz4-wasip1-profile/crate" }
```

The measured candidate diagnostic lock had 440 packages and changed only
the registry-to-local `lz4-sys` identity; the other 439 records and
original published lock remained unchanged. The patched metadata graph
retained all 248 units and 582 edges, with 133 active registry, five fixed
Git, 19 workspace and one derivative package. Only the three LZ4 units
changed origin/source-role relative to the stock graph. The genuine
relocated private `--frozen --unit-graph` produced the same complete
patched unit/edge/profile/feature graph and four real Rustc metadata-only
queries. Cargo locally prepared 141 known inactive source packages in the
copied cache; all original checked metadata and the previous 9,189 copied
regular file stamps were unchanged. The added package leaves were
verified by relative path/size/mode, not by a new individual content SHA
claim.

This profile and graph are **source-only / metadata-only**. The genuine
Rust static library, actual compiled `PyInit_polars`, executed build
scripts, strict final executable link, Python static registry, original
L19 calculation and live Site remain **HOLD**. The existing stock target
preflight verifier is unchanged and does not accept the path-patched
graph as the stock graph.


### Verify the measured LZ4-patched graph

A separate pure verifier accepts the captured path-patched Cargo
`--unit-graph` JSON and the exact prior stock and patched private
diagnostic locks. The stock target-preflight verifier and its original
graph/lock contract remain unchanged.

```sh
python3 verify-lz4-patched-graph.py \
  --graph /private/captured-patched-unit-graph.json \
  --stock-lock /private/stock-diagnostic/Cargo.lock \
  --patched-lock /private/patched-diagnostic/Cargo.lock \
  --workspace /private/polars-workspace \
  --cargo-home /private/cargo-home \
  --derivative /private/lz4-wasip1-profile/crate
```

Pass the actual absolute paths appearing in the captured graph; the
optional `--published-lock` separately authenticates the unmodified
published lock if supplied. The verifier authenticates both exact
440-package diagnostic lock byte pins and verifies that only the identity
and registry checksum of `lz4-sys` changed to the local source. It checks
the exact three derivative roles (target library, host build-script
build, and target run-custom-build). It then substitutes only those
three package origin and target source-role fields **in memory for
comparison** with the unchanged stock semantic verifier. No supplied
graph, lock, source or output file is modified.

The normalized comparison semantic pin is 246,952 bytes, SHA-256
`be51f35539daaee3c42c073d3a0b58abf96f339e5769b2de6e78408696b41cf7`.
The actual patched graph has 248 reachable units and 582 edges, 133
active registry packages, five fixed Git packages, 19 workspace
packages, one derivative package, and 142 inactive candidate registry
archives. This is a unit-graph planning measurement; it is not a complete
native provider or link closure.

The 16 local synthetic tests and CLI help check passed. A separate
neutral-path fixture reconstructed only from the independently measured
path-free patched projection also matched the exact stock comparison
semantic pin; this fixture is not a replay of actual raw Cargo output.
A separate genuine portable CLI invocation read the exact existing captured
relocated graph (258,431 bytes) and the two exact held diagnostic lock
copies, and returned GO with the full measured stock comparison semantic
pin and patched package counts. Independent current receipt readback
confirmed the exact canonical CLI output and both private lock metadata
rows without rereading either lock or the graph. It did not read the
optional published-lock
input; the earlier unchanged-published-lock proof remains separate.
The verifier never
runs Cargo, Rustc, staged source, build scripts, a final link or Wasm
guest; no private graph, lock or executable is included.
