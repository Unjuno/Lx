# Machine-readable LX v70 workload catalog: 36 examples

[`catalog-v70-36.json`](catalog-v70-36.json) describes 36 workflows and
38 hosted jobs at the [ad589f1 evidence matrix](https://github.com/Unjuno/Lx/blob/ad589f1fc3714f7c75b057dfbd875d2ce930cf99/sites/l1/examples/README.md).
The [33-example](CATALOG-33.md), [28-example](CATALOG-28.md),
[24-example](CATALOG-24.md) and [19-example](CATALOG.md) catalogs remain
separate snapshots. The catalog does not run jobs or grant Site access.

| Added since 33 workflows | Exact requirement | What was verified |
| --- | --- | --- |
| Screened diffusion | Built-in NumPy; fixed 96×96 field and RHS | 9,216 unknowns, 49 steps, residual about 3.62×10⁻¹⁰ and maximum error about 3.71×10⁻⁹. One workload, not a capacity claim. |
| Affine raster coordinates | Exact 75,933-byte Affine 3.0.1 / attrs 26.1.0 ZIP | Fixed forward and inverse coordinates. Not general Rasterio, GDAL or GeoTIFF compatibility. |
| Capacity allocation, two stages | Original capacity/jobs CSVs, then the actual saved plan and certificate IDs from stage A | All 32 units assigned at cost 49; B certifies all 65 residual arcs without optimizing again. |

For diffusion, the hosted stdout and an independent local NumPy run both
passed the numeric bounds but differed in the low-order floating-point
digits, so their complete stdout SHA-256 values are kept separate.
Do not require a host replay to equal hosted bytes on other runtimes.
For Affine, rebuild the exact ZIP from the immutable wheel pins and compare
its complete hash before using `inputs.dependency_ids`.

Use the [allocation recipe](allocation/README.md) to populate its four
named inputs for stage B. Do not upload the reference output copies in
place of stage A's actual saved dataset IDs. Confirm the original
receipt, observed stop, output manifest, and full bytes/hashes for both
items before proceeding. Lifecycle elapsed time is reported separately
from guest time; these two stages' guest milliseconds remain unspecified.

The [baseline usage notes](CATALOG.md) describe authorization and
read-only recovery. This catalog was assembled without submitting or
replaying a Site job.
