# Native LightGBM Tree scoring under the archived LX WASI loader

This probe reconstructs two real LightGBM 4.6.0 trees from the
[pinned synthetic model dump](../native-tree-ml/lgb-interaction.json). It calls
upstream `Tree(int,...)`, `Tree::Split`, `Tree::SetLeafOutput`, `Tree::Predict`,
and `Tree::PredictLeafIndex` with unmodified upstream source. It restores
training order from the original split and leaf IDs, and does not implement
split traversal. Only final leaf values, numeric thresholds, and NaN
directions are needed for this raw-feature score. The training-only bin
threshold is not used.

The host-only LightGBM wheel regenerated the complete dump and gave nine
predictions and eighteen leaf IDs. Independent model reconstruction matched
every split, leaf, threshold, count, weight and gain; direct traversal
matched all native host results. LX does not use the host wheel.
This new path differs from P13's text-model constructor. P13 remains uncertain
and was not replayed.

[Static receipts](static.json) distinguish the upstream link, fuel
instrumentation, and no-guest Node preflight. The 69,077-byte metered artifact
preserves the same ten allowed WASI calls, unshared 2-to-256-page memory, and
one exception tag; no automatic start section. The body readback proved
599 fuel calls (392 function entries and 207 loop entries) and no other body
change. The archived loader initializes the mutable global before starting
the guest. Those charges are not instruction-level fuel.

## Observed execution

One pinned local LX WASI guest, P34, completed with exit 0, empty stderr,
and no trap. All 9 scores and 18 leaf IDs matched the host oracle bitwise.
Measured inside the loader (including instantiation): 9.276 ms and 3,222
of 2,000,000 fuel charges. These are not production latency or limits.
[Attempt](attempt.json) and [terminal](terminal.json) are exact receipts;
`python3 -I -B verify_receipt.py .` verifies them without running a guest.
The wrapper's `site-wasi-python` and Python-version fields are fixed legacy
labels. The executed guest was C++ WASM, not a Python package.

## Reproduce offline

Verify pinned archives before extraction. The commands only link and
inspect. They never start a guest.

```sh
sh link.sh "$SDK" "$LIGHTGBM_4_6_0_TARBALL" "$PINNED_MODEL_DUMP" "$FRESH_LINK_DIR"
sh meter-once.sh "$WABT_BIN" "$FRESH_LINK_DIR/tree.raw.wasm" "$FRESH_METER_DIR"
python3 -I -B verify_meter.py "$FRESH_METER_DIR"
node run.mjs preflight "$ARCHIVE" "$FRESH_LINK_DIR/tree.raw.wasm" "$FRESH_METER_DIR/tree.metered.wasm" "$PINNED_PROFILE" host.json "$CHECKED_METERED_SHA"
```

Use the exact archived resources from [profile.json](../native-tree-ml/profile.json).
A separate `run` mode is only for an approved, bounded attempt after the exact
artifact's imports, memory and metering are reviewed. Provide a new output
directory and an external time limit. Do not replay a missing terminal.

Scope: these two fixed numeric regression trees with two features and NaN
routing. Not a full model parser, LightGBM C/Python API, Python package import,
training, categorical or linear trees, or Site deployment. No binaries are
included here.
