# LX archived WASI: Munkres 1.1.4 assignment

This runs the actual `munkres.Munkres.compute` API from
[official release-1.1.4 source](https://github.com/bmc/munkres/commit/ac8af9e3b6093e4be8e3935829bc7d7fc45a84d2)
in archived CPython 3.15.2/WASI. The existing LX pinned wheel
(7,015 B, SHA-256
`6b01867d4a8480d865aea2326e4b8f7c46431e9e55b4a2e32d989307d7bced2a`)
could not be retrieved from its CDN in this session. The tested source
archive is a distinct, unchanged tagged implementation, not that wheel
or the original repackaged wheel digest.

## Costs and independently enumerated optima

| Case | Cost matrix | Guest assignment (zero-based rows, columns) | Minimum cost |
| --- | --- | --- | ---: |
| Legacy square | `[[9,2,7],[6,4,3],[5,8,1]]` | `[(0,1),(1,0),(2,2)]` | 9 |
| Wide | `[[4,1,3],[2,0,5]]` | `[(0,1),(1,0)]` | 3 |
| Tall | `[[4,2],[1,0],[3,5]]` | `[(1,1),(2,0)]` | 3 |

The oracle enumerates all row combinations and column permutations of
cardinality `min(rows, columns)`, scoring the original matrix rather
than a padded variant. The square optimum is unique. Wide also admits
`[(0,2),(1,1)]`; tall also admits `[(0,1),(1,0)]`. The same guest
picked the reported assignment twice on each input, without mutating
the input matrix. The verifier accepts any independently proven
co-optimum: no general or lexicographic tie-breaking guarantee is made.

## Reproduce

Export the three byte-verified paths in [source-lock.json](source-lock.json)
at exact `bmc/munkres@ac8af9e3b6093e4be8e3935829bc7d7fc45a84d2` into
`$MUNKRES_SOURCE`. The isolated builder packages the original module
and license; setup is neither included nor run. It never installs
or downloads anything.

```sh
python3 -I -S -B prepare_source.py "$MUNKRES_SOURCE" "$NEW_SOURCE_ZIP" &&
node verify.mjs "$ARCHIVED_PREFLIGHT" "$NEW_SOURCE_ZIP"
```

Two source ZIP builds reproduced exactly **20,231 B**, SHA-256
`dda7f106dbffefa6043469fadcf617366d0b5447ff31442b251bdee854120fa9`.
One measured guest run produced **320 B** stdout, SHA-256
`4ee4d49710c812a3d1ea42a70f53a3d170560f2274265fb6a84c152166db3574`,
exit 0, empty stderr, no trap, 50,637,448 fuel and 1,621 ms.

This qualifies only these finite-integer fixed cases. It does not test
forbidden edges, ragged input, scaling, an official wheel import, or
current hosted dependency transfer. No Site calls were made.
