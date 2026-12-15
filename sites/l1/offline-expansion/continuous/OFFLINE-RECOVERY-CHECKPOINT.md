# Offline recovery checkpoint

Artifact identities below are source/input evidence, not proof of a new build. Cloud reconnects reset temporary staging. Do not infer that a previously started job did not run merely because its local journal disappeared.

## QuTiP 5.2.0 source pins

Upstream [QuTiP source](https://github.com/qutip/qutip/tree/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077/qutip/core/data), commit `d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077`. All paths below are relative to `qutip/core/data` in that tree.

| Path | Bytes | Upstream Git blob | SHA-256 |
| --- | ---: | --- | --- |
| dispatch.pyx | 19178 | 5dc2d57dcfa7bfd5553e2d936d7b8c05ad430dd8 | 1f43ff4ff3d4da36b00782e3456083b1b033c561ae4fde539617eda5930f2d18 |
| base.pxd | 449 | f34a80ff2413767677dfeca9d6a9716c8eb1b6cb | 64563f22d060420be353dccc3deaf34126b9859fce6fecfe24820feeada39541 |
| src/intdtype.h | 45 | f88c65f952abafb598fda5163940b2b318628591 | bb9476648197e284557b0bf2074b24709b67f4de4155f7a419aea859d97e55c5 |
| convert.pyx | 21843 | b34214671f860fd3fe89cddaee7f20002347df89 | 9110eb68e9df471d5893d36db7882581836f884cc70ed0981b46b106f620489a |
| __init__.pxd | 485 | 9e1a83fabac49b7f76312829d0c9999606d0b9b3 | 50ea0ecf9eb8031708b74e5d3a26902a9af4b075289f5246672681e4bf348e61 |

`dispatch` Cython imports include `base.Data` and the real C++ declarations. Runtime imports include `convert` and `qutip.settings`. The `convert` runtime separately requires genuine SciPy sparse DOK and csgraph. The prior dispatch object and journal were not recovered. This checkpoint records source recovery, not a compilation or Qobj test.

## scikit-learn 1.6.1 startup

The exact upstream source and resources were staged as a 35-entry ZIP: 144,605 bytes, SHA-256 `e7aa61942c6fef186fcd44ab16bc919eb70bb41c845b57e28139ea3889b225b6`. The manifest SHA-256 was `55149fb48d58e6abb0bb6972a40d9f53ac524c655849efc98a13abed4408443c`. This records the staged identity, not a distributed ZIP. The unchanged upstream `base.py` is included. ZIP CSS resource loading and deferring the real SciPy stats import to the call site have not been applied to that original ZIP. A former five-extension module passed loader admission, not startup; its bytes were not recovered. No scikit-learn import or guest ran in this recovery.

## HiGHS

The retained SciPy-vendored HiGHS 1.12.0 archive and 176 members and both Python-binding objects were verified. Eleven exact upstream Python files were staged separately. The previously verified SciPy profile ZIP is missing; retained simpler ZIPs omit optimize and sparse. [The MILP test](NEXT-WASI-SOLVER-AND-TRAINING-CASES.md) has not run.
