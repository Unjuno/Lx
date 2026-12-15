# Hosted explanation of a frozen 24-tree synthetic forest

**Actual LX v70 result:** the owner-only Sites Worker read the fixed 33,408-byte named input, predicted 16 held-out fixture rows, and calculated 48 path-dependent Shapley values. The guest ran for 2.081 s (50,343,741 fuel), exited 0 with an observed stop, and returned 1,587 untruncated bytes. All attribution values matched the independent reference at the recorded precision. Recomputed additivity error was 8.88e-16; maximum prediction delta versus the host reference was 1.78e-15. The original receipt was re-read without dispatching again.

- Input SHA-256: `83e355f388147f68dd7aaf7d0d90fd2ae656ccfc211be8078dc1fdec198fdd54`.
- Guest source SHA-256: `4334a99bd99cca90cf51c69ea32b6c981ebb07048f6d0bb77a447157921e5529`.
- Guest stdout SHA-256: `8d98842cb95b67e15b903c73e981cf3a2db57fbe46e3c9fe2e0da6397520ed69`.

The old synthetic random-forest fixture was recreated using host scikit-learn 1.8.0 and its original size, seed and formula. LX runs **inference and explanation**, not training in this test. The original serialized older model and all 48 historical row-level values were not retained. The legacy reported mean absolute contributions agree to 1.34e-15. This is not full SHAP API compatibility or proof of training with arbitrary trees. The model and inputs below are synthetic and not user data.

## Reproduce on an authorized LX connection

1. Decode `forest.b64` into a new `forest.bin` beside the example scripts and verify the input hash above. This is a recorded input, not executable Python or a pickle. The optional `generate.py` describes the host-only regeneration.
2. Register those bytes with `runner_dataset_put` and the exact expected SHA-256. Confirm the returned dataset ID and length.
3. Submit `explain.py` once with a unique request ID and `inputs.datasets` containing one entry: `name="forest", offset=0, length=33408, dataset_id=<verified SHA-256>, sha256=<verified SHA-256>`. The guest reads only `/work/input-forest.bin`.
4. Read back the original receipt and output without replay. Save exact stdout to a local file and run `python3 -I -S -B verify.py --result result.json`. Exit status and shape alone are insufficient.
