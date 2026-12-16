# Verified coupled tridiagonal OSQP job

This offline LX provider runs genuine OSQP 1.0.0/QDLDL on strictly diagonally dominant tridiagonal positive-definite Hessians, simple boxes and one exact budget equality. Up to eight variables with bounded integer model data. Other constraint or Hessian shapes are outside this profile; no default or Sites change.

## Rebuild and runtime evidence

- [Design and exact mathematical certificate](DESIGN.md); [pinned source/configure/link inputs](native-01-start.json); [actual native terminal](native-01-terminal.json).
- The verified SDK and original genuine solver archive are unchanged. Use the [upstream-pinned source builder](https://github.com/Unjuno/Lx/blob/c3a105e54d9c0e67cbd82ec1f1cbfb303f420420/docs/lx-offline/osqp-standalone-sparse/build_sparse.py) to recover the exact archive and headers, then link [only the tridiagonal wrapper](solve_tridiag_qp.c) with flags in native START. The resulting 76,605 B module SHA-256 is `716128ee18169a9602ff73d10a31b3b9cd4c151d6e10e4013831549ba525ba91`.
- [Authentic fixture](coupled.json), [host verification and exact 72 B wire](GUEST-PREFLIGHT.md), [one-shot bounded runner](run_tridiag_qp.py), [guest START](guest-01-start.json) and [terminal](guest-01-terminal.json), [original 218 B stdout](guest-01-stdout.json), SHA-256 `6414b60383100973a1992a45cd22e42c5d3ca44dfbf153412f2e3c1739ddcabb`.
- One real solve: 75 iterations, 286.903 ms wall, exit 0, no stderr. The observed primal was approximately `(1,2,1)` and signed constraint dual `(-1,2,0,0)`. The reported objective `-11.499999999999986` agreed with the exact primal and dual optimum `-23/2`.
- Both signed cross-terms were checked independently in the returned solution, `+1.99999999999996826` and `-1.9999999999999909`. Strict convexity and the exact KKT witness certify that dropping either coupling is not an equivalent model. The rational LDL/KKT check accepted with max absolute residual `6.3058e-13` against `1e-6`; approximate results are not presented as exactly feasible.

To inspect without launching a solver: `python3 -B test_tridiag_qp.py`. The original START and terminal files and previous diagonal and fixed profiles are not overwritten.
