# LX portable WASIp1 recipes

These are build-host tools for the existing LX GPT Sites runtime, not a new Linux service or a new Site. This tree does **not** activate a profile, alter `material-contract.json`, publish private runtime inputs, or certify any fixed original guest calculation.

Each package directory contains a `recipe.json` (`lx.portable-recipe/v1`), its executable, package-specific source/material pins, instructions, and deterministic unit tests. The common dispatcher validates the named relative Python entrypoint, declared public pin format, WASIp1 target and the stated evidence boundary. Each package's own verifier validates the supplied actual bytes against its declared pins. It does not supply private materials, download anything implicitly, or run a guest. Package scripts must fail closed on missing or mismatched inputs.

From the repository root:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py list
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py check all
python3 -IB -m unittest discover -s sites/l1/gpt-sites-runtime/recipes -p test_run_recipe.py -v
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py test all
```

For an explicit package operation, first read its README, then invoke a named entrypoint with exactly the supplied arguments:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run <recipe-id> <entrypoint.py> -- <package-arguments>
```

The dispatcher starts the child in the selected recipe directory, not the
directory from which you launched the dispatcher. Forwarded relative input
or output paths are therefore interpreted relative to that recipe directory.
Prefer absolute paths for operator-supplied inputs and fresh outputs. For example,
after verifying the exact Arrow source tree:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow apply_profile.py -- \
  --source /path/to/verified-arrow-source --out /path/to/fresh-arrow-profile
```

An operation requiring a source download, target toolchain, or private ABI input must be explicitly selected by the operator. A successful source-preflight or compile-only operation does not imply strict link, native runtime equivalence, original result, or deployment. The supplied public input pins and the package-specific output receipt remain distinct.

## Existing runtime boundary

The same-Site v71 composition in the parent directory requires its independently authorized complete baseline and exact supplied physical materials. These recipes do not replace that contract or its separate owner/ACL/rollback/cutover checks. Existing repository CI workflows are unchanged; the new package test commands are local deterministic checks, not claims that existing GitHub Actions ran them. Any future integration into a workflow is a separate change.

The common recovery input checker is a separate offline material gate. It verifies the exact supplied shared native operand identities against its role contract and leaves historical archive identity, strict link, original science, Site readiness and distribution gates false:

```sh
node --test sites/l1/gpt-sites-runtime/tests/check-native-recovery-inputs.test.mjs
node sites/l1/gpt-sites-runtime/scripts/check-native-recovery-inputs.mjs \
  --input-root <owner-local-directory> --manifest inputs.json
```

The supplied manifest uses `lx.native-recovery-inputs/v1` with `roles` entries `{id,file}`, where each file path is relative to the caller-supplied input root. The public role contract is `sites/l1/gpt-sites-runtime/recovery/common-runtime-contract.json`. No runtime routing is enabled by recipe metadata.

## L19 source and toolchain preflight

The [DuckDB 1.3.0 recipe](duckdb/README.md) checks the fixed published source
archive and seven upstream source anchors. The [Polars 1.30.0 recipe](polars/README.md)
checks the fixed published source and can stage the exact workspace and four
pinned Rust distribution archives without running an installer. Use only
fresh private output directories for staging:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run duckdb verify_source.py -- \
  verify --archive /path/to/duckdb-1.3.0.tar.gz
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run polars stage-inputs.py -- \
  workspace --archive /path/to/polars-1.30.0.tar.gz --output /private/fresh-polars-stage
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run polars stage-inputs.py -- \
  toolchain --archive-dir /path/to/four-rust-archives --output /private/fresh-rust-stage
```

These stage source/toolchain inputs only. They do not complete the Cargo
active dependency graph, native extension build, strict link or original
L19 execution, and no live Site routing changes.

## CPython WASIp1 static-provider source profile

The [CPython 3.13.18 WASIp1 recipe](cpython-wasip1/README.md)
provides offline source and configured-text checks plus an explicit
static-only command plan for operator-supplied, pinned public inputs.
An independently checked native build produced 289 Wasm object members
in the static CPython archive. The selected target configuration and
archive member evidence are provider-level results, not a complete
Python-extension link or original scientific execution.

The common dispatcher can discover and check this source-preflight recipe
without changing existing workflows or GPT Sites routing. The recipe does
not download sources, install a runtime, execute build commands, or
start a guest calculation.
