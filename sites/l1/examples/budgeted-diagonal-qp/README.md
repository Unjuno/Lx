# Exact budgeted diagonal quadratic allocation

This **illustrative** workflow is a continuous allocation of a fixed
instrument-calibration budget across four capped channels. It adds a
single equality and multiple simultaneously active bounds, beyond the
existing fixed two-variable LP and QP examples. It does not present new
coverage of the old CVXPY/OSQP/HiGHS calls.

The [locked Linux canaries][old] exercised CVXPY 1.6.5 with OSQP 1.0.4,
highspy 1.10.0, and SciPy `linprog`. Their existing fixed numerical
answers are already covered by [the two-variable adaptation][existing].
The legacy CVXPY/OSQP/HiGHS wheels in [the crosswalk][crosswalk] are
CPython 3.12 manylinux/x86-64 wheels, not usable WASI dependencies. This
fixture uses only standard-library rational arithmetic: no native
package loading, Linux backend, arbitrary constraint/MILP support,
or claim about compatibility with those solvers. A normal Linux host
can run its tests, but the calculation itself does not need one.

## Fixed inputs and independent exact answer

Minimize `f(x) = 1/2 Σᵢ wᵢ(xᵢ − tᵢ)²` subject to
`0 ≤ xᵢ ≤ uᵢ` and `Σᵢ xᵢ = b`.

- Targets `t=(4,-1,2,1)`, weights `w=(1,2,4,8)`,
  caps `u=(1,5,3,3)`, budget `b=29/8`.
- Unique optimum `x=(1,0,7/4,7/8)`; objective `91/16`.
  Non-negativity, upper bounds and budget all have exact zero violation.
- Equality multiplier `λ=1`, nonnegative lower multipliers
  `μ=(0,3,0,0)` and upper multipliers `ν=(2,0,0,0)).
  At the optimum `w*(x-t)=(-3,2,-1,-1)`, so
  `w*(x-t)+λ-μ+ν = 0`. All `μᵢxᵢ=νᵢ(uᵢ-xᵢ)=0`.
  Positive weights make this exact KKT certificate sufficient for
  the unique global minimum. Multipliers can be nonunique on an
  all-saturated face.

The solver clips `tᵢ−λ/wᵢ` to its box, evaluates the total at at
most 16 sorted breakpoints, then interpolates the correct interval
with fractions rather than bisecting a tolerance. An independent
test oracle enumerates every low/free/high face for small problems
and solves only the equality on each face. It checks the exact
solution and objective on 100 reproducible problems including
coincident breakpoints, endpoints, zero-width bounds, and infeasible
budgets. A separately checked certificate rejects altered feasible
but nonoptimal results, even when the supplied objective is correct.

Scope: 1–8 coordinates, bounded integer targets ±1,000, integer
weights 1–128 and caps 0–1,000; exact integer or rational budget,
absolute value ≤10,000 and denominator ≤1,024. Out-of-box budgets
are infeasible; invalid inputs are refused. This is one continuous
budget constraint, not arbitrary sparse or dense QP.

## Offline verification

```sh
python3 -B -m unittest -v test_budgeted_qp
python3 -B wasi_budgeted_qp.py
```

Host: 5/5 tests passed. One actual archived local CPython 3.15.2/WASI
job with no optional ZIP emitted the same 177 bytes with SHA-256
`5ccc85629f2cd7e6abccadbdeb94691938932358f392aa865132ed4027bc4ddb`.
Fuel **41,167,101** under a 160 million test cap, exit 0, empty stderr.
Source SHA-256
`7c6a61fc2d98241e944c73ab6184d3dd14b91adf4f98ac4e16239a9a21823c96`.

Optional one-guest replay against the reviewed archived runtime
directory containing the loader, its shim and the pinned gzip assets:

```sh
timeout 20s node verify_budget_qp_local.mjs LEGACY_RUNTIME_DIR
```

The replay checks exact runtime and source bytes, supplies only unused
placeholder plotting assets for this non-plot fixture, and verifies
complete stdout. The result is not a check of the current Sites build
or of hosted fuel. No Sites calls, deploy or external jobs are part of
this evidence.

[old]: https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L13-L14
[existing]: https://github.com/Unjuno/Lx/blob/264763f/sites/l1/examples/wasi_constrained_2d.py
[crosswalk]: https://github.com/Unjuno/Lx/blob/264763f/docs/lx-compatibility.json
