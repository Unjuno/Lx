# Reversible state occupation at finite time

Compute transient populations for a small reversible physical state network, e.g. occupancy exchange between material binding sites with unequal equilibrium weights. This extends the legacy scientific dynamics objective but is not a replay of a legacy Linux fixture, heat-conduction calculation, sparse inverse, filtering, or an ODE integrator. No general matrix exponential or new native extension is required.

Input comprises an exact probability vector, positive dimensionless state masses `m`, symmetric nonnegative edge conductances `C` in reciprocal seconds (zero diagonal), and elapsed seconds. Construct the row generator `Q_ij=C_ij/m_i` off the diagonal and set `Q_ii=-sum(Q_ij)`. Detailed balance weights are `m/sum(m)`. The original `numpy.linalg.eigh` solves the symmetric transform `S=diag(sqrt(m))Q diag(1/sqrt(m))`; the eigenmodes yield transient transition probabilities, with `expm1` for short times. No arbitrary rates, asymmetric generators, arbitrary-time transitions, continuous state spaces, or arbitrary callback inputs. Bounds: 2–6 states, up to six cases, maximum outgoing rate × time 24, bounded inputs and combined output. Disconnected networks are supported but may have many stationary distributions; we report the supplied reversible one, not a claim of uniqueness.

The [independent 85-digit Decimal oracle](verify_workload.py) uses Poisson uniformization without diagonalization. It bounds omitted Poisson weight by a decreasing geometric tail (<1e-60), cross-checks the unequal two-state case with its exact exponential law, and checks row sums, detailed balance, preserved stationary mass, exact time zero and exact isolated-state transitions. `python3 -B host_check.py` passed six cases on host NumPy, max absolute error 1.555e-15, max balance error 7.402e-17, seven invalid inputs refused. The short-time transferred mass remains about 2.49999990625e-8. These are finite fixture tolerances, not accuracy guarantees for arbitrary rare events or mixing times. See [host evidence](host-reference.json).

Original `numpy.linalg.eigh` is already verified on the unchanged public v38 pair by [weighted sensor PCA](../weighted-sensor-pca/terminal.json); this new workflow's separate target proof is below. No native build or Sites change.

## Ordinary LX admission, no guest

```sh
p=docs/lx-offline/reversible-state-population
w=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$w/runtime" --profile integration
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$w/prepared" \
  --request-id public-v38-reversible-state-population-once --runtime-build "$(node "$gate" --numpy-reversible-state-population --runtime-build)"
node "$gate" --numpy-reversible-state-population "$w/runtime/ode.wasm" "$w/runtime/integration-base.zip" "$w/runtime/loader.mjs" "$w/prepared"
```

[Zero-instance admission](preflight.json) pins the unchanged v38 WASM, standard-library ZIP and loader plus the exact 6,996-byte data-only project. Runtime bounds: 96 MiB maximum linear memory; 650M fuel; 4,000/2,000 output bytes. The [host-only certifier smoke](host-project-certifier-smoke.json) used the same unchanged Decimal oracle on an authentic NumPy host result in a simulated envelope (1,775 bytes). It refused three injected changes: any flow to the isolated state, any nonzero off-diagonal entry at time zero, or a zeroed short-time transition probability. The separately executed WASI result is recorded below.

## Verified offline WASI result

Original NumPy 2.5.4 ran the pinned project in one guest on the unchanged public v38 runtime. All six cases passed the independent Decimal-85 uniformization oracle, with maximum absolute error 1.6e-15 and detailed-balance discrepancy at most 6.667e-17. Time zero preserved the initial probability vector and exact identity transition; the disconnected vertex had no cross-component flow and kept its mass. The short-time occupation transfer was 2.4999999062500022e-8 and the largest-rate case remained stochastic. Guest exit 0, empty stderr, 1.508 seconds and 181,144,485 fuel. The second same-job retrieval matched without another launch. See [START](started.json) and [terminal](terminal.json). No hosted Site was contacted.
