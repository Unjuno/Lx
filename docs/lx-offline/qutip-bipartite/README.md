# LX offline bipartite quantum information

Send a UTF-8 JSON file named `model.json` to a caller that has installed this offline
profile. The fixed adapter reads `/work/model.json`; the user does not provide Python or
formulas. This profile was tested on the LX-compatible local WASI runtime, **not**
deployed to ChatGPT Sites.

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

## Measured offline result

One guest executed all five pinned JSON cases in **4.087 seconds**, exit 0, using
**488,985,426 of 650,000,000** metered fuel with the unchanged **96 MiB** memory cap.
It returned 2,673 stdout bytes; the existing optional Matplotlib warning is the
only stderr output. The cap is not a measured RSS value. The invalid trace-one,
Hermitian but non-positive state was refused. There was no repeat execution.

| Input | Negativity | Concurrence | Mutual information (bits) |
| --- | ---: | ---: | ---: |
| Bell pair with relative phase | 0.5 | 1 | 2 |
| Bell plus 40% white noise | 0.2 | 0.4 | 0.643220350553 |
| Asymmetric classically correlated mixture | 0 | 0 | 0.483766944201 |
| Entangled qubit–qutrit | 0.4 | not defined | 1.44385618977 |

The independent host tensor contractions and analytic spectra agreed with all four
recovered reduced-state pairs and both spectra to serialized precision (zero
measured element difference). The largest diagnostic error was 4.725e−12; the
recovered marginal traces and Hermiticity agreed exactly at serialized precision.
The asymmetric separable input demonstrates that correlations measured by mutual
information need not imply entanglement. The 3×2 ordering is admitted by the model
contract but was not independently exercised in this guest.

See [guest-attempt.json](guest-attempt.json), [guest-terminal.json](guest-terminal.json)
and [recovery.json](recovery.json). The latter is produced by a fresh process with
no QuTiP import or guest execution and checks exact result SHA-256 identities.
