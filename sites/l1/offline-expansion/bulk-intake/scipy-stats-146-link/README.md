# LX SciPy stats candidate: isolated link and static metering gate

**Linked and statically verified; no guest executed.** This is the
146-registration candidate staged on the verified 137-entry HiGHS/FFT
profile, not a replacement built on the older 133-entry diagnostic.
The existing 137 registrations are preserved in order and nine genuine
stats initializers are added. The 416 ordered input identities were
rechecked after the link. The unchanged weak symbol gate saw 173 archives,
18,978 weak names, **0 unreviewed and 0 stale**.

| Artifact | SHA-256 |
| --- | --- |
| Accepted baseline native WASM | `57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7` |
| Staged Python ZIP, unchanged in this step | `b4cb0875ee81b9d10a10eadd995f8ac07b613f2fa79b7a65f2882d80eb57f7ba` |
| Linked unmetered, 99,379,854 B | `85c8112099fbebbce9987123ff6d624eac77b3593aa8ed9e9f74d1b78097f656` |
| Stripped unmetered | `599b6451726d5ba181dc3976016ec9c5fd3fd8b5041fa37759fe6bc6be3d312e` |
| Canonically metered and WASM-validated, 60,851,028 B | `d175dfc58a1d8bd594d89c0ca06baa54c30502fef005547234953f115b98d003` |

The link preserved the original 16 MiB stack, 40 MiB initial memory,
96 MiB maximum and WASM exception flags. Static checks of the final
binary confirmed all 43 typed imports, original `_start` and memory
exports, original ordered 137 names plus the nine additions, and
the exact fuel helper. Independently checked meter placements:
**66,878 function entries and 106,105 loop headers**. Only the
meter's `__l1_remaining` global/export was added to the external ABI.

## Reproduce on the pinned archived build inputs

```sh
python3 -I -B build_candidate.py gate "$ARCHIVED_PREFLIGHT" "$EXACT_137_LINK_BUILD" "$VERIFIED_146_STAGE" "$FRESH_OUTPUT" &&
python3 -I -B build_candidate.py link "$ARCHIVED_PREFLIGHT" "$EXACT_137_LINK_BUILD" "$VERIFIED_146_STAGE" "$FRESH_OUTPUT" &&
bash meter_and_verify.sh "$PWD" "$FRESH_OUTPUT" "$EXACT_137_METERED_WASM" "$VERIFIED_146_STAGE/candidate-inittab.c" "$PINNED_WABT_BIN"
```

Use an existing empty output directory. This reproduces the pinned
historical relink from local archived build inputs, not from a clean
Git checkout alone. The canonical serial WABT path needs **at least
2.4 GB free in temporary storage**. The included binary-meter helper
is used only for static decoding; the actual rewrite uses the exact
historical `canonical_meter.py` and WABT. Preserve both candidate
WASM and matching staged Python ZIP as one pair.

See the captured [gate](gate-evidence.json), [link](link-evidence.json),
[pre-meter ABI](pre-meter-evidence.json), and
[final static](metered-evidence.json) evidence. This verifies build,
meter and ABI only. **The new candidate has not executed**
`scipy.stats.t.interval`, a MILP, HiGHS/FFT regressions, or any guest.
No production or deployment changes were made.
