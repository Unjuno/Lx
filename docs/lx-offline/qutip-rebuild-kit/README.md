# Rebuild the verified offline LX QuTiP profile

This text recipe takes the original [QuTiP 5.2.0 source tree](https://github.com/qutip/qutip/tree/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077) and the retained WASI CPython/NumPy/SciPy build tree. It stages the actual numerical implementation, not a substitute. It does not deploy or distribute runtime binaries.

The warm rebuild needs the pinned LX donor's relocatable objects, archives, link log and toolchain, not just the old metered executable. Recovering the v38 release executable/ZIP alone does **not** recover its native object tree. The 96 source-file Git blobs and the donor archive/link inputs are checked before staging. Binary hashes from the earlier run are evidence, not a promise of byte-for-byte relinks in different build environments.

## Stage only

From this directory, set these paths:

- `LX_BUILD`: retained LX CPython/NumPy/SciPy cross-build directory.
- `QUTIP_SRC`: upstream checkout at the exact pinned commit.
- `SESSION`: a new private directory on a durable work volume.
- `WASI_WORK`: LX workspace containing the pinned WABT toolchain and `l1-scipy-ode.metered.wasm`.
- `LX_METER`: the original LX WASI meter script.
- `LX_LOADER`: directory containing the archived loader and its pinned shim.

```sh
export PYTHONPATH="$(cd ../qutip-compact && pwd)"
python3 -B ../qutip-compact/reconstruct.py "$LX_BUILD" "$QUTIP_SRC"
python3 -B prepare.py "$LX_BUILD" "$QUTIP_SRC" "$SESSION" source-lock.json
sha256sum "$SESSION/python315.zip"
```

The verified stage-only regeneration reproduced `93becd92517c11ed97008928a6914ed9d8a3b963bd211e82923edc7e9d524590` exactly. Both WASI guards are applied directly; the recipe does not replay the historically blocked startup tests.

## Optional fresh, authorized phases

Independently reconcile all prior attempts before each native/guest phase.
Do not use a fresh directory to hide unresolved work. The commands refuse
to overwrite phase journals.

```sh
python3 -B compile_public.py "$LX_BUILD" "$SESSION" --reconciled-new-compile
python3 -B link_public.py "$LX_BUILD" "$SESSION" "$WASI_WORK" "$LX_METER" --fresh-link
node run_legacy.mjs "$LX_LOADER" "$WASI_WORK/l1-scipy-ode.metered.wasm" "$SESSION" \
  ../qutip-public-sesolve/fixture.py --inspect
```

Admission does not execute the guest. To run one subsequently approved case,
use `--fresh-guest` instead of `--inspect`. The original LX caps are unchanged.
The successful historical guest and analytic reference remain separately
verifiable in [qutip-public-sesolve](../qutip-public-sesolve/).

The successful full native WASM was built from the retained donor in the
recorded run. A clean-executor native rebuild from only public release
artifacts is unverified. This directory contains source and checks only.
