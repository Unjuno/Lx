# Compact linear interpolation: genuine guest acceptance

A new test ran real SciPy 1.18.1 linear `interp1d` on the independently validated compact WASI build (33,461,406 bytes, `d78784c3…`) using the same verified ZIP and runner. Exact rational analysis agreed on all 18 results for two response series, including both outside-by-one-ULP rejections and asymmetric fill.

The [terminal receipt](guest-terminal.json) records one observed stop, exit 0, empty stderr, 225 bytes of identical stdout, 376,152,992/650M fuel, 13.486s, and a declared guest memory cap of 96 MiB. Existing host denial policy was unchanged. See the [compact static comparison](../compact-size/README.md) for the size proof. No stopped or unresolved earlier input was replayed. This scope excludes general SciPy interpolation, smoothing, and hosted delivery.
