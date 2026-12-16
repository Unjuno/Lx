# ASE through the ordinary LX project route

**Host genuine ASE verified; offline WASI admitted but not run.** No Sites
changes. Two nonperiodic Ar₂ fixtures use upstream ASE 3.25.0 LennardJones
and reconstruct the structure through Atoms.fromdict. On host SciPy
1.17.0 / NumPy 2.3.5 the exact official wheel matched both complete
structures and the independent oracle (energy within 1.05e−17 eV; force
within 4.17e−17 eV/Å). `node independent.mjs host-result.json` checks it.
This does not reproduce legacy bulk Cu/EMT: the calculator and material
are different, and Cu/EMT and full ASE compatibility remain unclaimed.

Run `python pair.py NATIVE_WASM COMPACT_DONOR_ZIP_GZ OFFICIAL_ASE_WHEEL OUT_ZIP`.
The exact ASE wheel, pinned compact SciPy 1.18.1 donor and retained v51 native
WASM are checked by SHA-256. This additive archive is not the original v51
archive, whose exact first compressed fragment was unavailable. It retains
all original donor ZIP member bytes. The genuine cKDTree native backend is
required for query_ball_point; real sparse.csgraph is eagerly imported,
but graphs are not computed in this fixture. Zero-instance checks
observed 96 MiB max, 43 WASI imports including disabled fd_renumber, and
the existing fuel global. Runtime caps: 650M fuel, 4,000 bytes stdout,
2,000 bytes stderr.

`python pack.py > argon.json` builds the exact ordinary project archive.
In a fresh local workdir, run `node project.mjs WORKER_SOURCE argon --inspect
LOADER_DIR NATIVE_WASM PAIRED_ZIP FRESH_JOURNAL`. The normal upload,
project submission, and same-job read-only result call are already checked
in admission.json (zero guests). Its random queued ID belonged to a local
in-process conditional storage test, not a hosted or resumable job. The start
flag is only for a separate explicitly allocated test; it uploads and
submits a fresh isolated job, verifies its exact queued ID, continues it
once, and reads it twice. Never call continuation after an uncertain stop.
No binaries checked in. Refer to the [source fixture](../ase-argon/) for
acquisition details and [ordinary project precedent](../qutip-project-entry/).
