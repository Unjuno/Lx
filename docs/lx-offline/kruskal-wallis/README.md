# Original SciPy Kruskal–Wallis comparison

Compare ranked measurements from two or three independent groups, for example vibration measurements from separate manufacturing lots when normality is not defensible. The test is an omnibus rank test; it is not pairwise attribution, a causal estimate or an exact small-sample p-value. For small samples the chi-square approximation may be poor even when the implementation is numerically correct.

The [source recipe](build_kruskal.py) verifies hashes of SciPy [e4e854ea](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc), carries the complete original axis/NaN decorator module, and extracts unchanged `kruskal`, rank/tie accounting and chi-square tail functions. No replacement statistical implementation is used in the generated profile. The [independent oracle](oracle_kruskal.py) counts midranks by pairwise ordering, computes rational tie correction and a centered quadratic statistic, and compares p-values with the analytic chi-square survival functions for one and two degrees of freedom.

For a clean host check, put `_stats_py.py` and `_axis_nan_policy.py` from the commit's `scipy/stats` directory and `_array_api.py` from its `scipy/_lib` directory under `src`; copy this directory's scripts to that work directory and run:

```sh
python3 -IB build_kruskal.py src khost/scipy/stats
python3 -B host_kruskal.py
```

[Host evidence](host-reference.json) covers the upstream tied example (H=7, p≈0.0301973834), unequal group sizes, identical groups, two-group inference, all-tied undefined inference, and 96 seeded cases with maximum error 1.27e-14. The generated upstream functions use host SciPy 1.17.0's compiled kernel; the host-only test adapts the vendor package location and ignores an unsupported metadata-only argument. No native build, WASI guest, or Hosted Sites change.
