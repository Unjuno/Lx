# Damped qubit with prescribed phase increments

This fixed **offline** density-matrix experiment complements the
[closed-state example](../../../examples/wasi_qubit_fixed.py). It uses the
unmodified QuTiP 5.2.0
[PreSetWiener.dW](https://github.com/qutip/qutip/blob/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077/qutip/solver/sode/_noise.py)
and [Verner 7 tableau](https://github.com/qutip/qutip/blob/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077/qutip/solver/integrator/verner7efficient.py)
under an isolated `lx_qt` namespace. The three Git blobs, including the
[BSD license](https://github.com/qutip/qutip/blob/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077/LICENSE.txt),
are checked before building the read-only ZIP. One empty package marker
is added. No wheel, top-level import, compiled integrator, Qobj, sesolve,
mesolve, random trajectory ensemble or hosted result is claimed.

## Independent reference

Use dimensionless time with ℏ = 1, initial |+⟩, four intervals of length
1/4, and prescribed increments [1/4, −1/4, 1/2, 0]. The increments are
**fixed data**, not a Brownian sampling claim. The Hamiltonian in each
interval is diag(0, π ΔW/Δt). The jump |0⟩⟨1| has rate ln 4. The LX driver
uses the actual ten-stage coefficients for 12 fixed steps per interval,
evolving the full complex 2 × 2 matrix by commutator plus dissipator.
It also checks that requesting the next increment raises ValueError.

Independently, let s = 4^(−t) and θ = π ΣΔW. The expected excited population
is s/2, coherence ρ₀₁ = √s exp(iθ)/2, and purity is 1 − s(1 − s)/2.
At t = 1 this gives diagonals (7/8, 1/8), off-diagonals (+i/4, −i/4) and
purity 29/32. Compare all 36 real/imaginary and purity values at four
endpoints within absolute 1e−10. Host NumPy 2.3.5 max error: 1.01e−13.

**Observed:** one archived WASI CPython 3.15.2 invocation, NumPy 2.5.4,
exit 0, no stderr, normal observed stop. 104,093,819 fuel in 1,223 ms,
excluding compilation. All 36 components agreed within 1.01e−13.
Both host and guest outputs were 749 bytes with SHA-256
`909c0f4ee77164ea4a6f15ec80fe743beca7fc97e217423b4c6a528a0f9f0a3d`.
Run `python3 -BI verify.py` to check the archived hashes, recompute the
analytic comparison and reject 40 mutations without invoking a guest.

## Reproduction

Use an LF-preserving checkout of QuTiP commit
`d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077`. Run from this directory.
The two upstream files, their license, the archive runtime and large
binaries are not redistributed here.

```sh
mkdir "$JOURNAL"
python3 -BI build_slice.py "$QUTIP_CHECKOUT" "$JOURNAL/project.zip"
# Host only, requires NumPy.
python3 -BI damped.py "$JOURNAL/project.zip" | python3 -BI oracle.py
# Explicit new invocation only. Node 24 and the exact sparse pair are required.
node run_once.mjs "$ARCHIVED_WASI_RUNTIME" "$ARCHIVED_SPARSE_PROFILE" "$JOURNAL"
```

The 18,432-byte project ZIP has SHA-256
`582ca11a08285f4966bbc64901854691f62b7305fb1c90b8bb5f492e099c81f8`.
The runner pins the archived profile and source, and refuses a journal
containing an attempt or terminal. Never replay or replace the journal
if an invocation's stop is unknown. Limits: 96 MiB linear memory, 350M
fuel, 4,000/2,000 bytes stdout/stderr, not measured peaks or hosted limits.
