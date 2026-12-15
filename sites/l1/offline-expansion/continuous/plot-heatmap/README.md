# Heat diffusion to a PNG in LX

**PASS on one local WASI call.** NumPy 2.5.4 computed the grid.
Matplotlib 3.11.2 (Agg) drew the 104 × 88 PNG, and Pillow 13.0.0
read it back. All 9,152 pixels matched an independent walk calculation.
The conserved numerator was 12,288 (total heat 3); peak 1,358 / 4,096.

| Measure | Observed |
| --- | --- |
| Saved guest stdout | 1,105 bytes, SHA-256 `c04e138a0b181250f6f2a27d8fa190028a3575e1969bad0386a3d72af7555d5d` |
| PNG | 609 bytes, SHA-256 `269485f17fe8a97ccc51fbc1453d4264821803cad4269d051894860e7b4aca23` |
| Decoded RGBA | 36,608 bytes, SHA-256 `57cdbe9a61848bbb445a3ca5a699b12e8d08676a754f6ff6aeec4a31f1817f43` |
| Fuel | 377,837,767 of 650,000,000 |
| Time inside the call, excluding WASM compilation | 2,901.758 ms |
| Exit | 0, observed stop, empty stderr, no termination fault |

The 96 MiB linear memory maximum and 4,000/2,000-byte stdout/stderr
bounds are **caps**, not peak-usage measurements. A separate host render
(Matplotlib 3.10.8, NumPy 2.3.5, Pillow 13.0.0) produced different PNG
bytes but the same decoded RGBA digest.

**Scope:** one archived, local CPython 3.15.2 WASI v56 test, not a hosted
Sites result. No GUI, installation, network or external compute is needed
inside the guest. This does not certify arbitrary chart types, image codecs
or distributed packages. The historical [Agg canary](../../../../../recovery/v43/matplotlib-canary.py)
used a different line plot. This example computes a field rather than
reusing that plot or its saved results.

## Verify from the repository

Run `python3 -IB verify.py` beside the [terminal record](terminal.json).
It reads the PNG from the saved stdout and needs only the Python standard
library. This is verification, **not** another guest invocation.

- [Guest](render.py): two impulses of strength 1 and 2 start at (column, row)
  (5, 4) and (7, 6) on a 13 by 11 grid. Four steps keep half the heat in
  place and send one eighth to each neighbour. The stencil does not reach
  beyond the grid. Integer numerators over 8⁴ avoid roundoff. Agg maps six
  bands to 8 by 8 pixel tiles. Pillow decodes the PNG and checks the entire
  RGBA buffer against Agg.
- [Independent verifier](verify.py): enumerate all 5⁴ weighted walks for
  both impulses. Decode the PNG chunks, CRCs, zlib stream and scanline
  predictors without importing NumPy, Pillow or Matplotlib. Compare every
  channel against that separate calculation. The oracle is fixture-specific,
  not a general PNG decoder.

## Exact optional reconstruction

This repository does **not** supply every binary. Use the public archive
fragments from [b52837ac](https://github.com/Unjuno/Lx/tree/b52837ac3af247c7bcf831ee0daf27d84870f345/recovery)
and independently retained, authorized inputs. As in the
[historical recovery](../../native-kmeans/pairing/ARCHIVE-RECOVERY.md),
the original v39 gzip and v56 tail are necessary. The [recovery helper](recover.py)
checks 22 v41 fragments, the first 14 v43 Python fragments, seven font
fragments, both v56 gzip parts, all ZIP CRCs and the plot-asset layout.
No package substitution, installer or remote job is used.

| Input | SHA-256 |
| --- | --- |
| v39 base gzip | `f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720` |
| v56 compressed tail | `c2acc384990c4fe46486acd2a58cbadfcf05c1c78456d851f16f287a4f8ad77e` |
| Metered WASM | `03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652` |
| v56 raw ZIP | `b318959a4af86e1dff1c9575d342e1b1107d670ad8e53d0395bc27a079f4c811` |
| Plot assets | `4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776` |

```sh
# Python with zstandard 0.25.0 and an unused ASSETS path.
python3 -IB recover.py "$CHECKOUT/recovery" "$V39_GZIP" "$V56_TAIL" "$ASSETS"
# Pinned site-wasi-runtime.mjs and shim/ in LOADER_DIR. Node 24.24.0.
node run.mjs "$LOADER_DIR" "$METERED_WASM" "$ASSETS" --verify-only
```

The loader, shim inventory, manifest and source pins are checked by
[run.mjs](run.mjs). Only for a separately authorized **new** experiment,
use `--run "$JOURNAL"` instead of `--verify-only` with an empty, private
directory (mode 0700). It writes `started.json` before the call and
`terminal.json` on return. If a start lacks a terminal, do not retry.
To check that new output, place a copy of `verify.py` and `render.py`
next to its terminal; never overwrite the archived evidence.
