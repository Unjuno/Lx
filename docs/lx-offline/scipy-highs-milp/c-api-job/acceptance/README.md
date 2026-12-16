# Exact infeasibility acceptance: capacity shortfall

This separate case checks a genuinely infeasible LP received as user model data. It uses the already admitted [bounded HiGHS C API guest](../README.md); no solver source, WASM or launcher changes. This case does not simulate an unsupported solver status as a successful result.

Three plants can supply 4, 5 and 5 units across two customers who need 7 and 8 units, respectively. The six nonnegative flow variables use a complete bipartite graph (each plant can ship to either customer). The model has five nonempty rows and 12 nonzeros. Demands can each be served in isolation; they cannot both be served. No empty row or infeasible variable-bound pair is used.

## Exact certificate

Multiply the two demand lower bounds by +1 and the three plant capacity upper bounds by −1, in model row order. Every variable coefficient cancels and the weighted right-hand side is `7 + 8 − 4 − 5 − 5 = 1`. This contradicts `0 ≥ 1` for every putative feasible solution. The independent checker rederives the exact rational margin; it never trusts the solver's status code as proof.

| Fixed item | SHA-256 |
| --- | --- |
| Original JSON | `0f147f2e5d16dd49c0c5a3a437ca4570d9ed91bbb5720271692d25ed182bc243` |
| Farkas certificate | `6b9992f447f68b73623eb13baa882a666dab25a2a9538d1dfa9b3f14524f36c7` |
| Canonical stdin frame, 384 bytes | `c35ae83c7808d257cba61f220e4cbdc6ff835f129eaf1262f15f6599c76ae15a` |
| Admitted WASM | `fa1cddafa25f2c610c376f142ad50513520e096dbc80972b6a4ec51720f49d28` |

From this directory, verify without starting a guest:

```sh
node --wasm-max-mem-pages=1536 ../run_job.mjs CANDIDATE.wasm verify \
  capacity-infeasible.json capacity-infeasible.certificate.json
```

**Zero-instance tests passed:** exact inputs and contradiction margin 1; host verifier correctly refuses status 9 (unsupported), an impossible primal payload, a non-proving multiplier vector and a row-sign violation. A synthetic status 8 envelope with no certificate remains unproved. Those envelopes are checker tests, not solver results.

A separately authorized guest should run this same verified command in `run` mode with a fresh journal. Expected result is process exit 0 with one JSON record, `model_status:8`, `objective:null`, `x:null`, empty stderr and `verified.infeasible:true` in the host receipt. Exit 0 reports a successfully classified job, not a feasible LP. Ambiguous/unsupported statuses, traps, unknown outcomes, or unproved infeasibility must not be interpreted as successful classification. Never replay an unresolved journal. The exact guest run below passed; Sites were not touched.

## Actual offline result

[START](infeasible-started.json), [terminal](infeasible-terminal.json), and [stdout](infeasible-stdout.jsonl) are captured byte-for-byte. Exactly one guest ran. Genuine HiGHS reported status 8 with `objective:null` and `x:null`; the exact independent Farkas certificate established `infeasible:true`. Process exit 0 indicates successful classification. Standard error was empty, with no timeout or trap. The observed process stopped and the run was not replayed.

Time 355.531 ms including host verification, 56,950 fuel ticks, 2,097,152 bytes of final guest linear memory, and 226 bytes of stdout. These observations apply to this infeasible LP only. Unsupported-status rejection remains a verifier test, not a synthetic guest run.
