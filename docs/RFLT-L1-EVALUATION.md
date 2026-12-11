# L1 v67 acceptance: a real public RFLT workload

Scope: can Dot submit and retrieve useful research calculations through one existing owner-only L1 Site? This acceptance run does not use unpublished JRGO, train a model, test capacity, or benchmark provider throughput.

## Reproduce

1. Pin the public upstream study to `f1c844d0b645c437286819af359c9e96b66caf98`. Results and executable sources are in the [RFLT evaluation report](https://github.com/Unjuno/residual-free-loop-transformer/blob/92c36d39536624416b0d5cd44b7fad21f632d7df/results/l1_cpu_evaluation_20261211/REPORT_JA.md).
2. Compare the deployed L1 capability manifest with the build below. Feed each checked-in Python source, unmodified UTF-8, to the existing `runner_submit_site_wasi` operation. Keep the request ID; call `runner_request_receipt` if the receipt is lost, not submit again.
3. Retrieve the retained result with `runner_result`; verify exit, source SHA-256, runtime build and numerical assertions before treating the evaluation as complete. No second Site is required for these jobs.

| Workload | Observable acceptance result | Source SHA-256 | Measured fuel |
|---|---|---|---:|
| Exact public linear-DAG math, changed only import/I/O plus independent controls | 240 cases; exact k=8 max relative error 8.535776135569557e-16; recurrence and finite-difference checks passed | `7ee68f5839ec6929acf8c426faef2681d76d62d4d58f186019a939b2ad36d31c` | 125577564 |
| Expanded frozen residual-cap diagnostic | 891 cases; 44 negative local dots in the prederived ε-clamped region, 0 outside, reproduced parameter-space sign flip | `a94b3bb887c1601db10a6cc244ec5d1a80dd1e1577f975484fcdce912eeb036a` | 103097609 |

Both jobs exited 0 on CPython 3.15.2 / NumPy 2.5.4, build `56dbb5ff8acfe7c9e526a461d56724b2680896101dc4107aa3e644316583c19b`. Limit per guest: 650M fuel, 96 MiB linear memory. Measured Site start→finish intervals (1.910 s and 0.736 s) are single observations, not CPU timing or independent-worker capacity.

## Gate for this research

- Supported now: standalone NumPy numerical audits; result and traceback retrieval by MCP; dependency bundles only for compatible pure-Python additions.
- Not demonstrated: unmodified Torch/autograd training. The workload observed that `torch` was not importable on this build. The public training entry point imports `torch`, `torch.nn` and autograd-dependent code. No claim of speedups, long training, or downloadable private checkpoints.
- Do not multiply Sites to solve a dependency or per-job fuel limit. Consider a second authorized Site only if real compatible independent jobs demonstrably wait on L1 admission and the second Site's throughput and shared usage constraints have been verified. This pair used only L1.

[Restore the existing L1 v67 code and build](../recovery/restore-v67.sh). Hosted restore and private data transfer remain separate.
