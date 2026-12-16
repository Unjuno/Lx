# Weighted LightGBM model portability in fresh LX guests

The original successful weighted regression run preserved only model SHA-256 `80e8b8a332b63838d00c69a5c5377d738538e8cb3039fda0e8dc8391c85d6a19` in terminal `6de42ca1862ded37ac54361b5077ab01ca3c3eec48343b8d0f8718ae9b049174` (SHA-256). It did not save model bytes. The separate, explicitly authorized artifact-producing job reproduced that exact digest; this was not a replay of an unresolved job or recovery of the first guest's transient memory.

| Distinct offline guest | START commit | Exact terminal SHA-256 | Fuel |
|---|---|---|---:|
| Artifact fit: one genuine train | `47aadb9b1f27a74c9c94d196f9025dcb55d0770c` | `53be0bd3c6d214b5f085baf3e9a54586ca56bcead14c706892b9a09898e27757` | 42,595,252 / 100M |
| Fresh model-only reload: zero training | `c3e76a6ec692978cb6d32a24447dfac009154793` | `621def940a0a9ce0c7a42b31474de9eb244dd5ae27de10b9a4112fa0112abbcb` | 46,551,832 / 80M |

Both exited normally with no stderr or trap; exact original native START checkpoints are included. The 493 regenerated model bytes passed the digest and exact historical metrics check before exclusive private 0600 save, then were rehashed for zero-instance reload admission. Reload used only `model_from_string`, prediction, and feature importance. A separate host verifier matched the original numerical scores near [2.5,2.5,9,9], exact leaves [0,0,1,1] and native gain 135.1999969482422 (independent Fraction oracle 676/5), with exact equality to the original receipt for all three metrics.

Both jobs reused the exact weighting-enabled metered WASM `fa52bd3de11ec783ebf6eee4acc6e35ec591de1e726954588640a19de72796d2`, 42 WASI Preview 1 imports and 96 MiB ceiling. No binary or model bytes are included. The fit receipt removes compressed model text and adds redaction metadata; its exact original digest is retained. The exact reload receipt needs no redaction. This is an offline fixed synthetic regression portability proof, not hosted support or arbitrary model portability.

The pinned runner supports zero-instance admission for each respective phase. The fit/reload command requires a separately authorized durable START and one exact execution. The verifier uses the original terminal and private artifact; with phase `fit` it exclusively creates the model file after checking its digest, and with phase `reload` it verifies authenticated model bytes without training. Never replay an uncertain guest.
