# cKDTree recovery checkpoint — offline outcome unverified

Historical v51 query source is unchanged; the proposed guest appends separate ties. Add-only packaging passed: all 2,686 old ZIP entries preserved; only the historical 110-byte public export from v51 added; original native metered WASM unchanged. Exact packaging stdout is preserved verbatim in package-captured.json. This is packaging proof, not a fresh guest success.

The one queued local job had no terminal receipt before exec-server transport disconnected, and recovery of that exec session timed out after 45 seconds. Reattaching the same Dot Cloud ID exposed an older snapshot without the work and result files. Start/stop and results remain unverified; the unknown attempt was **not replayed**.

Analytical expected old result: four square points (0,0),(2,0),(0,2),(2,2), 2D Euclidean, leafsize 1 and workers 1. Query (1.8,0.1) nearest IDs [1,0], squared distances [1/20,13/4]; query (0.1,1.75) IDs [2,0], d² [29/400,1229/400]. Center (1,1) has four-way d²=2 tie (k2 any two distinct IDs, k4 all); edge (1,0) k2 tied pair {0,1} d²=1. No tie ordering guarantee; these are expectations, not latest WASI observations.

earlier-* files are verbatim past LP, FFT, and HiGHS-status captures or oracle outputs, restored from their original tool result (their SHA-256 exactly matches the original files). These past results were real isolated WASI. Their large binary and ZIP candidates are not included and did not survive reattachment. No Sites run, no repository change.

The verifier defaults to identity-only checks, before any guest compile or start. It checks immutable ZIP and gzip identities independently of the local manifest. `--run-new` is reserved for a separately authorized new attempt after the interrupted attempt is reconciled; it must not be used to infer that the old attempt stopped.
