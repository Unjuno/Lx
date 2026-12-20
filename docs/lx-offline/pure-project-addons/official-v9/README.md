# Four optional LX profiles from pinned official wheels

These profiles use the existing offline v43 WASI runner. They do not extend
the default runtime or add old Linux or production Sites acceptance.

- svgelements 1.9.6: document transforms and exact shape bounds.
- multimethod 1.12: typed scalar/vector dispatch and inherited cache.
- webcolors 24.8.0: CSS3 names, aliases and hex.
- python-dotenv 1.2.2: two explicit synthetic settings streams, with no disk
  discovery, ambient expansion or environment mutation.

`wheel-lock.json` pins four official wheel containers (185,630 bytes in total),
the selected RECORD leaves and licenses, original authored source, and every
expected Project ZIP. Packing uses the unchanged official-wheel gate in the
parent directory. The first two source packages use deflate 6; the CSS and
dotenv profiles use deflate 9 to match the accepted byte streams. The packer
refuses substitution or revision drift before creating any case output.

```sh
python3 -SIB docs/lx-offline/pure-project-addons/official-v9/pack_four.py \
  NEW_LOCAL_CASES_DIR --wheels EXACT_FOUR_LOCAL_WHEELS_DIR
```

The resulting cases can be passed individually to the existing
`run_pure_case.mjs` with the fixed v43 ODE materials. The run proof retains a
normal termination and compares one saved result in two separate processes.
The bounded CI report exposes only the predetermined synthetic outputs and
digests, without archive identifiers or private logs.
