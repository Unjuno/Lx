# Serial Euclidean hot loop: unbuilt candidate

The extension stages one upstream-derived 2-D float32 Euclidean epoch
with signed Tausworthe state and double coefficients. It does not
replace UMAP with another algorithm or implement a fake Numba API.
No compiled host extension, WASI build, or guest run is claimed.

The graph-only test matched all 1,176 weighted edges bit for bit against
SciPy's sparse implementation, including their sorted serial order.
An independent integer calculation matched the signed shift semantics
in all 300,000 component updates. These are pre-build controls, not a
record of calls into the compiled extension.

[test_aot.py](test_aot.py), after building an ordinary host extension
named `_umap_epoch`, compares 768 draws and all 80 state/schedule
transitions. It isolates each epoch starting from identical states
and permits the indicated floating-point tolerance in coordinates.
The output reports both trustworthiness scores. Start by examining
the first differing edge, RNG draw or schedule if a check fails;
do not silently broaden tolerance.

The contrib [HDBSCAN profile](../sklearn-161/HDBSCAN.md) already passes
two independent WASI fixtures. Its observed original module hash is
`41ee019e910298dddaa79378887eaf371a37fc656f6a8e1880799e5f3e532aa0`,
size 33,168,028 bytes, with 386,404 bytes left under the 32 MiB module
ceiling. The historical 96-row HDBSCAN job used 542,634,511 fuel of
650,000,000. The unused 107,365,489 is not a UMAP budget guarantee:
the composed runner must measure its own fit and host allocation.
A new native module must have a new binary audit and an explicit
admission receipt, never use the historical SHA as proof that a
different link is valid.

The original private module was not found by title/hash search.
The [link receipt](../sklearn-161/hdbscan-link/link-result.json)
names the source, classical helper and three object digests. Rebuild
from those immutable inputs if the original binary cannot be
recovered. No binary belongs in this source branch.
