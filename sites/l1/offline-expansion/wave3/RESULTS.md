# LX offline expansion — bulk intake and legacy workload results

The first stage pins [58 candidate wheels](../bulk-intake/candidates.json)
from the 114-distribution Linux inventory. A pin is not a downloaded wheel,
prepared dependency, or verified runtime. The [batch wheel builder](../bulk-intake/BULK-OFFLINE.md)
isolates candidates and reports missing and rejected inputs separately.
An empty exact-wheel cache prepared zero of these 58 wheels.

Separately, [six upstream-source archives](../bulk-intake/source-batch/README.md)
were built from exact release tags, twice byte-identical. All six passed
host tests. In [archived WASI](../bulk-intake/source-batch/WASI-EVIDENCE.md),
five default operation fixtures passed. The tqdm case passed only with
monitor-thread creation explicitly disabled after a warning in the
default configuration. These six are a subset of the 58 candidate names,
not a second inventory or official-wheel acceptance.

| Legacy task area | Verified in archived local WASI | Scope |
| --- | --- | --- |
| Control | [Thermal state-space ZOH](../../examples/thermal-zoh/README.md) | Ad, Bd and response match an independent oracle; official control startup hit the fuel cap and was not validated |
| Mesh I/O | [ASCII VTU triangle exchange](../vtu/README.md) | 792 exact bytes and ordered coordinates, connectivity, supported scalar fields; not the meshio API, arbitrary metadata or other formats |
| Sensitivity | [Exact two-axis variance decomposition](../../examples/sobol-product-table/SOBOL-PRODUCT-OFFLINE.md) | First-order and interaction fractions match the analytic finite-table result; not the SALib sampling/API workflow |

The [remote recovery audit](../recovery/README.md) verified 72 Git-tracked
files from a fresh checkout of the pinned prior snapshot. The optional
27 local inputs are checked separately; no binaries were added to Git.
[Tagged-source recovery](../recovery/TAGGED-RECOVERY.md) feeds the six
separate archive recipes and reports a failed source independently.

No new hosted qualification, runtime change, current-Site execution,
official-wheel equivalence, PR integration, or GitHub CI approval is
claimed by these results. See the [completion criteria](RELEASE-EVIDENCE.md).
