# Offline LX: robust numeric sensor preprocessing

Train on seven synthetic measurements; apply to five held-out rows. Genuine sklearn 1.6.1 `SimpleImputer(strategy="median", add_indicator=True)` records train-only medians and which features had missing values. Genuine `RobustScaler` scales the three numeric columns (not the indicators) using the 25–75 and 20–80 percentile ranges. A training extreme of 1,000, nulls, and a constant column test robust spread, indicators, and scale fallback. The scaling inverse returns held-out values in original units **after imputation**; it cannot recover an unknown value that was originally missing.

Training medians are 11, 15.5, 7. Indicator columns are 0 and 1 only: a held-out null in previously complete column 2 is imputed but does not add an indicator. Two ranges yield spreads [3, 2.5, 1] and [3.6, 3.4, 1]. Independent exact-rational sorting/interpolation checks 100 scalar values, with maximum error 1.07e-14. Exactly one offline guest exited 0 with empty stderr, 542,117,547/650M fuel, 3,434 ms, 854 stdout bytes.

Only the small dense numeric example is qualified. The original imputation module and extracted robust scaler methods are used; for the scaler, SciPy's optional unit-variance import is deferred and that path is not exercised. The example is neither a production sensor model nor a hosted rollout. Source hashes, exact project admission, dispatch, START, terminal and independent fixture verifier are retained here. No binaries are committed.

To reverify saved stdout without launching a guest, pass it to `python3 -IB oracle.py`. `run_robust.mjs` defaults to a dry archive check and supports zero-instance `--admit`; the `--run` route requires an exact admission and exclusive scientific slot.
