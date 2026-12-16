# Original ASE spin-resolved Gaussian density of states

Genuine ASE 3.25.0 `SinglePointDFTCalculator`, `arrays_to_kpoints`,
and `DOS` postprocess fixed electronic levels. Two k-points, two spins,
two bands, unequal k-point weights and two Fermi shifts exercise
the real DOS path. The input levels are declared data; **no DFT or
electronic-structure solver is invoked and there is no material prediction**.
The Gaussian path only is checked, not linear tetrahedron integration.

Nine sampled energies for each of two spin rows and their sum agree
with direct Gaussian sums within 2.169e-19 states/eV. ASE supplies the
density on 1,025 points from -5 through +5 eV. SciPy trapezoid moments
match independent infinite-window Gaussian-moment identities within
1.111e-16 in their corresponding units. The moment order is
zeroth, first, second:

| Row | M0 | M1 | M2 |
| --- | ---: | ---: | ---: |
| Spin up | 2 | -0.05 | 1.38 |
| Spin down | 2 | 0.175 | 1.4525 |
| Total | 4 | 0.125 | 2.8325 |

The initial guest stopped during genuine calculator import because
the HOME directory was unset. The distinct successful candidate only
sets `HOME=/work` and an absent `ASE_CONFIG_PATH=/work/ase-disabled.ini`
inside the guest; it uses the existing read-only project mount. The
fixture, wheel, numerical code, permissions and caps did not change.
Both exact START/terminal pairs are included. The corrected job ran
once (observed stop, exit 0, two equal read-only recoveries), 457,571,430
of 650M fuel, 96 MiB cap, 3.237 s. No binaries or Sites changes.

`python pack.py >dos.json` reconstructs the exact input archive.
Read-only verification of the completed result, without starting a guest:

```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"], end="")' > recovered.json
node oracle.mjs recovered.json
```

Project: `0364fc0df544803f704b50b17cdab47828d4a6c007ef701f54b292fe9ea5002d`.
START: `ffb2344271f008a70faedecaed56230c4601f16dcb77eb9e019c40e8b9001a27`.
Terminal: `53654757cdd95d55685d6e01a0410837ea8ea89fb8265422446fa8f42f3934cc`.
Stdout: `1549c1e4e0e0ffdd505c3704254f1ead05e2c8ffed7874187a4d3f6d0d449edb`.
