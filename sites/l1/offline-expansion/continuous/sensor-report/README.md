# Jinja2 and MarkupSafe sensor report

One archived offline LX WASI call rendered a synthetic sensor dataset. The independently specified report checks means 16 and 4, ranges 8 and 6, and escaping of tags, ampersands, and quotes. Exit 0, empty stderr, 131,921,881 fuel ticks. Versions are attributed to the exact pinned donor (Jinja2 3.1.6 and MarkupSafe 3.0.4), not reported dynamically by the fixture. No hosted claim or new WASM package distribution.

Validate the saved [terminal record](lx-result.json) without a guest: `python3 -IB verify.py lx-result.json`. See also the [attempt journal](lx-attempt.json) and the [runner](run.mjs) for caps and donor hashes. The failed earlier time/depth batch and this trial were not replayed.
