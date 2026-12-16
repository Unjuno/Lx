# Original ASE Morse bond curve in ordinary offline LX

Genuine ASE 3.25.0 `MorsePotential` uses the same pinned wheel and
retained cKDTree runtime pairing as [ASE Argon](../ase-argon-project/).
This verifies the generic Morse model, not an empirically fitted argon
forcefield, full ASE functionality, or a hosted Sites release.

| Separation (Å) | Energy (eV) | Atom 1 axial force (eV/Å) |
| --- | --- | --- |
| 1.99 | -0.3999086381111685 | -0.018409763205357393 |
| 2.00 | -0.4 | 0 |
| 2.01 | -0.39991133826304687 | +0.017599687265465014 |
| 3.50 | -0.07987578103419456 | +0.11314827362834644 |
| 4.50 | -0.011452754214351664 | +0.03808777375000446 |
| 5.60 | 0 | 0 |

The second force was equal and opposite in each case; all transverse
force components were exactly zero. 4.50 Å is within the smooth switch,
and 5.60 Å is beyond the 5.40 Å cutoff. Independent energy values and
centered forces differ by at most 1.39e-17 eV and 1.39e-10 eV/Å.
Curvature at the minimum is 1.8 eV/Å² analytically; the three sampled
guest energies give 1.8002363 eV/Å² at 0.01 Å spacing. Result rows carry
the exact input separations, not a full atomic structure export.

The first attempt failed serialization *after* the six calculations:
the zero at cutoff was a NumPy int32, not accepted by the JSON encoder.
The distinct passing project converts only the returned energy scalar
to Python float at the output boundary. ASE, numerical input and
runtime configuration were not changed. Both exact START/terminal pairs
are included. The passing job observed one claim and stop, exit 0,
two equal read-only result recoveries, and 398,953,266 of 650M fuel
with the unchanged 96 MiB memory cap. One guest, no replay.

`python pack.py >morse.json` reconstructs the pinned input.
To verify the recovered result without running a guest:
```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"], end="")' > recovered.json
node oracle.mjs recovered.json
```

Project: `5253d40f49e409201bbbad1042455b7dabbe18f4857b5ab92559b11d48a0b36e`.
START: `0d104da728e19d45c26ebec38c0e1fa398d7f42e5d3887eec8e70c6782431082`.
Terminal: `6569f3ddae36f334f3768aa1c57eaf19819555d43018c9afc391d370952f107a`.
Stdout: `ebe39e5ba5e62a32884778f88e67c0a15dcc2e7fd1a9fb6cbe10025df1c88bdd`.
