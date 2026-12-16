# Minimum sparse Hessian extension for bounded user OSQP

Design only; no compiled artifact, execution or production changes. Keep the proven diagonal profile unchanged. The smallest new surface is a separate `lx.osqp.tridiag-budget.v1` model with `p_diag` and at most 7 `p_offdiag` integers, the existing q/box/budget fields, coefficient limits ±256, and at most 8 variables. A missing off-diagonal entry is not inferred: the off-diagonal vector has exactly n−1 entries and zero explicitly denotes a missing neighboring edge. Keep existing strict box and interior budget checks. Reject general sparse coordinates, arbitrary offset bands, asymmetric representations, duplicates, non-integers and numeric values outside the existing cap.

Guest and host must both verify strict diagonal dominance, `d_i > |e_(i−1)|+|e_i|` (missing boundary neighbors are zero). That sufficient condition implies symmetric positive-definite by Gershgorin; some other positive-definite matrices are intentionally unsupported. The bound on n and |coefficients| is unchanged. No sparsity test based only on shape or solver status.

New canonical frame: eight bytes ASCII `LXOSQPT1`, little-endian uint32 n, int32 budget, then d/e/q/l/u vectors, all signed little-endian 32-bit values. Exact length is `16+4(5n−1)` bytes, 32–172 bytes. Read one authenticated frame on fd0, then exact EOF. Wire count bound is the only expanded host limit; keep Wasm/memory/fuel/wall/stdout/stderr limits and capability policy, no mounts. Use OSQP native upper-triangular CSC with at most two entries per column: `(j−1,j)=e_(j−1)` when nonzero, then `(j,j)=d_j`; encodes the full symmetric mathematical Hessian once. Keep matching library archive and link flags; no alternate solver.

## Independent certificate

For measured primal x, lambda for sum, and signed box dual y, set `v=q+lambda*ones+y`. The dual lower bound is
`-lambda*budget - Σ y_i*(upper_i if y_i>=0 else lower_i) - (1/2)*vᵀ P⁻¹ v`.
Compute the last term independently using exact rational tridiagonal LDLᵀ:
`D₀=d₀, L_i=e_(i−1)/D_(i−1), D_i=d_i−L_i²*D_(i−1)`.
Forward solve `z₀=v₀, z_i=v_i−L_i*z_(i−1)`, then `vᵀP⁻¹v=Σ z_i²/D_i`. Reject any nonpositive pivot. Independently recompute full quadratic objective, feasibility, stationarity, signed complementarity, reported objective and primal–dual bound gap at absolute 1e−6. Exact witness instead of loose can be computed for test below.

First nontrivial sparse fixture: `d=[4,5,3], e=[1,-1], q=[-7,-9,0], lower=[0,0,0], upper=[1,4,4], budget=4`. Expected primal `(1,2,1)`, signed dual `(-1,2,0,0)`, exact optimum `-23/2`. Verify independently using `P x + q + lambda*ones + y = 0`; for every feasible `z`, `f(z)-f(x)=(z−x)ᵀP(z−x)/2+2(1−z₁)≥0`, with equality only at x. The uncoupled Hessian gives different optimum and solution for this fixture, so dropping the off-diagonals should be rejected. Include separate wrong CSC (ignore coupling), wrong sign, non-dominant Hessian, extra bytes and exact-solution host tests before admitting the new binary. Require a separate build and guest allocation with immutable receipts.
