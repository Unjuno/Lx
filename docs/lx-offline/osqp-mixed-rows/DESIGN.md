# Minimum mixed-row sparse QP extension

Goal: couple production allocations with a total equality, a ratio/cap row, and a demand-floor row; use the exact genuine OSQP archive and verified tridiagonal SPD check. This design is not built or executed.

- Keep n≤8, strict diagonal dominance of P and bounded integer coefficients within ±256. Keep finite strict boxes. Replace the specialized budget row by m=1…8 finite rows `l_A≤A x≤u_A`. Each row has at least one nonzero; total ≤24 entries; coordinates strictly ascending and unique inside each row. Equal endpoints represent equality. Distinguish malformed/unsupported models from solver status; infeasibility/unbounded statuses remain unsupported for this acceptance and may not emit a fake result. Bounds and row count are checked separately from nnz.
- Wire candidate: 8-byte new magic; three uint32 counts (n,m,nnz); signed int32 diagonal n / signed off-diagonal n−1 / q n / lower-box n / upper-box n; then signed row lower and upper m each, uint32 row pointers m+1, uint32 column indices nnz, and signed int32 values nnz. Maximum `20+4*(5*8-1+2*8+9+2*24)=468 bytes`. Validate all words, canonical uniqueness and exact EOF before genuine OSQP; host authenticates canonical JSON and wire independently. Standalone guest builds deterministic sorted CSC for A with the box identity appended; no parser fallback, no extra capabilities beyond authenticated fd0.
- Host uses exact rational per-row evaluation and Aᵀy independently of guest CSC generation. Signed support contribution uses hi for y≥0 and lo otherwise; equality uses its common endpoint. QP objective derivative, box and row feasibility, complementarity, and the dual bound use exact LDL of P with no dependence on OSQP outputs besides returned x and signed y. Same max error 1e−6, runtime memory/fuel/wall limits and 2,000-byte stream caps; only authenticated frame length increases. Separate preserved START and terminal per trial. A real unsupported-status case is a different trial, not assumed from host tests.

## New exact sparse production-style case

Use diagonal (4,5,3), signed off-diagonal (+1,−1), q=(-9,-8,3), boxes [0,4] for all, and explicit sparse rows:

1. Total: x₁+x₂+x₃ = 4.
2. Capacity balance: -4 ≤ x₁−x₃ ≤ 0, active upper.
3. Minimum demand: 3 ≤ x₂+x₃ ≤ 8, active lower.

Then x*=(1,2,1) and row multipliers (1,2,−3), box multipliers (0,0,0), give ∇f=(-3,2,4) and Aᵀy=(3,-2,-4). The primal objective is -17/2. For any feasible z, writing δ=z−x*, objective gap is δᵀPδ/2 + 2(z₃−z₁) + 3(z₂+z₃−3) ≥0. The three rows are independent and strict convexity makes the solution unique. Use three deliberately wrong outputs with upper/lower signs swapped, one removed row, and one changed coupling to guard against fake coverage. Add malformed vectors, duplicates, bad offsets, excessive counts and trailing bytes to the host/guest boundary cases.
