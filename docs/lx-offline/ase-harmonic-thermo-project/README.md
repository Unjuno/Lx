# Original ASE harmonic thermochemistry

Verified ASE 3.25.0 public `HarmonicThermo` on three supplied mode
energies (0.018, 0.046 and 0.093 eV) and a declared potential energy
(-0.225 eV). This is harmonic thermochemical postprocessing only:
no measured material, electronic solver, or vibration eigensolver
is used. No runtime, binary or hosted Sites change.

| Temperature (K) | Internal energy (eV) | Entropy (eV/K) | Helmholtz energy (eV) |
| --- | ---: | ---: | ---: |
| 30 | -0.1464829455482192 | 6.50087146367e-7 | -0.1465024481626102 |
| 160 | -0.1380014334939054 | 8.35802509437e-5 | -0.1513742736448930 |
| 350 | -0.1071933106424733 | 2.06408047367e-4 | -0.1794361272209282 |
| 715 | -0.0256085463270249 | 3.64283316928e-4 | -0.2860711179304296 |

Zero-point energy is 0.0785 eV. The independent oracle enumerates
oscillator levels (256 then 512 per mode for convergence) and uses
normalized Boltzmann weights with the release's CODATA 2014
Boltzmann constant in eV/K. Maximum discrepancies in U/S/F were
2.776e-17 eV, 2.169e-19 eV/K and 5.552e-17 eV. The derivative
`-dF/dT` at every temperature agrees with S to 7.296e-12 eV/K
using ±0.05 K, and `F=U-TS` is checked independently.

Ordinary local project: one claim, exit 0/stop observed, two equal
read-only result recoveries. Guest fuel 444,015,001 of 650M, cap 96 MiB,
3.377 seconds. `python pack.py >thermo.json` rebuilds the input archive.
Recheck the retained result without launching a guest:

```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"], end="")' > recovered.json
node oracle.mjs recovered.json
```

Project: `7fd4f39320ac5690f2b47dcc0fac3f1644d3be5041ad1a70c2d99938be2780f1`.
START: `ffe058d2710fe10735a646df66365a0d895f9f3044b517107ee2955488863913`.
Terminal: `2ede921a9e7af7fd5469e4b92f6b213419514d4e2539f9d487668958ba3cc013`.
Stdout: `ae5a863f83ad3cfc990a05738b27b2bc5341dcefda66e0065c54a1f2b1ac71a5`.
