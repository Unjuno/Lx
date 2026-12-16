# Original ASE EMT: fixed-volume FCC copper shear response

This is an original ASE 3.25.0 **EMT model prediction, not an empirical
copper measurement** or a full elastic tensor. It extends the earlier
[periodic Cu/EMT workflow](../ase-copper-emt-project/) using the same
official wheel and retained WASI runtime. One primitive periodic cell,
with a=3.589825591 Å chosen by independent EMT lattice-pressure
root-finding, receives simple xy shear at zero, ±0.010 and ±0.005.
All five cells, energies and stresses were independently checked.
The unstrained stress is near zero and forces vanish to approximately
9e-15 eV/Å by periodic inversion symmetry.

| Estimate (eV/Å³) | ±0.010 | ±0.005 | Extrapolated |
| --- | ---: | ---: | ---: |
| Energy curvature divided by cell volume | 0.561240883028 | 0.561161236109 | 0.561134687135 |
| xy stress derivative | 0.561347130601 | 0.561187772210 | 0.561134652746 |

With engineering shear g in x'=x+g y, E''(g)/V and dσxy/dg
both give C44 in the zero-strain limit. Symmetric differences and
Richardson extrapolation produced an estimated ~89.90 GPa.
The independently enumerated FCC lattice-energy reference gave
0.561134687214 and 0.561134644185 eV/Å³ respectively.
Maximum guest-to-oracle differences were 1.414e-14 eV in energies
and 5.322e-11 eV/Å³ in xy stress. All five volumes match to rounding;
no material or lab extrapolation is claimed.

The ordinary local project route passed once and recorded one claim,
exit 0, observed stop, and two equal read-only result recoveries
(405,234,285 of 650M fuel, 96 MiB cap, 2.699 s).
`python pack.py >shear.json` reconstructs the exact input.
Numerical verification without another guest:
```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"], end="")' > recovered.json
node oracle.mjs recovered.json
```

Project: `14ffb4f59cda3bdda0c3fee094ac16eb6f0bbc585234ec328c35b3267bee02e9`.
START: `804c5541d0e77ccbe2298afd03d3bdff94e3cb572e0bc9b3e8270b7bddf51195`.
Terminal: `3260fe69ccce45731e2f3775532e04c366b582795829f0b929d10f2821301ebc`.
Stdout: `775f473a8df469d9231cb7f30aa0e2edcfb28f84488e9cb204ad77b74485bd20`.
No binaries, permissions, or Sites changed.
