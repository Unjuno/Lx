# Offline LX: a reusable scikit-learn GaussianNB model

Train in one guest; predict in a second distinct, cold project. Genuine scikit-learn 1.6.1 runs `fit`, `predict`, and `predict_proba`. Only bounded numeric fitted attributes are transferred (sorted integer classes, dimensions, priors, means and strictly positive variances). No pickle, code payload, training rows, or training labels enter the prediction job. Integrity uses a SHA-256 pin over canonical ASCII JSON; a hash checks integrity relative to a trusted expected value, not an author's identity.

The job envelope and runner in this folder are pinned **synthetic examples**, not a general upload API. The numeric format is inference-only: no incremental fit, model subclass, arbitrary preprocessing, feature names, or scikit-learn-wide persistence claims. The examples require finite dense inputs and positive variances and explicitly use zero variance smoothing. No remote service or deployment was changed.

The 279-byte model came from the actual observed train guest; `make_handoff.py` checked the independent oracle before the second job could be admitted. That job held a different project hash. Eight labels and all 24 posteriors were numerically identical between guests; the independent oracle (rational sufficient statistics, standard-library Gaussian-density computation) differs by at most 6.67e-16. Error/refusal tests ran on host scikit-learn 1.8.0 only (20 malformed models and six malformed query inputs); these are not claimed to be malformed-input guest runs. No binary is committed.

- Train: 542,472,456 fuel; 3,632 ms; exit 0.
- Predict: 542,397,908 fuel; 3,728 ms; exit 0.
- Each cap: 650M fuel, 96 MiB guest memory, 4,000 bytes stdout.
- Fixed fixture: `fixture.json`; durable evidence: `*-dispatch.json`, `*-admission.json`, and each guest's `started.json` / `terminal.json`.

For an independent host-only review, run `python3 -B host_check.py` with NumPy and scikit-learn available. To audit saved train stdout, run `python3 -IB oracle.py train`; audit predict stdout with `python3 -IB oracle.py predict model.json`. For LX strict preflight, `run_nb.mjs` takes the archived `project-bundle.mjs` parent, archived runtime, approved link record, approved metered module location, classical base project and dependency bundle, fresh receipt destination, job JSON, model JSON (unused for train), and the `sklearn-161` packer path. It is dry by default and supports zero-instance `--admit`. The `--run` route requires an exact admission and an exclusive guest slot per job.
