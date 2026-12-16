# LX offline ASE argon data-only fixture

**Independent reference and project source only.** No ASE guest ran and no
runtime, native library, GitHub binary or Sites change is included.

The project is intended to use genuine ASE 3.25.0 Atoms, LennardJones,
get_potential_energy, get_forces and Atoms.fromdict. It reads model.json
from the normal immutable project.zip and requires the exact model SHA-256 in
argv. It returns energies in eV, signed forces in eV/Å, atomic numbers,
coordinates, the complete cell and PBC. Two argon dimers cover compression and
attraction with a non-axis-aligned displacement. This is not the legacy
bulk Cu/EMT test.

Run `node independent.mjs` for a reference without ASE. The independent
cutoff-shifted pair potential gives −0.007199957198 and −0.009621761400 eV.
Forces agree with centered coordinate differences within 1.64e−11 eV/Å.
Once an actual result is available, use `node independent.mjs RESULT.json`
to compare energies, all force components and the complete structural output.
The current oracle-only JSON is not an ASE result.

## Acquisition and next gate

The official [ASE 3.25.0 release](https://pypi.org/project/ase/3.25.0/)
wheel ase-3.25.0-py3-none-any.whl is exactly 2,951,559 bytes and SHA-256
f9a5295e1154da355af04726d001fa76a311c076616d98e49cd9f34fc3afe188,
matching LX's legacy wheel lock. The separately pinned official release
source tarball is SHA-256
374cf8ca9fe588f05d6e856da3c9c17ef262dc968027b231d449334140c962c2.
An official [GitLab tag checkout](https://gitlab.com/ase/ase/-/tree/3.25.0)
is a separately labeled source option, not evidence of wheel byte identity.
Fetch only via a transfer path that explicitly permits the origin, or use
an existing authorized Library file and verify its full digest before use.
Current File Bridge public intake does not support PyPI or GitLab, and no
independently verified mirror or approved package archive was available.

The exact [tagged neighbor-list source](https://gitlab.com/ase/ase/-/raw/3.25.0/ase/neighborlist.py)
imports SciPy sparse.csgraph and cKDTree eagerly. Check those real
dependencies and matching WASI ZIP/binary provenance before admission;
an ODE-only donor is not sufficient. Do not substitute a fake neighbor
list, declare whole-package support, or conflate this gate with the
separate PySCF/libcint source-archive blocker.
