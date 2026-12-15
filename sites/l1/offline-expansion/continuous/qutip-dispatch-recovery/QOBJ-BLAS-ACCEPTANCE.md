# Proposed public Qobj BLAS acceptance case (not run)

Use only after real QuTiP startup and original SciPy BLAS provider linking are available on the pinned offline WASI profile. This is a test specification and analytic oracle, not a result or solver-parity claim.

1. Construct a NumPy `complex128` C-contiguous matrix `[[1+2j, 3-4j], [5+6j, 7-8j]]`. Create a genuine `qutip.core.data.Dense` from it and verify its `.fortran` flag is false. Wrap that Dense in a public `qutip.Qobj`, then verify that `op.data` is still Dense and not Fortran-order.
2. Call public `qutip.operator_to_vector(op)`. Require a genuine Qobj of type `operator-ket`, shape `(4, 1)`, with exact column values `[1+2j, 5+6j, 3-4j, 7-8j]`. The unequal complex entries detect accidental row-major flattening, conjugation and transposition.
3. In the same guest, call public `qutip.vector_to_operator` on that result and require the original matrix and dimensions, provided both public functions are in the admitted startup scope. Report results separately from import/admission and pin all run inputs.

Why C order matters: the [original column-stack implementation](https://github.com/qutip/qutip/blob/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077/qutip/core/data/reshape.pyx#L84-L104) has a Fortran-order fast path that avoids the intended BLAS call. The [public Qobj route](https://github.com/qutip/qutip/blob/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077/qutip/core/superoperator.py#L207-L273) uses the column-stack dispatcher on `op.data`; an ndarray-only result does not demonstrate that route. Do not run this fixture against a partial, unlinked candidate.
