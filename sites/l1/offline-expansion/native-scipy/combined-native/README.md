# Three SciPy native operations in one offline LX guest

One fresh guest on the exact restored metered WASM `57725f4d…` and cKDTree-enabled Python ZIP `17e4ab66…` exercised genuine HiGHS, duccFFT and cKDTree together. The fixed LP returned approximately `[3,2]` and objective `-13`; the four-point FFT and inverse matched an exact integer oracle; nearest-neighbor IDs and squared distances matched exhaustive computation (tie order and cutoff subset not guaranteed).

[Full terminal receipt](combined-result.json) and [oracle comparison](oracle-comparison.json): exit 0, empty stderr, 436,479,415/650M fuel, 16.237 s; declared guest memory cap 96 MiB. Explicitly a **combined** test for this exact pair, not a hosted result or evidence that other archived workflow pairs are interchangeable.
