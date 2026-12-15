# One saved interpolation result handed to another LX profile

The compact interpolation guest had already emitted 225 bytes (SHA-256 `de613806…`), saved here as [handoff.bin](handoff.bin). That upstream guest was not started again. The tested sparse profile received the same bytes through its existing read-only dataset mount, checked SHA, shape 2×9 and dtype float64, and used genuine SciPy CSR weights for trapezoidal integration. All sixteen interval areas and totals 44 and −72 matched an independent rational oracle.

The pairs are compact interpolation WASM `d78784c3…` / ZIP `5b5769f8…` and the sparse consumer WASM `bb878c60…` / ZIP `1f9ebd36…`. The [consumer receipt](consumer-terminal.json) emitted 425 bytes, exit 0, no stderr, observed stop, 300,526,233/650M fuel in 9.952s and declared maximum 96 MiB. This is one manually mediated local transfer of pinned data; not automatic routing, arbitrary file transport, or hosted durability.
