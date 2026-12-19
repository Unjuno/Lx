# Original Linux SymPy integral in LX

This fixed synthetic no-input case preserves the exact expression and interval
in [the original Linux verifier](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L22):
an actual SymPy 1.14.0 `integrate(x*x, (x,0,1))` operation evaluates to the reduced
rational number `1/3`. It does not certify arbitrary expressions or all SymPy
APIs. A [different offline calibration example](../sympy-gaussian-calibration/)
in the 114-distribution audit is not evidence of this precise original case.

Run `python3 -IB prepare.py` to print the deterministic project manifest and
offline-generated arguments. It does not send requests. The immutable ZIP has
a single module `lx_legacy_sympy_interval` and no input data, dependency bundle,
network or native extensions of its own. For a host-only verification:

```sh
python3 -IB lx_legacy_sympy_interval.py | python3 -IB verify_stdout.py
```

The independent checker has no SymPy dependency and certifies a reduced
integer pair, not a decimal approximation. [Host evidence](host-evidence.json)
is not proof of WASI, hosted MCP, or storage. No Linux service is needed by
the project itself. Producing a formal LX result requires separate approval
and a compatible verified WASI target; never resubmit an unknown request.

## Measured local WASI and recovery

[Recorded output](wasi-terminal.json) comes from one real metered WASI guest
(3.202 seconds, 251,542,067 / 650,000,000 fuel), fed the same 621-byte project
via the actual source-level `researchCall` project handler. It verified
SymPy 1.14.0, the reduced answer `1/3`, observed stop, exit 0 and complete
stdout. A simulated object store recorded one claim, one terminal write and
one archived result. After advancing the simulated clock beyond the
24-hour hot history window, a new read-only connection returned the same
job, attempt and output, plus its matching receipt. No extra guest started.

The artifact pairing matters: metered WASM and loader from the identified
Sites source, a tracked earlier scientific ZIP (SHA `b5f35e71…`),
and unused plotting placeholders. The hosted Python ZIP, platform and R2
are not attested by this test. This does not claim the deployed LX executed
the case, that production retention is unlimited, or that other packages
in the original Linux lock are available.

Read saved output without starting a guest:

```sh
node run_offline.mjs --verify-saved
```

Only for a **new authorized isolated check**, pass an exact local source
checkout and its `dist/server/wasi` path. Provide a previously unused journal
prefix so a crash or unresolved start does not lead to a second launch.
The wrapper performs no network operations.

```sh
node run_offline.mjs --run VERIFIED_SITE_SOURCE VERIFIED_DIST_SERVER_WASI FRESH_JOURNAL_PREFIX
```
