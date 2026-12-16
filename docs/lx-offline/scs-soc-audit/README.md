# Genuine SCS direct sparse SOCP (offline WASI verified)

The fixed radius fit is a genuine second-order cone optimization, not a linear or quadratic surrogate. It uses original SCS 3.2.7 direct C, with the pinned upstream AMD and QDLDL, no Python dependencies or Linux guest. Scope is one fixed SOCP, not the full Python/CVXPY API or other cone families.

- [Pinned source checks](source-manifest.json), [preflight](BUILD-PREFLIGHT.md), [serial builder](build_native_once.py), [native START](native-01-start.json), [native terminal](native-01-terminal.json). Upstream commit `775a04634e40177573871c9cb6baae254342de39`; 56 identified files and 28 direct-solver C units. Archive 68,590 B SHA-256 `d299ebacc9fc8a7d3a5c7d509fa2b2823d496bae10b0767968b24570eb0bb1e8`; WASM 84,703 B SHA-256 `50ebee9aaa7bc152a1fe42322f2fe67439701989b0ba607a796f2fefc5fdc530`.
- [Exact fixture](solve_radius.c), [one-shot runner](run_radius_once.py), [guest START](guest-01-start.json), [observed terminal](guest-01-terminal.json), [original stdout](guest-01-stdout.json) 362 B, SHA-256 `8eb61e95eed23a39042399b608aa9ad3e38c6b87955e2c5a0475215db4dbf04a`. One actual guest, 100 iterations, 358.503 ms wall, exit 0, no stderr. No filesystem mounts, stdin, environment or network; six admitted Preview 1 imports and one private wasm32 memory capped at 96 MiB.
- Primal objective 4.9999999998722595 and dual 5.0000000000083249, versus exact primal and dual (5). [Independent rational verifier](verify_radius.py) checks primal and dual SOC domains, equalities, stationarity, complementarity and duality gap. Measured maximum ≈1.36e−10 under 1e−6; numeric cone feasibility is within tolerance, not exact.

To verify the recorded result without starting a solver:

```sh
python3 -B verify_radius.py guest-01-stdout.json
```

To reproduce the build using an intact verified upstream checkout, use `preflight.py SOURCE_ROOT SDK_ROOT SCRATCH_DIR` first. Then construct an isolated work directory with a `source/` checkout, the manifest, preflight and wrapper; run `python3 -B build_native_once.py SDK_ROOT` under the documented wall cap. This repo holds source and receipts, not third-party binaries. No hosted deployment.
