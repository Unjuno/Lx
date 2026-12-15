# Machine-readable LX v70 workload catalog: 24 examples

[`catalog-v70-24.json`](catalog-v70-24.json) pins the 24 examples and 25
hosted jobs of the [immutable 544b75de matrix](https://github.com/Unjuno/Lx/blob/544b75de7707b4c13a8d0fe41e9b6b92e43d4173/sites/l1/examples/README.md).
The [19-example baseline](CATALOG.md) and its [catalog JSON](catalog.json)
remain unchanged. The same `lx.scientific_examples/v1` fields describe
both; entries retain the baseline order and append the five new cases.

Paths are relative to the pinned checkout. This is evidence and input
metadata, not a runner, a credential or permission to execute. The
recorded runtime is owner-only. Neither accepting one isolated example
nor owning the GitHub source grants access to a Site or establishes API
compatibility with the legacy Linux environment.

| Added case | Staging | Scope |
| --- | --- | --- |
| Shortest sample interval | None | Fixed scalar ArviZ-derived HDI operation, not the ArviZ package. |
| Neutral H₂ STO-3G RHF | None | Bounded two-orbital integral/SCF fixture, not PySCF. |
| Fixed random-walk Metropolis | Existing exact emcee 3.1.6 ZIP | One fixed chain, not PyMC parity. |
| Web Mercator and rectangle overlap | None | Bounded longitude-first transformation and axis-aligned overlap, not generic CRS or geometry APIs. |
| Cu fcc EMT | Exact official ASE 3.25.0 directory closure | One ASE fixture; not the complete distribution. |

For Metropolis, the earlier [recorded emcee ZIP](../../../recovery/research-pack-20261212/emcee-3.1.6.zip)
is reused unchanged (43,190 bytes; full SHA-256 in the catalog). The program
prints 20 retained draws and their little-endian float64 digest. The public
matrix reports that this digest was recomputed, but does not print its
value. It is not filled from local data.

For Cu fcc EMT, use the exact pinned official ASE wheel and the existing
[`build_ase_cu_closure.py`](build_ase_cu_closure.py) with
[`ase-cu-closure.json`](ase-cu-closure.json). The target is a 1,008,949-byte
directory payload with 76 files and SHA-256
`075c7081831df5d277256baaf96b4238c9b95c5aa845d38b5ca53a908d35b216`.
Keep the bundled license files. Use normal segmented transfer on the
authorized Site and confirm the complete digest before supplying
`inputs.directory_dependency_id`. The full wheel is not the payload.
Do not add host mounts or writable dependencies. Existing NumPy/SciPy
versions and required functions are declared separately.

The five hosted time/fuel pairs are observed values, not service promises.
A missing published stdout digest, exact byte count or explicit stop bit
is `null`; any `local_reference` stdout digest is separate and does not
assert a hosted byte match. The immutable reference source for HDI, H₂ and
Web Mercator was also run offline; source pinning and metrics checks did
not submit new Site jobs.

For submission, receipt recovery and multiphase reuse, follow the [baseline
usage notes](CATALOG.md). Verify the actual build, exact input bytes and
authorization before a single reviewed submit; after uncertainty, recover
only the original request/receipt/result. Do not replay an unknown stop.
