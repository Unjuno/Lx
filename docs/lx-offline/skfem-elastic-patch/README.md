# Original scikit-fem affine plane-strain elasticity in ordinary LX

This is a linear elastic patch test, not a material-specific prediction or
full scikit-fem validation. The original scikit-fem 11.0.0 public
`ElementVector(ElementTriP1())`, `linear_elasticity`, `condense`,
and `solve` produce the solution on eight triangles, nine nodes, with
two free degrees of freedom. Each displacement and nodal reaction
component and each element stress component agree with the exact
rational reference. Using consistent fixture units:

- Stress is `[[33/200, 7/400], [7/400, 87/400]]`.
- Total strain energy is `367/80000`.
- Max absolute differences are 3.47e-18 (displacement), 2.09e-17
  (reactions), 5.56e-17 (stress), and 8.68e-19 (energy).
- Boundary reactions are integrated independently as constant facet
  traction weighted by linear boundary basis traces. The signed resultant
  is zero and the nodal work is twice the strain energy.

## Authentic, scoped dependencies

The exact [PyPI 11.0.0 wheel](https://pypi.org/project/scikit-fem/11.0.0/)
is 165,109 bytes with SHA-256
`cc9f2f2ab0f608f228a72f1eb53e0efb93c900991aad0ca355d9355b5034fe5f`.
Each of the 118 retained Python files and original BSD-3-Clause notice
matches both the wheel's RECORD and upstream scikit-fem tag commit
[`f598e787…`](https://github.com/kinnala/scikit-fem/tree/f598e787feadcc63f077e41bf95d93a784f6c172).
The host-traced closure is checked in. The reduced archive reproducibly
gives the same scientific result as the full wheel on host, and its
actual LX stdout is byte-identical to the reduced host baseline.
`LICENSE.txt` is only a filename change from the unchanged license bytes.
No upstream Python file was patched. The original internal
`__version__` returns `unknown` without extensionless dist-info metadata,
so the wrapper verifies the dependency zip digest and module origin; it
does not spoof metadata. The old larger Poisson bundle is not this one.

Run `python pack-deps.py WHEEL source-manifest.json host-scikit-closure.json
dependencies.zip` then `python pack-project.py`. In Python 3.12.16 / zlib
1.4 the scoped dependency ZIP has 119 entries, 127,257 bytes, and SHA-256
`03eae70e883ce797a009e48ca7211bd50b29570018e46b1ffead528e193c0a4e`.
It and the two-member project passed the unmodified ordinary runner's
Python validator. No member count, file-type, or resource limit changed.

## Evidence

The unchanged retained v35 pairing uses original native WASM
`fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096`
and stdlib ZIP
`ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db`.
`node admit.mjs WORKER_SOURCE RUNTIME_DIR` uploads both fixed bundles
to an in-process storage seam, queues and reads back the same job, with
zero guest calls and no continuation path. The executed job observed
one claim and stop, exit 0, two equal read-only recoveries, 409,445,613
of 650M fuel, 96 MiB cap, and 3.291 seconds. No WASM/ZIP is committed.
No Sites changes or hosted deployment are claimed.

Recheck the retained result without invoking a guest:
```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"], end="")' > recovered.json
python oracle.py recovered.json
```

Project: `d24c69896bb788093b926bde57ae0a4da809649c919cb938aa46bdb665b76633`.
START: `56d4b9b7694c000988f725a433957583ef26893c99940b68a9ecbdaceb671653`.
Terminal: `59aae75597b629e8629f26566586a9c47dda97eeae57fdda417a2c86a1195ec4`.
Stdout: `1a208dade079aa3f4fb6d9f0970d4a7268f5b29db03c024a17ae233cf38fe80e`.
