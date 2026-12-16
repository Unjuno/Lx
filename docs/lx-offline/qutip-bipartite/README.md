# LX offline bipartite quantum information

Send a UTF-8 JSON file named `model.json` to a caller that has installed this offline
profile. The fixed adapter reads `/work/model.json`; the user does not provide Python or
formulas. **Status: sources and host/preflight checks only. No bipartite WASI guest has
started, and no ChatGPT Sites deployment was changed.**

## Model and result

Required fields: `"format":"lx-qutip-bipartite-v1"`, `"dims":[dA,dB]`, and
`"density":[[…],…]`. The data contract accepts 2×2, 2×3 and 3×2 factorizations. Use the
computational basis ordered `i_A × dB + i_B`. Matrix shape is `(dA*dB)²`;
real entries are JSON numbers, complex entries are `[real, imaginary]`. The
4,096-byte input must be Hermitian within 1e−12, trace one and positive
semidefinite within the 1e−10 input tolerances. There is no state repair.

A 4×4 saved density snapshot from a known two-qubit model can be supplied as
`density` with `dims: [2,2]` if its matrix uses the same subsystem ordering.
The dimension alone does not establish the physical tensor factorization.

The result includes both reduced density matrices, the sorted spectra of the input
and its B-partial-transpose, traces checked on all four matrices, purity,
von Neumann entropies and mutual information (base 2), negativity and logarithmic
negativity, and concurrence for two qubits only. For other supported factorings,
concurrence is `null`, not zero. The declared state dimensions and SHA-256 of the
exact model bytes travel with the result. The adapter rounds for JSON transport
without projecting eigenvalues or renormalizing. QuTiP's original entropy routine
retains its own handling of near-zero eigenvalues.

Relevant original QuTiP APIs: `Qobj.ptrace`, `Qobj.purity`,
`partial_transpose(..., method="dense")`, `negativity(..., method="eigenvalues")`,
`concurrence`, `entropy_vn`, and `entropy_mutual`. The default square-root-matrix
method of negativity, sparse paths, larger factorizations, and the rest of the
public QuTiP API are not covered here.

## Reproducible sources and verification

The [open-system](../qutip-open-system/) binary/archive and
[data-model](../qutip-user-model/) receipts are pinned unchanged. The overlay adds
only the exact original `qutip/partial_transpose.py` and `qutip/entropy.py` from
[QuTiP 5.2.0](https://github.com/qutip/qutip/tree/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077)
and two public imports in `qutip/__init__.py`. All other existing archive members are byte-identical. No native relink or added runtime capabilities. The existing NumPy 2.5.4 and SciPy 1.18.1 remain pinned.
The overlay expects the retained, exact base runtime; a cold native rebuild from
a public release alone is not demonstrated here.

1. `python -m unittest -v test_bipartite` verifies validation without QuTiP, and
   `python verify.py oracle` verifies each input with explicit tensor contractions,
   expected spectra (checked via trace powers), analytic diagnostics and direct purity.
2. Place the two immutable original source files (basenames documented in `overlay.py`)
   in one temporary directory. Build the source overlay on the already verified
   mesolve candidate; the last destination must not exist:
   `python overlay.py MESOLVE_CANDIDATE ORIGINAL_SOURCES MESOLVE_TERMINAL MODEL_TERMINAL OUT`.
3. Admit the input, exact archive and loader with
   `node run_once.mjs LOADER_DIR ODE_DONOR_WASM OUT . FRESH_JOURNAL --inspect`.
   The journal must be an existing empty directory and the test requires an explicit
   `--fresh-guest` instead of `--inspect`. Do not repeat a started or terminal journal.
4. `python verify.py recover FRESH_JOURNAL` independently verifies the retained
   result files, their byte hashes and receipt without importing QuTiP or rerunning
   a guest. Guest writes are not allowed; the trusted host stores output.

## Evidence at this checkpoint

Host input tests: 4/4. The independent analytic reference matches explicit partial
traces and spectral moments through order n to 2.23e−16 on Bell, Bell plus white
noise, classically correlated separable and qubit–qutrit inputs. This checks the
fixtures, not QuTiP execution. The previously linked WASM and its import/export
boundary are unchanged, the new ZIP is pinned by the overlay receipt, and all five
JSON inputs and the launch code passed admission without instantiating the guest.
