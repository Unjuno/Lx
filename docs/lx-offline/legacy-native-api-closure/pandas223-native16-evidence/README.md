# Pandas 2.2.3 native evidence delta (review only)

This folder supplements, without changing, the existing [Native13 khash ownership recipe](../pandas223-khash-traced4/README.md). It records bounded observations from **CPython 3.13.18 / NumPy 2.2.6 / WASI SDK 34, wasm32-wasip1**, using stock Pandas v2.2.3 (commit `0691c5cf90477d3503834d983f69350f250a6ff7`) and Cython 3.0.12. It is not a new executable recipe, a package build, or a formal Site result. No new local tests or CI were run for this documentation change.

## Three additional genuine native roles

The three roles below were Cython-generated from genuine stock sources, measured by target dependency-only preprocessing (`-M`), then compiled with `-c` and checked independently against the same current object, ordered dependency rows, diagnostics, and canonical receipt. They do not modify the earlier khash derivative. The generated extension `tslibs.np_datetime` is distinct from the earlier vendored date C role `np_datetime`.

| Role | Raw object bytes | Selected evidence bytes | Target dependency rows | Compiler RC |
|---|---:|---:|---:|---:|
| tslibs.nattype | 446,717 | 511,848 | 234 | 0 |
| tslibs.np_datetime | 266,766 | 330,920 | 238 | 0 |
| tslibs.timezones | 482,197 | 553,062 | 235 | 0 |

The combined Native16 observations comprise 16 genuine RC0 objects (14,620,397 raw bytes), 15,520,441 selected evidence bytes, 3,561 target dependency rows, 64 unique strong definitions, no strong duplicates within these 16 objects, 1,805 undefined role-symbol rows (319 names, 82,542 references), and 11 genuine module initializers. All 490 newly introduced undefined role-symbol rows are classified against the selected prior provider inventory, including separately classified linker-managed rows. No unmatched row remains **among the selected candidate roster only**.

The selected inventory is not proof of archive-wide uniqueness, transitive native closure, DATA layout/initialization, dynamic or builtin registration, strict linking, import of the unmodified Pandas package, numerical parity, guest execution, or a Site case. Linker-managed symbols are classified separately. The 3.13/2.2 profile is not evidence of equivalence with CPython 3.15 or NumPy 2.5.

## Generated-source observations, not compiled objects

| Role | Generated C bytes | Cython dependency rows | Target -M | Independent current target -M | Target -c |
|---|---:|---:|---|---|---|
| tslibs.dtypes | 1,159,972 | 11 | RC0; 238 rows (author observed) | Pending | Not run |
| tslibs.conversion | 1,715,361 | 23 | RC0; 239 rows (author observed) | Pending | Not run |
| tslibs.base | 420,745 | 7 | RC0; 214 rows (author observed) | Pending | Not run |
| tslibs.ccalendar | 528,036 | 7 | RC0; 233 rows (author observed) | Pending | Not run |
| tslibs.parsing | 2,106,624 | 16 | Not run | Not applicable yet | Not run |
| tslibs.tzconversion | 1,681,223 | 13 | Not run | Not applicable yet | Not run |

The six Cython outputs were independently checked for exact current source-generation evidence, positive stock package markers, actual dependency paths and canonical receipts. The four eager target `-M` results are genuine author observations (924 rows total, RC0 each) but independent current dependency verification is pending. Do not use them as accepted target `-c` closure before that check. The two conversion roles have not yet undergone target `-M`; lexical include names are not preprocessor results.

## Next gates

1. Independently verify the existing eager4 target dependency outputs, then compile those exact unattempted roles.
2. Perform genuine target dependency-only measurement for parsing and tzconversion using the stock date/parser header candidates, then compile only if measured closure is established.
3. Complete the remaining stock native roles and pure package dependencies; resolve the transitive provider graph, registration, strict link and real runtime tests under separate approval.

See [evidence.json](evidence.json) for the structured observations. Formal Site increment: zero.
