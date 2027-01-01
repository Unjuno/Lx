# Polars 1.30.0: narrow WASIp1 source adaptations

This is an additive source-recovery companion to `README.md` and `source-lock.json` in this directory. It does not replace the existing staticlib patch, derived Cargo lock, or upstream license. Use the exact publisher PyPI sdist pinned in the base source lock. Publisher source attribution identifies the official Polars `py-1.30.0` tag at commit `ee0903b7d8cf4ddfa2a2f342d9ab44dea6e67399` ([repository](https://github.com/pola-rs/polars)); this is not a claim that the sdist is byte-identical to a Git checkout. Keep `LICENSE.polars` with the source.

## Exact source differences

1. `polars-1.30.0-fmt-no-tty.patch` replaces the stock `fmt` feature with stock `fmt_no_tty` in `crates/polars-python/Cargo.toml`. Polars forwards these to the corresponding `polars-core` features; the latter keeps `comfy-table` formatting without terminal integration. This is not a promise of equivalent interactive terminal behavior.
2. `polars-1.30.0-known-timezones-equivalent.patch` replaces only the timezone-name helper in `crates/polars-python/src/datatypes.rs`. The upstream helper returns an array of `&'static str` names from `chrono_tz::TZ_VARIANTS[i].name()` in variant order; the stock binding converts them to owned strings. The narrow binding directly iterates those same variants and returns the same ordered strings. The existing direct dependency is locked to `chrono-tz 0.10.3`. This is not a stub, and does not claim support for other timezone arithmetic without the corresponding stock feature.

Retain the base explicit feature set and append exactly:

```text
object,polars-python/string_normalize,polars-python/serde_json
```

These are existing stock feature selections, not fabricated definitions. Keep the base no-default-features selection, the non-TTY formatting choice, and the existing derived Cargo lock. Do not enable the broad `timezones` feature merely for this name enumeration. The `object`, `string_normalize`, and `serde_json` features have their normal upstream implementations.

Use `source-lock-narrow-wasip1-addendum.json` to check the exact upstream file SHA-256 values, patch SHA-256 values and expected resulting file SHA-256 values. Apply the patches only against those exact source files (for example, a dry run with `patch --dry-run -p1 --forward` followed by the actual patch after the pre-image checks). Recheck the resulting files; otherwise stop instead of guessing a hunk or editing another release. Follow the base source-recovery procedure for the target toolchain and locked dependency graph.

This addendum is inert source only. It contains no compiled archive, build output, private data, workflow or deployment. A complete genuine static link, guest execution of the original scientific workload, and capacity checks are separate requirements.
