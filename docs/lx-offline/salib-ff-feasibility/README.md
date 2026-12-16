# SALib 1.5.1 fractional-factorial screening: source-only checkpoint

The legacy engineering lock at
[`eb36f74e…`](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/engineering-lock.json)
pins the official PyPI SALib 1.5.1 wheel, 778,858 bytes, SHA-256
`a978b619c5a93eb14dd8c527f12e22d354b02f1f7143aba3cb84c1c7bc1382e5`.
Official release source commit
[`6fb0a9c144692be5993e50dc99575eab44c192be`](https://github.com/SALib/SALib/tree/6fb0a9c144692be5993e50dc99575eab44c192be).
Immutable source identities (Git blobs):

| Source | Blob |
| --- | --- |
| LICENSE.md | 8b7aae3efb360fb2e594242dd665f4b9fd56e784 |
| src/SALib/sample/ff.py | 7d24afe54e9ced86e49e54d703eb9a90ce9a78e5 |
| src/SALib/analyze/ff.py | 98592e88597406765bd1a557dc457a1a51d9f93a |
| src/SALib/util/problem.py | bf0796d8f127b5997af27c7d0dd0d432b37da607 |

The prospective serial driver invokes the original public
`SALib.sample.ff.sample` and `SALib.analyze.ff.analyze` with
`second_order=True` and unchanged ordered responses. It refuses
outputs paired to an unexpected generated design ordering because
the upstream FF analyzer regenerates the design matrix internally.
The library was not imported, run, admitted, or patched.

Even this serial path needs original package initialization, not
only SciPy's existing Hadamard matrix API. An exact source audit
finds eager pandas plus `multiprocess` imports via ProblemSpec,
with dill in the latter package closure. These libraries are absent
from the retained compact WASI pairing; the old native Linux pandas
wheel is not a valid WASI donor. A complete genuine WASI closure
has not been established. No import filtering, stubs, or parallel
capability changes were used. Upstream sources are referenced by
immutable hash, not represented as a locally available official wheel.

The independent Walsh calculation uses its own sign matrix
(not SciPy or SALib). Its eight rows and declared inputs give main
effects [2, -3, 0.5, 0]. AB and CD are aliased and both project to
4; the other four interaction columns project to zero. The shared
contrast gives no separate identification of AB versus CD.
Seven malformed fixture inputs were refused both by the Python
input validator and the independent JavaScript test. No library
result, WASI contract, no-guest receipt, or full compatibility is claimed.

`node oracle.mjs` reproduces the retained reference without importing SALib.
