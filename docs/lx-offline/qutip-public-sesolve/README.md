# QuTiP 5.2.0: public Qobj and sesolve on offline LX

**Passed on the offline LX WASI runner.** [The legacy LX fixture](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_science_plus.py) uses a two-state Hamiltonian `0.5*sigmax()`, the initial state `basis(2,0)`, and a `sigmaz()` observable at times 0 and π. The admitted guest executed the original public `Qobj` and `sesolve` from [QuTiP 5.2.0](https://github.com/qutip/qutip/tree/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077), with the actual SciPy ZVODE Adams backend. The fixture verified both Python implementations against the upstream Git blobs and required built-in QuTiP Dense/QobjEvo and SciPy ZVODE/Cython BLAS.

| Check | Result |
|---|---|
| Complex Qobj `A.dag() @ A` | Exact `[[14, 3+i], [3−i, 10]]`, trace 24 |
| Legacy two-state `sesolve` | `[1, −0.9999999999993532]`; error 6.47×10⁻¹³ |
| Five-time Z expectation versus cosine | Max error 3.87×10⁻⁷ |
| Separate Z-Hamiltonian phase evolution, X/Y observables | Max error 1.75×10⁻⁷ |
| Phase evolution without output renormalization | Max state-norm error 7.20×10⁻⁸ |

One recorded final guest: **3.801 s, 486,322,126 of 650,000,000 fuel, exit 0**. The memory ceiling was 96 MiB, not a measured peak. The only stderr output was the optional Matplotlib warning. See the [start](receipt-attempt.json) and [terminal](receipt-pass.json) records. Verify these records without launching a guest:

```sh
python3 -B verify.py
python3 -B fixture.py --oracle-only
```

## Packaging and prior stops

The native build used 25 original QuTiP extensions and two original C++ helpers. All 27 object hashes were rechecked; 80 direct strong definitions had no conflicts with one another or with the donor. The 32-bit index-width constant is translation-unit local in the static link; its only executable source uses in this profile are reads. The validated WASM has 83 registered names and retains the same 42 WASI import signatures and 96 MiB ceiling.

Two earlier **distinct** archived guests stopped before Qobj execution. First, optional Intel MKL discovery rejected the WASI platform. The next ZIP marked optional MKL absent on WASI, and the import progressed to an optional coefficient-cache directory creation that the read-only mount refuses. The final ZIP disables that cache and coefficient JIT on WASI. It uses the identical native WASM, the existing read-only mounts, and unchanged limits. Each previous guest was terminally reconciled before a new variant. [Object and archive identities and both earlier observations](evidence.json) preserve the lineage.

This is a scoped LX scientific profile for the tested Qobj and sesolve workflows. It does not claim full QuTiP parity, plotting, arbitrary compiled coefficients, all solver backends, Linux execution inside LX, public access, or a Sites deployment. The runtime archives are not distributed in this PR.
