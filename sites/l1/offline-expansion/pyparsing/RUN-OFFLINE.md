# Offline verification of the bounded numerical expression parser

This fixture is fixed to ASCII decimal/scientific literals, explicit x/y
scalar parameters, parentheses and + - * /. It does not evaluate Python,
accept function calls or names beyond x/y, or allow unsupported operators.
Limits (256 characters, 64 tokens, 8 nested parentheses, 8 unary signs)
define supported input, not a throughput guarantee.

The historical Linux owner pin is pyparsing 3.3.3 in
`recovery/linux-cpu/engineering-lock.json`, wheel SHA-256
`ece8c00a69cf01b45d0b1dedabb469c90d8caf996d4fda40f147627a122849a4`.
That wheel was not obtained or executed here. The exact archived
`python-stdlib.zip` with hash `fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4`
contains a 3.3.3 dist-info marker and the corresponding compiled package.
Only its 21 pyparsing members are projected, unmodified, into the
previously tested read-only local WASI base stdlib. This projection is
**not** an external dependency ZIP, a package installer, or a new Site build.

## Reproduce with existing, pinned local inputs

From an empty verification directory that already contains these five
small files (`assemble_test_stdlib.py`, `run_wasi_fixture.mjs`,
`wasi_pyparsing_expression.py`, `test_wasi_pyparsing_expression.py`,
and `expected-stdout.json`), set `ARCHIVED_WASI` to the existing archived
preflight directory. No downloads are performed and no Sites or GitHub
operations are required:

```bash
python3 -B assemble_test_stdlib.py "$ARCHIVED_WASI/python315-l1.zip" \
  "$ARCHIVED_WASI/host/wasi_python/artifacts/python-stdlib.zip" \
  test-stdlib-with-pyparsing.zip > projection-manifest.json
node run_wasi_fixture.mjs "$ARCHIVED_WASI" .
```

Expected projected stdlib SHA-256:
`9d3978f07206fd7254c1de3988bb948599312d8f089b59ba94f22a2be78f3f44`.
Expected stdout is 67 bytes, SHA-256
`3ec2293fb25d51f7ea40f6b9c1478e4671dba1fc2d346010c34726bbdab0e8dd`:
calibration 0.75; precedence/associativity 7.0; package 3.3.3; five
deliberately malformed or unrepresentable cases rejected.
The execution log's time/fuel are measured per archived run and not
claims about current v71 or maximum workload. The complementary
`python3 -B -m unittest -v test_wasi_pyparsing_expression.py`
used the locally installed pyparsing 3.3.2, not the pinned WASI package.
