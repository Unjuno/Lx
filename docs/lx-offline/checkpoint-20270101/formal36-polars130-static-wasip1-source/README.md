# LX36: Polars 1.30.0 static WASIp1 source recovery

This is an **inert source-only recovery checkpoint**, not a runnable release, an Actions workflow, a native binary, a CI result, or a claim that LX's Arrow–Polars–DuckDB original has completed. The original is the public `arrow-polars-duckdb` case at the immutable source commit listed in `source-lock.json`; the actual same-guest original must still complete with normal termination and durable result readback.

## Included

- `source-lock.json`: official source distribution, Rust components, immutable PyO3 fork, and relevant public source pins.
- `polars-1.30.0-staticlib.patch`: the **one-line** crate-type change to the real Polars Python crate, reversible against the exact published input.
- `Cargo.lock.wasi-static-derived`: the profile-specific derived lock for the published source workspace; package sources/checksums are public metadata. The published original lock must remain separately preserved.
- `LICENSE.polars`: upstream MIT license.

The PyPI source distribution is authoritative for this workspace. Its root manifest omits the absent docs workspace member, and its Polars Python library manifest adds README metadata. The source distribution has no local `polars-dylib` or `polars-testing` member. Do not restore missing workspace members or claim that this distribution is the entire Git checkout. The normalized lock retains original package/source/checksum identities for retained dependencies; the absent local members and unneeded lock closure are removed.

## Source preparation

Use the exact official source archive and component checksums in `source-lock.json`. Authenticate the archive before safe bounded extraction, reject escaping paths/links, and verify the published manifest and original lock pins. Keep the original source and archive immutable and prepare a separate working source tree.

In that working copy, verify the pristine `py-polars/Cargo.toml` pin before applying the patch and verify the exact result pin after it. Replace only the working copy's Cargo.lock with `Cargo.lock.wasi-static-derived` and verify its listed SHA-256. Do not modify the original source tree.

The selected target configuration uses the genuine stock allocator option, rather than a new allocator implementation. Merge this two-argument array into the existing, authorized Cargo target configuration (do not discard other material-integrity configuration):

```toml
[target.wasm32-wasip1]
rustflags = ["--cfg", "allocator=\"default\""]
```

Require the actual locked compiler's target cfg to show allocator="default", wasm32/WASI preview1, pointer width 32, and no target_feature="atomics". The selected unit graph must not select an alternative allocator. The Rust toolchain is the exact nightly in the source lock. Resolve authenticated registry/Git material using the lock, then close acquisition before target compilation.

Portable source-stage commands, using the verified toolchain's cargo on PATH and a separate Cargo home/target directory, from the prepared workspace:

```sh
cargo build -p py-polars --lib --target wasm32-wasip1 --release \
  --no-default-features --locked --offline -Z unstable-options --unit-graph
```

This is the **final py-polars target graph**, not a standalone substitute for it. Do not assume a separate core crate invocation has the same resolved feature/consumer graph or reusable object identity.

Only after the genuine CPython 3.15.2 target configuration, headers, static runtime, and locked dependency closure have been authenticated, supply the actual verified target PyO3 config and perform the selected consuming build (same target flags/profile/source/lock):

```sh
PYO3_CONFIG_FILE="$VERIFIED_CP315_TARGET_CONFIG" \
  cargo build -p py-polars --lib --target wasm32-wasip1 --release \
  --no-default-features --locked --offline
```

No configuration file is fabricated by this checkpoint. The actual resulting static archive, physical `PyInit_polars`, genuine `polars.polars` module registration, stock Arrow C Data pointer/lifetime ABI, and full same-guest PyArrow/Parquet + Polars + DuckDB original are still required. Do not replace them with a scalar calculation, isolated guest, dynamic native module, or a synthetic import. Preserve the same original workload, existing formal profiles, runtime limits, and durable retrieval. An actual release and deployment require separate authorization and independent validation.
