# L1 research dependency batch: 2026-12-12 JST

This is a selectable dependency set, not a change to the base runtime or to L2–L10. On the owner's L1 v68, all three packages imported and ran in one private WASI job. The exact job source is `smoke.py`; observed output, runtime identity, and content IDs are in `verification.json`.

| Supported example | Package | Fixed version | License |
|---|---|---|---|
| Serial in-memory MCMC | emcee | 3.1.6 | MIT |
| Numerical and categorical design matrices | Patsy | 1.0.2 | BSD-2-Clause |
| Parsing a self-contained LALR grammar | Lark | 1.3.1 | MIT |

No HDF backend, worker pool, or SciPy-dependent emcee moves were verified. The Lark ZIP lacks upstream `.lark` grammar resource files because the current L1 bundle allowlist does not admit them; define the grammar in your source as in the smoke test. This is not native SciPy/PyTorch installation. Import at the beginning of your job, and pass these content IDs through `runner_submit_site_wasi` under `inputs.dependency_ids` in the displayed order (only include packages your job needs):

```json
{
  "dependency_ids": [
    "319b8b3b75f1500e6fe32fa145472f66889d87abbec468ccb6d71a44d588b744",
    "d8bc883e42dd67b2fb3ebc6949a5befc632c09ee89b821c371d021e894c1cbdd",
    "e924180218c94a5367cef5c29bcd6beef1eacf8e2a759d99e07da04a9115a669"
  ]
}
```

## Restore

The checked-in ZIPs contain upstream Python files byte for byte plus upstream license notices. These are exact recovery bytes; SHA-256 equals the content ID. They contain no private data, credentials, or site configuration.

1. Restore your own private L1 using [the v68 instructions](../v68/README.md). Bundles are site-local and are not copied by a Site remix.
2. Verify each ZIP's SHA-256 against the IDs above. Upload to the target Site. If a direct MCP request would exceed its body limit, use `runner_transfer_start` with stable request ID, total length and SHA-256, then `runner_transfer_append` in exact 65,536-byte chunks except the tail, with each chunk's own SHA-256. Use the confirmed offset when resuming. Call `runner_transfer_finish` and verify the returned dataset ID before use.
3. Submit `smoke.py` with the three dependency IDs and inspect the finished job. This is a small compatibility check, not a load test.

Rebuild from the upstream wheel using `python prepare_bundle.py <package-version> <name.whl> <new.zip>`. The script pins URL, length and SHA-256 in its catalog and rejects altered wheels. The release ZIPs were constructed with CPython 3.12.16 / zlib 1.3.2; use the checked-in ZIPs if an exact SHA is necessary on another compressor. With the three wheels saved as `<package-version>.whl` beside the scripts, run `python -m unittest -q test_prepare_bundle`.

Related: [L7 residual-rate evaluation](https://github.com/Unjuno/residual-free-loop-transformer/tree/5a7a9ed0504f0b527218ebbbfafb76eb8935262a/results/l7_residual_controls_20261212) ran two real CPU jobs. Its results do not depend on these three new packages.
