# SciPy 1.18.1 roots on offline LX

**PASS for the pinned root-finding fixture.** The guest used
upstream `root_scalar(method="brentq")`, direct native `brentq`,
and `elementwise.find_root`. It observed built-in
`scipy.optimize._zeros` and `_group_columns`. It did not import
`scipy.stats` or exercise every scalar method.

| Operation | Independent expected value | Observed |
| --- | --- | --- |
| `root_scalar` for exp(x)−5 | log(5) | 1.6094379124341003 |
| `brentq` for x³−7 | 7^(1/3) | 1.9129311827723892 |
| `elementwise.find_root` for x²−k | sqrt(2), sqrt(3), sqrt(7) | 1.414213562373095, 1.7320508075688772, 2.6457513110645907 |

The scalar routes each used 11 function evaluations, and the
elementwise route used 9 per root. Three bad-sign brackets were
rejected: the scalar APIs raised ValueError and the elementwise
API returned failure status −1. At 70-digit precision the
independent host comparison of emitted decimals gave max absolute
error 1.095e−16 (limit 1e−10). The host SciPy 1.17 comparator
was a separate run, not the SciPy version in the guest.

Offline Node/LX recorded one start, exit 0, empty stderr,
354 B stdout, and 375,356,887 / 650,000,000 LX ticks. Elapsed
time was 2.801 s including compilation/setup (outer 3.065 s).
These are local observations. 96 MiB is a guest linear-memory
limit, not measured memory use; 20 s is an outer timeout.
The shim also emits a `site_worker` label when running offline.

## Evidence pins

| Item | SHA-256 |
| --- | --- |
| [Test fixture](scipy_scalar_roots.py) | `51d5a456662f3858765551a918ae69a02764bb3cfa3d06afdd38086f013bc2c0` |
| [Test runner](run_lx_scipy_roots.mjs) | `6db4d072dfb324aa4aa6d5d5b4b6aac69348163228bd500008074d072b77595a` |
| [Attempt](lx-attempt.json) | `429c4d667d6d60036b4640a599d57cae2a74348f1e581d6761c82cf09d4c6c4b` |
| [Terminal](lx-result.json) | `7ffcf72066608c623e7df61fd22579b758bd866332098827bebc8623fa0169bb` |
| Terminal stdout | `73c74d65aeced10a242b75aa62f9ec53d9c7e0f2d8a773d01dd5f12ca6792a2f` |
| Metered WASM | `23547b3420ac41798ddd39fc97fd8d1ee6ce90c907c732f3a82db24bfb15cf6c` |
| SciPy scalar profile ZIP | `12bf2dab4619d06d2816a821e764103a626a07b3c0ccedba66c9709c19e5efc0` |
| Source archive | `52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307` |
| [Source/object lock](scipy_scalar_sources.json) | `1e17466a9a045d2c8e8ab3fa9c42a3763627d6ded19b2bd0ddf00198017e2c09` |

The [stage script](stage_scipy_scalar_profile.py) builds a fresh
ZIP from the pinned Sparse ZIP and source, using
`build_bounded_scalar.py` to retain the exact upstream bounded
kernel. It checks 1,988 original members byte-for-byte and adds
a deliberately limited namespace in nine files. It does not
create fake optimizer modules. The fixture verified roots, not
a new bounded-minimize run. The runner requires `--run` to launch;
without it, it only checks pins. Reproduce with the same pinned
loader/plot assets and a fresh, deliberately authorized attempt.
No binaries or upstream ZIPs are included.

## Proposed statistics union (static only)

The root ZIP and interpolation donor ZIP `0ec994eb…` have one
optimizer member in common: `scipy/optimize/__init__.py`. The
existing interpolation init is **byte-identical** to the verified
root ZIP's `scipy/optimize/_optimize.py`. Keep those bounded
bytes there and use the root profile's init as the explicit union
export table; do not replace the rest of interpolation or SciPy.
The _util, array API and elementwise-iteration helper bytes also
match between the profiles.

Native support is **not** just a ZIP merge. The exact proposed
sparse+spline donor WASM `7ffd237b…` does not contain either full
optimizer builtin name. Preserve the matched genuine archives
and register both names on the proposed new link, using the same
CPython registration pattern as the tested root runtime:

- `scipy_optimize__zeros.a` SHA-256
  `51e17538cef8a7c13582f9722fd1fa2c8b0098089838e9e5daa9b8a089fc8f13`;
  requires genuine `librootfind.a` SHA-256
  `bf79b503e1cb4810cc8e9ace6344031a153bd9a11ba19a64600fb25c3cddff5f`
  and the recipe's setjmp support.
- `scipy_optimize__group_columns.a` SHA-256
  `33a14359909fa63b985d21a2522fe538821e8ef324c5717e07b7caa48f0c013d`.

This addresses the known root_scalar/brentq/find_root providers,
not the remainder of the statistics startup closure. MILP,
LinearConstraint, SHGO, and other unresolved spatial, integration
and stats dependencies remain separate gates. A new link, meter,
and end-to-end public `norm.logpdf` test are required; none were
performed here. No full SciPy or hosted support is claimed.
