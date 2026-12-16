# LX offline QuTiP data-model profile

Submit a UTF-8 JSON file named `model.json`. The fixed adapter, not the model author, runs
`entry()` with the existing read-only `/work/model.json` mount. No Python code,
formula strings, downloads, writable mounts, or shell access are accepted from the model.
The output is ordinary JSON. Keep it with the original model file; the output records the
SHA-256 of the exact input bytes.

This is a **local offline WASI** result, not an assertion that the new profile is live on
ChatGPT Sites. It reuses the already tested QuTiP 5.2.0 and SciPy ZVODE binary/archive.
No build, relink, new imports, or increased resource caps are needed.
The reviewed base is PR #28 (merge `c838e1f73c888910bb0524a91736d588e1358805`),
with QuTiP upstream `d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077`, SciPy 1.18.1
and NumPy 2.5.4. Immutable WASM, ZIP and loader identities are in [guest-terminal.json](guest-terminal.json).

## The model

See [open dissipative qubit](model-open.json) and [closed driven qutrit](model-closed.json).
Use `"format":"lx-qutip-model-v1"`. The required fields are:

- `times`: 2–12 strictly increasing output times in [0,16], with the initial state at
  the first time. Units are consistent with `ℏ=1`.
- `initial`: exactly one of `{"ket":[…]}` or `{"density":[[…],…]}`. Dimension 2–4.
  The ket must have norm one; the density must be Hermitian, trace one and positive
  semidefinite within the input tolerances. States are not renormalized by the adapter.
- `hamiltonian`: a square Hermitian matrix in inverse time units.
- `observables`: 1–5 named square Hermitian matrices. Names are 1–32 ASCII
  alphanumeric characters, underscore or hyphen, starting with a letter.
- `density_at`: nonempty ascending list of zero-based indices into `times`. Observables
  are returned at every time; density matrices are returned only at selected times. A
  budget of at most 50 density elements and a combined result-size check apply.

A real scalar is a JSON number; a complex entry is exactly `[real, imag]`. Matrix
entry magnitude is at most 4. Optional `drives` contains up to three terms of
`{"matrix":M,"times":[…],"values":[…]}`; each uses the original QuTiP sampled
coefficient (`order=1`), with 2–16 knots covering the solve interval and real
samples in [-4,4]. Each term adds `coefficient(t) × matrix` to the Hamiltonian.
Optional `collapse` contains up to three time-independent collapse matrices.
Pass operators in inverse square-root time units (e.g. `√γ × |0〉〈1|`), not separate
rates. Collapse matrices need not be Hermitian. A ket without collapse uses `sesolve`;
all other accepted cases use `mesolve`. The model file cap is 8,192 bytes.

## Returned JSON

`lx-qutip-result-v1` records the solver, backend, times and named observable histories,
`density` entries `[time_index, matrix]` (all complex entries encoded as pairs),
and trace error, Hermiticity error and minimum eigenvalue checked at all output times.
Results have 12 significant digits for transport, no clipping or density renormalization.
Output is checked against a 3,900-byte profile cap (4,000-byte existing output buffer).
Invalid data fails before the scientific work or returns a short, nonzero error result;
a difficult accepted problem can still fail at the solver or runtime cap. This profile
does not provide a writable filesystem, resumable solver steps, stochastic solvers,
arbitrary symbolic coefficients, or all QuTiP APIs. Result retention belongs to the
caller: the guest has no persistent writes.

## Reproduction and recovery

`python -m unittest -v test_model` tests model validation without importing QuTiP.
`python verify_recovery.py oracle` compares an independent lab-frame Lindblad
RK4 integrator to closed forms. To prepare a declared fixture run, invoke:

```sh
node run_once.mjs LOADER_DIR PUBLIC_ODE_DONOR_WASM MESOLVE_CANDIDATE_DIR . FRESH_JOURNAL --inspect
```

See the [open-system profile](../qutip-open-system/) for the pinned candidate inputs
and the one-run evidence workflow. Only an explicit run may switch to
`--fresh-guest`; do not replay a journal with a start or terminal receipt.
The trusted wrapper runs both example files with one guest, then retains each
verified JSON line in a separate file with SHA-256 receipts. A fresh process without
QuTiP or WASI independently reads those files:

```sh
python verify_recovery.py recover FRESH_JOURNAL
```

## Observed result

One guest, 3.812 s wall time, exit 0, 487,984,717/650,000,000 metered fuel, 96 MiB memory
cap and 1,993 bytes of stdout. The only stderr output is the existing optional Matplotlib
warning; this profile has no plots. The receipt records a cap, not measured peak memory.

| Data-only input | Genuine solver | Max observable error | Max stored density error | Result bytes |
| --- | --- | ---: | ---: | ---: |
| Sampled-drive, damping and dephasing qubit | `mesolve` | 2.681e−9 | 1.349e−9 | 975 |
| Sampled-drive, closed qutrit | `sesolve` | 6.996e−8 | 4.104e−8 | 1,018 |

Each output includes four named histories at five times and three selected density matrices.
Both recovered histories passed the independent trace and Hermiticity checks and density
positivity to the 2e−8 tolerance. The qutrit trace drift was 1.326e−8 without normalization;
its −1.388e−17 minimum eigenvalue is at roundoff scale. The independently implemented RK4
and closed forms agreed within 7.68e−13 before the guest. An altered export was rejected
on SHA-256 mismatch. See [recovery.json](recovery.json) and the guest receipts; all
inputs and results here are synthetic. No additional guest was started for recovery.

