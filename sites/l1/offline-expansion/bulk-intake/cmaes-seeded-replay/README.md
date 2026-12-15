# LX archived WASI: deterministic cmaes replay

This runs the existing [pinned cmaes-calibration LX case](https://github.com/Unjuno/Lx/tree/264763f76943dd7d9b805a05a9b2c4278458a63f/sites/l1/examples/cmaes-calibration)
through two separate archived CPython 3.15.2/WASI guest processes. Neither
the objective nor the verifier from that case is modified. The exact
source-only archive is **cmaes 0.13.1**, upstream
`f86f8b4b2eef8499ddd72ec749d4a4cdfbb37e19`, **174,235 B**, SHA-256
`89b948ca1b70a61411ba35740ab8deb327e0e9e57bec8ced73d3e79db09ad70f`.
The existing builder verified all 14 original members and preserved
the MIT license. No wheel was installed.

## Workload

Minimize `||A x − b||²` on `x in [-2,2] × [-2,1] × [0,2]`, with:

```text
A = [(4,3,-1), (2,-3,2), (3,-1,4), (1,2,3)]
b = [-1.4453125, 6.265625, 6.6953125, 3.1640625]
start = [-1, 0, 0.25]; sigma = 0.45; seed = 23
```

The independent exact minimum in this box is `12255/16384 = 0.74798583984375`
at `x = (0.5, -0.75, 1.25)`. The unchanged `cmaes.CMA` ask/tell case
uses population 8, 48 generations maximum and 385 objective evaluations
maximum. It must reach gap at most **1e-5**, with maximum coordinate error
at most **0.002**. The replay independently recomputes the reported objective
at its returned candidate and checks bounds and evaluation counts.

Both runs reached **0.7479862685847393** from **155.43548583984375** in
**46 generations, 369 evaluations**. Gap **4.287409892667071e-7**; maximum
parameter error **0.00013995311807374344**. The best vector was
`[0.49986004688192626, -0.7498947436046554, 1.2501021593268486]`.
Both exited 0 with empty stderr and produced identical **272 B** stdout,
SHA-256 `de860b90d55a35f0d3c26646841104b418c610453ba5fe391ac023a82794ff4b`
(also matching the prior single guest receipt). Measured fuel differed
between repeats: 181,139,783 and 181,119,068.

## Reproduce

Use the linked original example directory at `$ORIGINAL_CMAES_EXAMPLE`,
the separate old pinned runtime at `$ARCHIVED_LEGACY_RUNTIME`, and the
exact source ZIP rebuilt per the original example at `$PINNED_CMAES_ZIP`.
The wrapper checks the original verifier's immutable Git blob before
running it; it independently checks both guest results.

```sh
node verify_seeded_replay.mjs "$ORIGINAL_CMAES_EXAMPLE" "$ARCHIVED_LEGACY_RUNTIME" "$PINNED_CMAES_ZIP"
```

This demonstrates reproducibility of the **reported** result on one fixed
archived runtime; it does not assert identity across host NumPy builds,
every proposal's trace, other seeds/optimizers, every type of objective,
the official wheel, or the current hosted dependency route. Nothing
was deployed or submitted to a Site.
