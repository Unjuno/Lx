# LX offline unified QuTiP profile

Use a single UTF-8 JSON model and one trusted entrypoint. The model's format selects either [quantum dynamics](../qutip-user-model/) (open or closed evolution, named observables and selected density states) or [bipartite analysis](../qutip-bipartite/) (reduced states and entanglement diagnostics). User input is never executed as Python.

- `python prepare.py model.json` returns the fixed Python code and the read-only workspace input in a runner request envelope. This step does not execute, upload or deploy. The adapter sources bundled here are checked against the previously verified byte identities.
- Invoke only on the pinned QuTiP 5.2.0 WASI pair defined in the receipt: native WASM `4e94f643108ba34ce178f537d92e162ce48127c73aeeed778060d236cffd33d8`, additive ZIP `015998040bc0fa04e259d960812dc31cb192aeaf7fdc8a71985e36038220dabf`. See the bipartite profile for reconstructing the additive ZIP from the retained base. Cold native rebuild from published binaries alone is not proven.
- Persist exact result bytes with the original model and trusted SHA-256. Then `python recover.py MODEL RESULT SHA256` validates identity and format without recalculation. This validates integrity, not the physics of an arbitrary result.
- `python recover.py suite .` checks the four recorded results here against the independently verified prior exports and both run receipts, without running a solver.
- To verify the pairing without launching a guest: `node run_once.mjs LOADER_DIR ODE_DONOR_WASM CANDIDATE_DIR . EMPTY_JOURNAL --inspect`. `--fresh-guest` requires a fresh journal and explicit authorization; never replay an uncertain start.

## Measured result and limits

One guest using the fixed entry ran four synthetic inputs: dissipative qubit, driven closed qutrit, Bell pair and classically correlated mixture. Exit 0, 4.249 seconds, 490,864,532 of 650,000,000 fuel, 96 MiB memory cap (not peak measurement), 3,210 stdout bytes. All four retained results are byte-identical to the earlier independently checked exports. The recovery process made zero guest calls.

User model caps: dynamics 8,192 bytes, 2–4 levels; bipartite 4,096 bytes, admitted 2×2, 2×3 and 3×2 with no separate 3×2 dynamic evidence. Results cap 3,900 bytes per job and existing 4,000-byte stdout buffer per guest; the example batch fits but arbitrary batching is not supported. Trusted code cap 16,384 bytes (15,896 for the four-case proof). No external network, writable guest mount, blanket QuTiP compatibility or ChatGPT Sites deployment.
