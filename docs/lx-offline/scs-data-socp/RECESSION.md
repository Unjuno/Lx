Same proven SCS direct solver, strictly bounded input/CSR and authenticated finite fd0. Only double-checked `SCS_UNBOUNDED=-1` emits a separate recession ray envelope (not a primal optimizer, objective, or Farkas dual). Prior solved and infeasible statuses retain their exact dispatch. Inaccurate/unknown are not accepted. This is source-and-host only; no C compile or guest.

Practical use: detect a missing upper bound on an optimized capacity rather than report numerical failure or infeasibility. The fixture maximizes t subject to a=3,b=4 and (t,a,b) in SOC. `c=(-1,0,0)` under SCS minimization. Exact feasible anchor x=(5,3,4), s=(0,0,5,3,4) satisfies all original equations and exact product cones. Ray d=(1,0,0), s_d=(0,0,1,0,0) gives A*d+s_d=0, s_d in K and c^T*d=-1. Thus for every gamma≥0, anchor+gamma*ray is feasible and objective -5-gamma tends to negative infinity. A recession ray without a feasible anchor alone is not accepted as primal unbounded. Independent check computes row equations and ray cone plus normalized negative descent; exact anchor strict, solver ray numerically checked within tolerance. The independently verified runtime result is recorded below.

Existing 448B authenticated stdin contract and existing seven imports/96MiB/650M/20s/2KB output budgets remain requirements; no new capability. Link only wrapper in a fresh isolated build against exact `d299ebac...` original library and revalidate static admission. No hosted changes.

```text
C/oracle/JSON/frame 53d62cefda9848f38f0c35c3ddf41498816ad2e98825abf217f709cf21753f8a 646111cb5d53bf2eb1c28436cf1fb4dc812f90b6d0ef82cb7aeb171685bb234c 258d046cce0ffab0f7d84b51e87cc01b4f66628e5dcb25e6266b6047b872a27a 7d168286b7c747fef8d26c0f95042192263bd9c3b4656d6254e216616e363faf
test_anchor_and_ray_needed (__main__.Tests.test_anchor_and_ray_needed) ... ok
test_exact (__main__.Tests.test_exact) ... ok
test_prior_unchanged (__main__.Tests.test_prior_unchanged) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.003s

OK

```

## Observed offline WASI result

A first isolated attempt stopped before compilation and remains recorded. The separately admitted second build retained the exact seven-import authenticated-input limits. One 124-byte guest ran in 221.706 ms, exited 0 and emitted no stderr. It returned only the recession direction, not an optimizer or numerical objective. The independent feasible anchor and the emitted direction demonstrate unboundedness to the stated tolerance: descent −0.99999999999999989, cone residual zero, row residual at most 1.680e−11. See the [START](recession-guest-01-start.json), [terminal](recession-guest-01-terminal.json), and [stdout](recession-guest-01-stdout.json). Scoped fixed fixture only; no Sites changes or replay.
