# LX offline expansion — second batch (2026-12-15)

This batch extends the offline test workbench. It does not change the
runner, dependency installation, Sites, or the hosted compatibility
crosswalk. All four passed bounded workloads in actual **archived
local CPython 3.15.2/WASI**. None exercised the current v71 Site.
The pinned PyPI wheels were not used.

| Package | Added standalone verification | Exact test input to WASI |
| --- | --- | --- |
| [attrs 26.1.0](../attrs/ATTRS-26.1.0-OFFLINE.md) | Immutable nested records, recursive conversion and count rejection | Official tagged source closure, deterministic ZIP_STORED plus minimal local metadata |
| [packaging 26.4](../packaging/README.md) | Version bounds, prereleases, markers and malformed requirements | Official tagged source closure in a pinned read-only ZIP |
| [toolz 1.2.0](../../examples/toolz-streaming/README.md) | Bounded CSV processing with short-tail partitions and merged exact totals | Official tagged source closure and BSD license in a deterministic ZIP |
| [pyparsing 3.3.3](../pyparsing/RUN-OFFLINE.md) | Bounded arithmetic lexer with division/overflow and syntax rejection | 21 exact members from a prior compiled package archive, projected into the local WASI stdlib |

The v70/v71 Python archive previously included pyparsing as a dependency
and packaging **26.3**. attrs 26.1.0 and packaging 26.4 had separate
transitive evidence in the fixed Affine and Patsy fixtures, respectively;
this does not count them again as installed libraries. Toolz 1.2.0 is
not in that hosted stdlib. These observations do not replace hosted
verification of the bindings or optional dependency transport.

The branch's original workflow triggers do not run CI on its pushes.
Host verification was separate: attrs 4/4, packaging 3/3, toolz 4/4,
and parser 3/3 on host pyparsing 3.3.2. Exact pyparsing 3.3.3 was
exercised in the archived guest. No dependency-resolution, arbitrary
syntax, whole-API compatibility, or official-wheel-byte equivalence is
claimed.
