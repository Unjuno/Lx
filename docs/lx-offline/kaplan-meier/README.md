# Original SciPy Kaplan–Meier survival estimates

For time-to-failure studies, observations may end before some units fail. The original SciPy `ecdf(CensoredData(...))` computes survival probabilities from the changing risk set instead of treating those censored units as failures. This candidate covers ordinary observations and right censoring; left or interval censoring, log-rank tests, and plotting are not acceptance targets.

[Source generator](build_sources.py) extracts the unmodified original classes, decorated ECDF entry point, and both ECDF implementations from upstream [e4e854ea](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc). It includes the exact upstream `CensoredData` and confidence-bound helper modules. The only inference-path glue is a restricted previous-step evaluator using NumPy searchsorted in place of importing all of SciPy's interpolation stack. This adapter is not a general `interp1d`.

From this directory, in a temporary copy with `src` empty, fetch `_survival.py`, `_censored_data.py`, and `_common.py` from the above commit's `scipy/stats` directory. Then run `python -IB host_check.py` with host SciPy installed. The generator checks the three input SHA-256 hashes before importing generated code. `python -IB build_sources.py src /tmp/fresh-stats` explicitly emits the exact source files, never a native artifact.

The [independent oracle](oracle.py) counts the risk set and failures directly, computes rational cumulative survival and checks both Greenwood intervals using the standard library's inverse normal CDF. Four cohorts cover same-time events and censoring, all-right-censored observations, same-time final events, and uncensored observations. The tied cohort's survival is exactly 6/7, 4/7, 4/7, 2/7, 2/7. Undefined log-log or terminal confidence bounds retain SciPy's NaN semantics rather than quietly becoming zero. The test also compares finite-time evaluator outputs with the original installed `interp1d` path.

[Receipt](host-reference.json): generated sources passed on host SciPy 1.17.0. No native build, target WASI guest, or Hosted Sites change. No general stats or interpolation compatibility is claimed.
