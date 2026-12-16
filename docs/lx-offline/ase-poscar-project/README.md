# ASE POSCAR local offline feasibility: blocked

This is a preparation and failure-evidence checkpoint, **not completed
POSCAR conversion**. The genuine ASE 3.25.0 wheel/compact archive pairing
was the one accepted for [ordinary ASE Argon](../ase-argon-project/).
No VASP program was invoked. No Sites, binary or runtime changes are included.

1. Exact extensionless project member `POSCAR` failed the runtime's
   allowed file-suffix rule before ASE imported. `POSCAR.txt` is allowed.
2. The byte-identical `POSCAR.txt` variant passed the project wrapper but
   failed the official ASE eager foreign-format discovery during import.
3. A distinct import-only diagnostic caught the import failure and
   returned a short classification. Its host exit 0 means the
   diagnostic ran, not that the ASE import succeeded:
   `importlib.metadata.MetadataNotFound: No package metadata was found.`

The retained compact donor contains an orphan distribution descriptor
`svgwrite-1.4.3.dist-info` without METADATA or PKG-INFO. Python 3.15's
entry-point discovery traverses and deduplicates distributions before
filtering by the external ASE format group. The diagnostic and archive
inspection point to a missing original wheel metadata entry, not a
POSCAR format error. No runtime widening or bypass of discovery is proposed.

The exact [official SVGwrite wheel](https://pypi.org/project/svgwrite/1.4.3/)
is not locally available. `restore-official-svgwrite-metadata.py` is a
syntax-checked recipe, not an executed reconstruction: it requires the
official wheel SHA, validates the original RECORD digest and metadata
identity, and only appends that entry with every donor member unchanged.
No output ZIP is pinned or admitted without authentic source bytes.
Do not invoke a guest until a new exact candidate is approved.

All three exact original START/terminal pairs are included. The independent
POSCAR oracle checks the data-only fixture now, and is ready to check
conversion output once a genuine run exists: skew cell, exact 234.375 Å³
volume, Si/Si/O order, fractional and Cartesian coordinates, and the
selective dynamics flags. `node oracle.mjs` rechecks the input and oracle;
that command does not import ASE, invoke VASP, or run a guest.
