# LX WASI expansion — offline workbench

Baseline: `ef673b7a5298699e452f434823231b21d6b450c5` (PR #1). This
branch does not publish, change the runtime, or register dependency archives
in a Site. The historical production results remain in the production
acceptance records and do not cover any additions here.

| Candidate | Intended operation | Current evidence |
| --- | --- | --- |
| cmaes 0.13.1 | Bounded derivative-free numerical calibration | [Local archived WASI PASS](../examples/cmaes-calibration/README.md); pinned CMA source closure, gap 4.29e-7 vs exact optimum |
| sortedcontainers 2.4.0 | Sorted collections and range queries | [Local archived WASI PASS](sortedcontainers/README.md), official wheel pinned and standalone ZIP reproduced |
| Exact 2×2 Fisher test | Small-count contingency-table inference | [Local archived WASI PASS](../examples/FISHER-EXACT.md); 1,819 small tables matched an independent host oracle; not a SciPy replacement |
| One-dimensional RBF Gaussian process | Small-sample regression and uncertainty | [Local archived WASI PASS](gp-rbf/wasi-acceptance.json), one fixed run; not a scikit-learn replacement |

For a third-party dependency, record the exact upstream version, upstream
license, dependencies, and distribution SHA-256 before accepting a bundle.
For each representative calculation, record the fixture, independent
expected result and tolerance, result, runtime identity, and any known
limits. Host Python, GitHub CI, local WASI, and hosted execution are
distinct evidence. A local pass must not change the live capability
listing or promote a library to production-supported.

Batch result: four representative operations passed on archived local WASI.
All 19 new host checks passed (CMA 4, Sorted Containers 4, Fisher 7, GP 4),
and the original 79-test host regression suite passed. No GitHub Actions
or v71 hosted tests are claimed for these additions. No existing runtime
files, deployment workflows, or production capability listings changed.
