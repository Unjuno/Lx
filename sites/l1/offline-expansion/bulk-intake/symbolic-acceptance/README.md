# LX archived WASI: exact SymPy and missing symbolic dependency

This checks the archived pinned LX guest locally, not the production Site.
No wheels are installed or verified. Syntax, imports and test operations use
the actual package implementations. No downloaded fixture or synthetic stand-in
for either API is used.

## SymPy 1.14.0 and mpmath 1.3.0

The exact read-only `python315-l1.zip` was the archived bundle containing both
packages. The verifier checks that bundle's SHA-256
`6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276`, the loader,
the shim, and the meter-instrumented WASI executable. The guest separately
checks both `__version__` values and both import origins within that archive.

```sh
node verify.mjs "$ARCHIVED_PREFLIGHT" sympy
```

The public SymPy API returned the exact factorization of
`x**4 - 5*x**2 + 4` as `(x - 2)*(x - 1)*(x + 1)*(x + 2)`, and the exact
definite integral from 0 to 1 of `(x+1)*(x**2+1)` as `25/12`.
`sqrt(2).evalf(80)` matched the separately computed integer square-root and
rounding midpoint, with 80 significant digits:

```text
1.4142135623730950488016887242096980785696718753769480731766797379907324784621070
```

The pinned canary output was 193 B, SHA-256
`f902ca0a65787c3817724fc4971cfc096185dd3a1c5a024abbf430156cb738d8`,
exit 0, empty stderr, 245,903,936 fuel. The prior development probe's
mistaken import of a nonpublic `MPQ` symbol was removed; it is not a
dependency of these public operations. No execution blocker remains for
this bounded archival test. It does not show that a new unbundled SymPy
dependency ZIP fits LX transfer limits or that every API is supported.

## Missing-required-package negative for the saved legacy join

The saved [logic-stack](../logic-stack/) canary is not edited. Its positive
bindings are `[["north",2],["south",4]]`; output 148 B, pin
`6d41c8bc930c2957a24404bf8730a7b93d9c15c05bf151072f78b6e299ce57ce`.
Package source pins are in its [lock](../logic-stack/source-lock.json):
cons 0.4.7, miniKanren 1.0.5, etuples 0.3.10, logical-unification 0.4.7,
multipledispatch 1.0.0, toolz 1.2.0, and typing_extensions 4.16.0.

Starting in this directory, use a restored good `logic-stack.zip` from
that recipe and the same archived runtime as above. Reproduce the real
guest negative with this command (temporary generated ZIP only):

```sh
NEG_DIR="$(mktemp -d)" && (
  trap 'rm -f "$NEG_DIR/logic-missing-typing.zip"; rmdir "$NEG_DIR"' EXIT
  python3 -I -S -B prepare_missing.py "$PREPARED_LOGIC/logic-stack.zip" "$NEG_DIR/logic-missing-typing.zip" &&
  node verify.mjs "$ARCHIVED_PREFLIGHT" missing-logic ../logic-stack "$NEG_DIR/logic-missing-typing.zip"
)
```

Only `typing_extensions.py` is omitted from the pinned positive archive.
Every byte of the other 61 members matches; the narrow negative ZIP
is 95,041 B, SHA-256
`f0b750357ede840771ab594a4245e920fe87ce549eea47d13fe7350d20df4599`.
The unchanged guest code returned exit 1, empty stdout, no runtime trap,
and actual stderr `ModuleNotFoundError: No module named 'typing_extensions'`.
It consumed 191,105,382 fuel; wrapper exit 0 means it observed the expected
guest failure. This differs from refusing a missing input inside the
packager before the guest starts. Keep the negative ZIP and runtime
outside Git. No Site calls or deployment were involved.
