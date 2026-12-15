# Spectral features to nearest signature, in one LX guest

A 64-sample, 128 Hz synthetic vibration fixture was passed as 512 read-only little-endian float64 bytes. Real SciPy rFFT computed power in three fixed bands and checked consistency against time-domain power. Those measured normalized powers, not precomputed reference ratios, were passed to genuine cKDTree. Both SciPy stages ran on one exact offline WASM/ZIP pair; no external engine was used.

The peaks at 20, 8 and 34 Hz, AC power 5.75, bands approximately [1.125,4.5,0.125], and nearest signature mid-band agreed with independent analytic and rational reference calculations. The full [receipt](workflow-result.json) records one terminal guest at 373,487,758/650M fuel, 9.382s, exit 0, empty stderr, and a 96 MiB declared cap. This is a synthetic demonstration, not machine-condition diagnosis, arbitrary input guarantees, or a hosted result.
