# Machine-readable LX v70 workload catalog: 33 examples

[`catalog-v70-33.json`](catalog-v70-33.json) pins 33 examples and 34 hosted
jobs in the [c4e3431 evidence matrix](https://github.com/Unjuno/Lx/blob/c4e3431004a8fa725caa165f5d4a269670bb1782/sites/l1/examples/README.md).
The [19-example](CATALOG.md), [24-example](CATALOG-24.md) and
[28-example](CATALOG-28.md) snapshots remain separate. This is data and
evidence, not an executable, credential or grant of Site access.

| Added since 28 examples | Staging | Verification |
| --- | --- | --- |
| Patsy 1.0.2 | Exact Patsy 1.0.2 resources ZIP | All six entries of the 3×2 design matrix. |
| SciPy four-point K-means | Built-in NumPy and SciPy `cluster.vq` | Centers [[0,.5],[10,10.5]], labels [0,0,1,1], inertia 1. Not scikit-learn KMeans. |
| Four-trial grid | Built-in NumPy | Exact order [0,1,3,2], best x=2 with zero loss. Not Optuna. |
| Historical v59 decision tree | Built-in scikit-learn subset | Exact source, unknown category handled, disjoint held-out split, accuracy .75, F1 .8. |
| Exact legacy Patsy 1.0.3 | Two exact Patsy and packaging 26.4 resources ZIPs | Both version and guest path verified, 70 bytes identical to the separate 1.0.2 result. |

For Patsy 1.0.3 use the [immutable legacy engineering lock](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/engineering-lock.json),
the existing [resources resolver](../../../dispatch/resolve_wheels.py)
and NumPy 2.5.4 as the base. The resulting ZIPs are separate: 230,520
bytes for Patsy and 137,668 bytes for packaging. Check each whole SHA-256
against the catalog before the normal segmented registration. Pass both
verified IDs in `inputs.dependency_ids`. The earlier 1.0.2 experiment
uses a different 230,504-byte ZIP and does not use these two ZIPs.
Identical stdout does not prove version or API equivalence.

The selected hosted results were all retrieved from their original
receipts. Time and fuel refer to guest work. Local result comparisons
for the earlier additions do not establish deployed package equivalence.
This catalog creation neither submitted nor restarted jobs. Use the
[baseline guide](CATALOG.md) to verify authorization, runtime, exact
source and inputs, and never replay a request with an unknown stop.
