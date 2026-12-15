# Legacy SciPy HiGHS linear program: isolated LX WASI PASS

The exact historical SciPy call ran once in the archived LX adapter, with genuine SciPy 1.18.1, embedded HiGHS 1.12.0, and the upstream duccfft dependency. It did not call production Sites, Codex, Mac, a host CPU fallback, or standalone PyPI highspy. This qualifies the single fixed LP, not other SciPy/FFT behaviors.

## Actual
- Legacy objective x + 2 y, x + y ≥ 3, x,y ≥ 0. Independently, x + 2 y ≥ 3 + y, and equality at 3 forces (3,0).
- Real runner returned x=[3.0,0.0], fun=3.0, status=0, exit=0; no termination or stderr. Input/expected constraints and strict 1e−9 tolerances are in the unchanged legacy_linprog.py source SHA 0eb9ed06005d70de5be0b60075dd18ac760d2de6bb475d1657e8d30c00c96f50.
- 435,944,636 / 650,000,000 fuel (67.07%; 214,055,364 remaining); 5,416 ms measured guest wall time; complete 151 B stdout SHA e02840332826104dad5ee6c377b3c65c6224c5cfc5700fe5f72b439da46ef7dd. Single offline observation, not a latency or peak-memory claim.
- Exactly the same imports and exports as the archived LX baseline, no automatic start, one unshared memory: 640 initial pages and a 1,536-page (96 MiB) maximum. Triggered the existing bounded runner without loosening fuel, archive or memory limits.

## Exact artifacts
| Artifact | Bytes, expanded | SHA-256 |
|---|---:|---|
| Metered WASM | 59,621,439 | 57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7 |
| Python ZIP | 17,167,873 | 0de7855f5eee7fd9ea4c7bdefccd970d0a3b60b53079126ffdcfaf61b81a752d |
| Stripped input WASM, not runnable through LX | 62,156,145 | e307749493b2b4787940203edf423f7f6ee1edb705c803eb60a2414dfb0cbd2e |
| Complete flat WAT before meter, regenerable scratch | 1,025,924,144 | 7dd63f119d37534cb468115d223bf13bdb5a10968d85d10776c282ac21fb4ac7 |

The approved shared meter SHA dfa8486d4f0791785d2780ef9e69b8fdbce362990628bcf67a0be9858dc9ae21 reproduced the entire prior 58,690,444-byte accepted HiGHS module SHA f21e0d1d0ce6b40c1ffdb7c725009c1d747f3b1ff5dfd314b8d86a4e12e9604d, passing byte comparison and actual WABT validation first. The new artifact instruments 65,859 functions and 105,192 loop headers; the binary parser independently confirms 65,860 defined functions including the meter helper. The local binary size remained below 64 MiB. No code was allowed to execute without the original fuel semantics.

The isolated native build preserved all 136 previous mappings including already-installed genuine uarray, adding only scipy.fft._duccfft.pyduccfft (SHA 68c7184ba9e3cb4d24ee31cec6f7f924fe21c8db60e4c38f5ef02dbc9449e565). The weak duplicate check covered 163 archives with 0 unreviewed and 0 stale, and strict linker warnings were fatal. The new ZIP keeps all 2,670 preceding member contents unchanged, adding 14 unmodified official FFT Python files and the two retained license notices. Genuine SciPy dispatch changes no LP options.

## Reproduction / record

The build recipe takes the same pinned local CPython+WASI objects, archived registry and toolchain as the previous linked wave, and adds only the compiler outputs listed in relink.py. Keep the old registry and prior metered candidate pinned. pack.py uses the unchanged prior ZIP and the official SciPy 1.18.1 hashed source tar. Both exact resulting gzip assets are here for root use; inflation was checked against the recorded expanded hashes.

meter-shared-proof.sh and meter-shared-serial.sh are exact observed shell records. A clean reproduction need not repeat the failed initial metering or pipe. Prove prior byte parity, generate complete FFT WAT with pinned WABT, require the full WAT hash above, apply the shared meter to the file, remove only the regenerable raw intermediate, assemble and WABT-validate, and require the final exact WASM hash and size. Only then use verify_candidate.mjs for the original fixture if a new run is actually needed. The application worker is still only a local archived qualification.

The pre-proof whole-file meter was killed (stage exit 137), a pipe later ended mid-module, and both correctly produced no guest. The successful serial path used the same accepted fuel transform and got the first/only new guest. meter.log and partial-pipe-evidence.log preserve those pre-guest observations without counting them as solver runs.

The large compressed binaries named above are not committed. To use the portable ZIP recipe, run `python3 -IB pack.py "$BUILD_ROOT" "$EMPTY_OUTPUT_DIR" "$PINNED_PREVIOUS_ZIP_GZIP"`. The candidate gzip files must be produced from the pinned inputs, not assumed to be in the checkout.
