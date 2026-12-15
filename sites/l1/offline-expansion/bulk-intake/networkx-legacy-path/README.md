# LX archived WASI: NetworkX 3.7 path graph

This reproduces the saved LX batch's legacy operation
`nx.shortest_path_length(nx.path_graph(4), 0, 3)` using actual NetworkX
3.7 in the read-only archived CPython 3.15.2/WASI runtime, not a replacement
graph implementation. Input vertices are 0–3 with the three undirected
edges 0–1, 1–2, 2–3. The expected and observed path is **[0, 1, 2, 3]**,
length **3**. Removing 1–2 must raise **NetworkXNoPath**.

## Reproduce

Use the restored original archived LX inputs, outside Git:

| Input | Bytes | SHA-256 |
| --- | ---: | --- |
| `networkx-3.7-py3-none-any.whl` | 2,142,205 | `e3fd2c13a7814cee3746340d8d7f8598a67f16a58bf47fb7f8793fab6efca1b0` |
| `research-integrated-batch.zip.gz` | 16,527,849 | `89133e50063713f3ac4c741daf9aad7da5dc372e15dad8f28c4e2e9c080b6503` |
| decompressed ZIP, mounted as `python315.zip` | 16,757,400 | `a6d036aba55ba3b02d0d2ecfc75b28c97bddf70dc0aa87d47d539a0b61bb8e37` |

```sh
python3 -I -S -B verify_archive.py "$PINNED_NETWORKX_WHEEL" "$ARCHIVED_BATCH_GZIP" &&
node verify.mjs "$ARCHIVED_PREFLIGHT" "$ARCHIVED_BATCH_GZIP"
```

The first command verifies archive/wheel identity; it never installs or
imports the wheel. The full archived stack retains 295 NetworkX members,
294 byte-identical to the pinned wheel. Its only retained member differing
from the wheel is `networkx/utils/decorators.py`, whose earlier compatibility
patch loads `bz2` lazily so graph-only use does not require that optional
capability at import time. Tests and wheel RECORD are not retained in the
archived package. The guest checks the actual module and distribution
versions and the expected ZIP import origin.

Observed stdout **102 B**, SHA-256
`68178f9010205baee6315f7f310b074cec7c551e004dc98e787fb88f298bfec7`,
exit 0, empty stderr, no trap; one measured run consumed 424,036,385 fuel
and took 4,152 ms. The values and bytes are acceptance criteria, not
deterministic timing or fuel. No dependency blocks this bounded graph
operation. This does not qualify compressed file I/O, atlas loading,
optional plotting/array backends, direct stock-wheel import, a small
per-job dependency bundle, or the current hosted runtime.
