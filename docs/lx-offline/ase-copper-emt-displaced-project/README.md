# Displaced two-site copper EMT in ordinary offline LX

The exact ASE 3.25.0 wheel and validated SciPy cKDTree pairing from
[Cu/EMT](../ase-copper-emt-project/) run the upstream public EMT API with
the existing read-only project directory. A periodic FCC primitive cell
is doubled along one lattice vector. The second atom is shifted
(+0.07, -0.04, +0.03) Å within the fixed cell. One job compares perfect
and displaced geometries; this is a fixed-cell displacement test, not a
full equation of state, relaxed defect calculation or hosted Sites test.

The recorded run used one claim, exited successfully, and returned the
same result twice through the read-only result route. Exact START and
terminal are included. Under the unchanged 96 MiB / 650M fuel limits,
it used 399,368,563 fuel and took 2.775 seconds. Both geometries were
exactly recovered. Displacement increased energy by 0.0129398043513 eV.
Forces on the two atoms were opposite, the first about
(+0.28914745, -0.24276837, -0.12652089) eV/Å. The xy shear was
+0.00314674818 eV/Å³.

A separate no-ASE lattice sum explicitly enumerates periodic images and
evaluates the mono-element EMT energy. Converged Cartesian finite
differences and symmetric affine strain provide the force and stress
oracle. The maximum error was 1.384e-14 eV for energy, 8.553e-10 eV/Å
for force, and 1.428e-10 eV/Å³ for stress. The oracle verifies 78
neighbors per site with two image bounds and checks translation
invariance. No package or WASI change was needed.

`python pack.py > displaced.json` regenerates the input; the pinned
admission describes a local conditional-storage seam, not a live request.
No new run is needed to check the recovered result:
```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"], end="")' > recovered.json
node oracle.mjs recovered.json
```

Project ZIP SHA-256: `cc0e8772171e304732a6b4b89954f34444940ec7c35e1aac08879ed9a3529b98`.
START: `1eae9dfe4b95f1ad59339576518592f24e5b9a1ae6c2a6cb69db599d16199799`.
Terminal: `68208c011a3835b45044e4002befb4cc4718a3ffbf8a2c360d7312544d8ce954`.
Stdout: `9cfc9082443fa25c5c920f3ffc8a1bb73f00d64e264671e604863a2676b215fa`.
