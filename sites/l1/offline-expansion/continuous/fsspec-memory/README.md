# fsspec 2026.9.0 memory-only range reads

The exact upstream source, not a Linux wheel, ran under archived offline LX WASI. The controlled binary tile returned six sensor readings with exact total 27 and mean 4.5, the expected range and seek row, EOF and all six expected invalid-input refusals. The clean one-shot guest used 283,901,774 ticks; stdout exactly matched the host. Verify the [saved terminal](terminal.json) without replay: `python3 -IB verify.py`.

Only the `memory://` filesystem was exercised. No real disk, network, external service, broad fsspec parity, or Sites deployment. Source lock is [here](source-pins.json); upstream ZIP not distributed.
