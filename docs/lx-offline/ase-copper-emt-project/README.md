# Periodic copper EMT on ordinary offline LX

The official ASE 3.25.0 wheel and the retained native SciPy cKDTree pairing
from [the argon proof](../ase-argon-project/) run the upstream public
`Atoms` and `EMT(directory="/work")` API on two periodic, one-atom FCC
copper primitive cells. This exercises the legacy Cu/EMT workflow class;
it is not a claim of identical historical output, general ASE support,
a validated defect model, or hosted Sites execution.

| Lattice (Å) | Energy (eV) | Diagonal stress (eV/Å³) | Neighbor count (oracle) |
| --- | --- | --- | --- |
| 3.55 | -0.001464928928639253 | -0.0301286894916665 | 78 |
| 3.72 | 0.044202946902666795 | 0.0717045313970081 | 54 |

Both structures and volumes matched exactly. The separate FCC shell sum,
derived using the upstream Cu parameters but not importing ASE or SciPy,
and the centered isotropic-strain derivative agreed with the guest:
maximum differences 5.052e-15 eV, 4.534e-15 eV/Å (force expected zero by
inversion), and 4.652e-10 eV/Å³. Both results include the full Voigt
stress vector; shear vanishes by symmetry. Halving the oracle strain step
changed the stress by at most 2.70e-10 eV/Å³.

`python pack.py > copper.json` reconstructs the pinned project archive.
`node project.mjs WORKER_SOURCE copper --inspect LOADER_DIR NATIVE_WASM
PAIRED_ZIP FRESH_JOURNAL` performs a local ordinary-route admission without
instantiation. It submits then reads back a queued local job only.
The recorded, separately allocated run used the unchanged 96 MiB/650M
caps, read-only preopen and upstream wheel. Same-job durable records show
one claim, terminal stop, two equal read-only result fetches, 400,398,330
fuel, and exit 0 in 2.770 s. Do not continue or re-run after an uncertain
stop. No binaries, site configuration or runtime changes are included.

Recheck already recorded output with no guest execution:
```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"], end="")' > recovered.json
node oracle.mjs recovered.json
```

Project ZIP SHA-256: `8a118f14343556180bd117b7d5ec2577573b7b595d4ce543c1fe782801e1f425`.
START: `62e23266b7375886676a16e78c46409e972a8a511e63c996ee68d3a6d19541c1`.
Terminal: `16a52d7527b23b5de9d40ed22b5feec2b11ad2bcc6143be61d45f1d499aa8edf`.
Stdout: `a2ee2aa419c41936c0d609caa826843555474bc01d399ee02ad147d4350ed2cd`.
