# Real SciPy symmetric eigenpairs in archived LX

The bounded guest used standard dense symmetric float64 matrices and exited 0. A high-precision reference matched eigenvalues within 1.993e-14, residuals within 2.038e-14, and orthogonality within 5.563e-16. Three unsupported or invalid cases raised ValueError as expected. The deliberately unsupported CSC case emitted one retained SciPy DeprecationWarning, so the original clean-stderr policy did not pass. The [raw receipt](eigh-result.json) is unchanged; the [warning-aware numerical comparison](oracle-comparison.json) records a separate verdict. No replay was performed.

Generalized, complex, subset, sparse or hosted eigensolver paths are unverified.
