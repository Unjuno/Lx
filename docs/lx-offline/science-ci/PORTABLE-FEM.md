# Original portable-FEM (separate scientific row)

The program is exactly the existing pinned portable-FEM probe: refinement
3, amplitude 2, a 4π² sine load, 81 DOFs and 128 triangles. Unlike the
separate three-level Poisson case, it writes and rereads a genuine meshio
VTU in memory. It reuses the already verified meshio and scikit-fem
source profiles and the public v59 WASI material from the same CI job.

The original compressed VTU and scalar quantities are saved in a local
disk archive. The independent spectral/VTU oracle checks both fields
after two separate reads of the same local archive record. In saved mode,
its IDs are synthetic, not the original v35 storage IDs. The reconstructed
VTU and scalar summary are not the #189 named-output pair, and flux is
not part of this original fixture. No named file descriptor, hosted Site,
or actual retention policy is exercised.

`published-wasi-readback` only checks previously recorded bytes, with
zero new guests. `public-v59-wasi` runs the original public probe once on
the restored v59 guest and cannot substitute the published bytes for a
failed run.
