# Audit uncertainty intervals on bounded replicate data

Give 4–12 replicate groups of 3–16 observations each, a known model mean, a known population sigma for the z benchmark, and a confidence level. Use [the example](example.json). This workflow compares a Student t mean interval, a known-sigma normal interval, and a plug-in normal interval that ignores uncertainty in the estimated sigma. The output includes each group mean, interval half-widths, coverage decisions and two-sided t test p-value against the model mean, plus empirical hit counts and exact binomial intervals for their proportions.

The engine calls original SciPy `special.stdtr`, `stdtrit`, `ndtri`, and `betaincinv`; it constructs the t test and Clopper–Pearson intervals from these functions. This is not `scipy.stats.ttest_1samp`, nor restoration of the entire `scipy.stats` namespace. The independent verifier uses multiprecision incomplete-beta integration, normal inversion and integer-binomial tail inversion. A zero-variance group fails explicitly.

Prepare with `python3 -IB docs/lx-offline/mean-coverage/project_tool.py prepare INPUT.json NEW_DIRECTORY --request-id UNIQUE_ID --runtime-build VERIFIED_BUILD`, use the [ordinary LX project route](../integration-project/README.md), and independently verify the saved job with the same script's `certify NEW_DIRECTORY accepted.json result.json` (host mpmath required).

The hand-selected fixture shows 8/12, 10/12, and 4/12 interval hits. These are diagnostic examples, not estimates of any population's procedure coverage; binomial confidence limits have their usual interpretation only for independent exchangeable replicate-hit indicators. Known-sigma z is valid only if the supplied sigma really is known; theoretical t coverage assumes independent Gaussian observations. [Host evidence](host-reference.json) also checks all-hit, no-hit and zero-variance boundaries. [WASI preflight](preflight.json) launches no guest. No hosted changes.

## Measured offline result

[One public WASI run](terminal.json) used original SciPy 1.18.1 distribution ufuncs through the normal in-process LX project route. The independent checker verified every reported group interval half-width and t p-value, all hit decisions and counts, and the exact binomial intervals, with maximum absolute numerical discrepancy 1.51e−15. The original job was read back twice with identical results and no replay.

The guest used 329,727,631 of 650M fuel and ran in 2.634 s locally with no stderr. The memory cap was configured at 96 MiB, not measured peak. These are hand-selected fixture results, not population coverage. All-hit, no-hit and zero-variance boundary tests are host-only. Hosted Sites were not changed or tested.
