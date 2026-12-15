# Larger sparse solve on archived LX

Real SciPy SuperLU solved a synthetic asymmetric 512×512 CSC system with 2,508 nonzeros. The host decoded all 512 returned float64 values and checked each exactly against the independently derived solution. Maximum absolute solution error 1.78e−15; independent relative residual 7.54e−16.

[Terminal receipt](direct-result.json): one guest, 368,040,493/650M fuel, 15.319s, declared max 96 MiB, exit 0, empty stderr. The [fixed input](dataset.bin) has 19,156 bytes and is synthetic. This demonstrates one specific sparse solve, not a generic capacity bound, dense 512×512 behavior, or hosted readiness.
