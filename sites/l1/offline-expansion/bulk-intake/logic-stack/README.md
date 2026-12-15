# Legacy symbolic reasoning on LX: pinned source closure

The missing **cons 0.4.7** and **miniKanren 1.0.5** source closures were
recovered byte-for-byte from the public GitHub Contents of their exact
release commits, without needing a full Git transport. Each selected
member is pinned by both its Git blob ID and SHA-256. No wheel was used.

| Distribution | Source version | Verified input of this stack |
| --- | --- | --- |
| cons | 0.4.7 | official `v0.4.7`, commit `9189904439f9aa1220139f9ee3fffb432996f29a`; original LGPL text retained |
| miniKanren | 1.0.5 | official `v1.0.5`, commit `48cc456d19e15754df697713365c20c45ec45e91`; original BSD text retained |
| etuples | 0.3.10 | unchanged prior symbolic-source ZIP, official commit `04ebce26e9f2f3c13300bed81e183ac0bd92a7ed` |
| logical-unification | 0.4.7 | unchanged prior symbolic-source ZIP, official commit `e9dc56fcb8db53c36c27116982b1b85d2e1f974f` |
| multipledispatch | 1.0.0 | unchanged dependency ZIP for release commit `f91547f9936e5ed368ab151c1060ee7cfe67ab79` |
| toolz | 1.2.0 | known source ZIP rebuilt to its exact earlier digest, release `451af60dec590a6010e2babdbf391ea8f815122f` |
| typing_extensions | 4.16.0 | known source ZIP rebuilt to its exact earlier digest, release `f29cd28d8ed7642cafb1d18daf5aa41be6a5c0aa` |

Exact source members, metadata blob IDs, and earlier archive digests are in
[source-lock.json](source-lock.json). The pinned multipledispatch release's
imported module contains a stale 0.6.0 version string; the archive provenance
pins the upstream distribution release 1.0.0, not that attribute.

## Rebuild

Start from a reviewed LX checkout containing this directory. Export the
`members[].source` and any `metadata_source.source` paths from each lock's
exact public GitHub repo and commit under a private
`SOURCES/<name>/<original path>` directory. Existing Git checkouts or
GitHub Contents of the pinned commit are both suitable. Supply the three
earlier symbolic ZIPs (etuples, logical-unification and multipledispatch)
from the sibling `symbolic-source-batch` recipe under `PRIOR_ZIPS`.
The tool rehashes them before using any bytes. It independently rebuilds
toolz and typing_extensions to their recorded prior ZIP digests.

```sh
GROUP=/absolute/path/to/checkout/sites/l1/offline-expansion/bulk-intake/logic-stack
python3 -I -S -B "$GROUP/prepare_stack.py" "$SOURCES" "$PRIOR_ZIPS" "$NEW_OUTPUT" \
  > prepared.json
node "$GROUP/verify_archived_wasi.mjs" "$NEW_OUTPUT" "$ARCHIVED_PREFLIGHT_DIR"
```

Missing or modified material yields a package-level failure and no combined
ZIP. In a deliberate negative, removing typing_extensions withheld the
closure while leaving separately prepared cons, miniKanren and toolz archives
byte-identical. Nothing is installed, compiled, or fetched by the packager.
A repeat build reproduced all five generated ZIPs. The fixed closure is
**133,518 B**, 62 members, SHA-256
`a4bafb01d145a3b2dd2e39c5af9d81003e1b9b8ebd8ce4a1739d1c24bcda2a0f`.
It is one import ZIP, not one official wheel; do not store generated ZIPs or
vendor source copies in the LX repository.

Five packages refer to distribution identity through `importlib.metadata`.
The first exact-source run raised `PackageNotFoundError` for toolz's lazy
version lookup. The final closure adds only minimal identity/requirements
metadata derived from the verified project files and release tags. It
does not change any Python package source file or the three prior ZIPs.
CPython 3.15.2 supports the direct `collections.abc.ByteString` import
used by cons. This may need separate review before Python 3.17, for which
[Python documents planned removal](https://docs.python.org/3.15/deprecations/#pending-removal-in-python-3-17).

## Selected operation

A finite miniKanren join selects active wind observations from five
synthetic records, alongside an independent enumeration oracle. Exact
bindings are **north → 2, south → 4**; the contradictory conjunction yields
**[]**. Separate checks reuse a repeated variable in unification (consistent
value **7**, conflicting value refused), verify the cons tail **[2, 3]** and
evaluate an etuples addition to **6**.

The seven imports were checked to originate in this exact closure. Both
host Python and the actual archived local CPython 3.15.2/WASI matched the
expected 148 stdout bytes, SHA-256
`6d41c8bc930c2957a24404bf8730a7b93d9c15c05bf151072f78b6e299ce57ce`.
The archived WASI run used **179,422,389 fuel**, exit 0, empty stderr.
There are no remaining execution blockers for this bounded archived
query. This does not establish every API, a hosted dependency transfer,
wheel identity, or a deployment.
