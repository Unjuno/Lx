# LX legacy operation crosswalk

This candidate ledger is separate from the immutable 114-distribution audit. The fixed four original Linux acceptance logs record 41 cases: 38 science or composed scientific workflows and three base isolation/expected-failure checks. The 38 v70 catalog entries are a **different set**, not a denominator or a replacement for the original 38.

- `legacy_execution_ledger.json`: original source and receipt paths/blob pins/line numbers, and reviewed evidence joins. Historic v70, local WASI, simulated storage and current L1 end-to-end are separate; missing joins are review tasks, not outages.
- `validate_legacy_ledger.py`: read-only schema/label verification. Optionally pass `--repo PATH` to independently resolve the original and reviewed main Git blobs locally (clone must already have the exact commits). This starts no guest, sends no requests, and never claims live hosting.
- Treat results with changed APIs, changed fixtures, or selected subsets separately. For a real Sites claim retain the exact serving and runtime pairing, one original request, observed successful terminal and independent oracle, same-job/attempt content digest from distinct reads, and no replay. Store actual user records privately.

Baseline main `30cf6fb154bb734a7587e5e155e3683c0fd720cc`; historical audit `6642c8e79d1040a3f85d75f7da77ebdff7ca397c`. At the pinned main snapshot above, the new SymPy candidate is workspace-only. In the integration batch, see [its saved terminal](../legacy-sympy-interval/wasi-terminal.json); that local WASI and simulated-retention result is not hosted Sites evidence.
