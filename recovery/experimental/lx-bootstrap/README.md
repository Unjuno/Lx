# Mean percentile bootstrap: optional source ZIP for L1

This build exports `lx_bootstrap.percentile_mean`, not `scipy.stats`. The pinned [SciPy v1.18.1 source](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc/scipy/stats) supplies the bootstrap, quantile and companion modules. The packer checks six upstream Git blob IDs (five modules and the SciPy BSD license), includes their original license, and changes only qualified imports/calls to point to the bundled modules in the separate namespace. The wrapper adds CPU input bounds; it does not reimplement bootstrap.

Run against an independently fetched tree at the pinned revision and a host that actually has SciPy 1.18.1:

```sh
python build_lx_bootstrap.py /path/to/pinned/scipy-source lx_bootstrap.zip
python smoke_lx_bootstrap.py lx_bootstrap.zip
```

The original `203e3c…` hash is historical. Use the [finite-output build](FINITE-BOUNDS.md) and the current content ID listed in the [fleet guide](../../../dispatch/FLEET.md#verified-opt-in-profiles-on-l1-v68). The original local test on an older SciPy host was incompatible and did not establish L1 behavior. The corrected ZIP has separate L1 evidence; it is neither a base install nor the full `scipy.stats` module.
