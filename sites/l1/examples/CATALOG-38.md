# Machine-readable LX v70 workload catalog: 38 workflows

[`catalog-v70-38.json`](catalog-v70-38.json) records 38 workflows and 40 jobs
in the [26560bd evidence matrix](https://github.com/Unjuno/Lx/blob/26560bd50f103c7a174c2f5f066e86a7ea76831f/sites/l1/examples/README.md).
The [36-workflow](CATALOG-36.md), [33-workflow](CATALOG-33.md),
[28-workflow](CATALOG-28.md), [24-workflow](CATALOG-24.md) and [19-workflow](CATALOG.md)
editions remain separate. These are data and evidence, not an executable,
credentials or permission to connect.

| Added since 36 workflows | Requirements | Fixed evidence |
| --- | --- | --- |
| Optimized tensor contraction | Built-in opt_einsum 3.4.0 and NumPy 2.5.4; no upload | All 80 integer outputs equal the direct reference. The planner estimates 11,200→1,440 FLOPs and 800→80 largest-intermediate entries. This is not a measured speed or memory comparison. |
| Named-input screened diffusion | Exact 144-byte `grid` and 8,192-byte `rhs` with built-in NumPy | 32×32 grid, 47 iterations, actual residual ≈4.09×10⁻¹⁰. All 8,192 exported bytes were recovered and hashed; maximum independent field error ≈1.686×10⁻⁹. |

For diffusion, follow the [named-I/O guide](screened-diffusion/screened_cg_rhs.md):
regenerate the fixed input bytes, compare both hashes before registering
and configure one `solution` output. The 400 million fuel ceiling is a
starting policy, not that job's measured consumption. Use the original
receipt and complete named-output readback. The reported 5.200 s is an
archived job interval, not isolated guest time. Different host floating-point
last bits met the numeric tolerance but did not reproduce the hosted bytes.
The older local WASI core probe uses different inputs and its data is not
this hosted result. One 32×32 test does not certify other permitted shapes.

Use the [baseline guide](CATALOG.md) to verify authorization and the issuing
runtime. Do not replay a request if its stop is uncertain. This catalog
was assembled without new production calls or reruns.
