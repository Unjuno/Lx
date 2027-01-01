# JAX / XLA WASIp1 static reference source checkpoint

These are inert source patches and staging helpers for a proposed, default-off, single-device static StableHLO route. They preserve public-source work, not a built interpreter, working CPython extension, linker result, scientific test, or production deployment. No workflow is installed or triggered by these files. The real aggregate C++/Bazel build, complete native import closure, strict link, CPython 3.15 startup, runtime resources and original workload remain unverified.

## Upstream source identity

The patches target the public upstream revisions below, with original source notices and patch context retained:

The JAX/XLA/StableHLO upstream portions are under Apache License 2.0; an exact common license copy is included in `LICENSE-APACHE-2.0.txt`. These patch files identify the modifications and retain applicable original source notices. The pinned upstream roots have no separate NOTICE file.

- JAX: https://github.com/jax-ml/jax/tree/c8032a9904eeb2410995425f817929f507fe22d5
- XLA: https://github.com/openxla/xla/tree/df971129bd82e381954da0185b534220e21798a4
- StableHLO: https://github.com/openxla/stablehlo/tree/cc46e08f6b07efbffb7ee8a493725db86741279e
- CPython 3.15 source: https://github.com/python/cpython/tree/5e58eaad7c58df58dfa8ea549c87996e01dd1077
- WASI SDK 34 source: https://github.com/WebAssembly/wasi-sdk/tree/5a0bf653a1a06e1c18867567c5937006d3394a69
- Bazel 7.4.1 is a host analysis/build tool only, not target Python.

## Exact application order (not an execution instruction)

In independently verified fresh upstream working trees, the JAX layers are `01-jax-overlay-v2.patch` then `05-jax-import-root-v4.patch`. The XLA layers are `02-xla-overlay-v2.patch`, `03-xla-native-wire-v3.patch`, `04-xla-provider-ordinal-v3_1.patch`, `06-xla-import-root-v4.patch`, then the separate synthetic smoke-test layer `07-xla-aggregate-smoke.patch`. The XLA overlays include their version-matched nested StableHLO patches; do not apply a second independent copy or drop XLA's pre-existing stock patch order. Rejoin exact source before/after patch application, and stop on any mismatch.

The selected native wire uses real native MLIR/StableHLO bytecode and stock reference operations within an explicit supported single-device subset; unsupported operations remain errors. The CPython smoke layer is a constructed public test, not the original workload. The corrected staging helper and toolchain configuration are source-only candidates: prerequisites include actual pinned SDK, target ABI, standard exception handling, generated CPython material, exact public source/tools and owned bounded host execution. Do not supply invented proof flags or treat host Python as target Python. The separate stock Bazel helper checkpoint in the sibling directory is also source only.

## Exact content inventory

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `01-jax-overlay-v2.patch` | 14054 | `aea2827be42b1b45448566cc58a0f07ef73b3a2479618d8e29790ba52366fbca` |
| `02-xla-overlay-v2.patch` | 96127 | `9674fcb6c939f5e81c9506987fcefa72d14e875259b1f14c793e25348581688b` |
| `03-xla-native-wire-v3.patch` | 53281 | `9b63bea9a0cfa75e6b88bf9dc303718d899f0b8650f93235e2caf063e0e9d119` |
| `04-xla-provider-ordinal-v3_1.patch` | 1149 | `8032f10735fe85cbf2f87853f8b70bf2b2c9d3ef8afa0f934385af8fc07960c6` |
| `05-jax-import-root-v4.patch` | 9564 | `dd75348f715e7791f63d168b25668d8f33acb22149369649a4d5ac0e30b1d00d` |
| `06-xla-import-root-v4.patch` | 5970 | `485e6d1e46d7c1d89b6556121521f1687cbfd2d27aeea081b33137be045269ca` |
| `07-xla-aggregate-smoke.patch` | 14642 | `5dc2cc6411a4182ce453839d582edcb0488e84499cea57b3b774475b258cc648` |
| `cc_toolchain_config.bzl` | 8671 | `9e2a91a190c6105ef027598962fa066fe4dfe901bc7ffb4391bf3a77e39dee8e` |
| `stage-public-inputs.py` | 15706 | `f35cef91b96ffc9611afb4aa7f6e0904d20c211665aa128bdd666473aed47ab6` |

The aggregate actual build and end-to-end execution are held pending independent evidence. This checkpoint intentionally contains no owner-private job records, fixtures, logs, runtime or binary artifacts.
