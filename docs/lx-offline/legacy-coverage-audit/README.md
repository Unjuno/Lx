# LX main versus the 114 legacy Linux distributions

Main audit snapshot: `6642c8e79d1040a3f85d75f7da77ebdff7ca397c`. Legacy lock snapshot: `eb36f74e482edd41fbb5911754a28160037a12a3`. Four Linux package locks contain 51, 34, 45, and 20 rows, respectively. Lowercase and collapse hyphen/underscore/dot runs; duplicate entries must agree in version. Exclude the separate bootstrap `pip-lock.json`; including it gives 115.

| Evidence bucket | Count | Percent |
| --- | ---: | ---: |
| Exact legacy version with scoped successful offline WASI execution | 16 | 14.04% |
| Different release or scoped substitute with successful offline WASI execution | 8 | 7.02% |
| Unverified under this main-visible evidence rule | 90 | 78.95% |

**Exact:** Affine, ASE, h5netcdf, HDBSCAN, LightGBM, meshio, NetworkX, Patsy, QuTiP, scikit-fem, scikit-learn, SHAP, SymPy, tifffile, umap-learn, xarray. Source adaptations that retain relevant upstream implementations qualify only for the actual measured operation, not original wheels or entire APIs. LightGBM is the genuine 4.6.0 learner via the limited bridge, not the PyPI binding.

**Different or substitute:** newer NumPy, pandas and SciPy; direct OSQP/SCS C solvers rather than their old Python distributions; HiGHS via SciPy rather than highspy; GeoTIFF via tifffile+Affine rather than Rasterio; bounded NetCDF4 via h5netcdf+Pyfive rather than netCDF4-python.

**Exclusions:** Host-only results, dependencies merely imported or present, build/admission-only results, historical Site smoke recipes without admitted immutable observed numerical results, unmerged branch results, and failed/unresolved executions do not count. For example attrs in GeoTIFF is a transitive dependency rather than a separately checked package operation under this rule; the restorable v43 Matplotlib smoke is not credited without an archived original successful terminal in this selection. Unverified means no qualifying evidence admitted for this snapshot, not absent or impossible. No inference about live v71/Sites, co-installation, package-wide API parity, or a complete release.

Run `python3 docs/lx-offline/legacy-coverage-audit/verify.py` in a clone with the two pinned history objects. It re-derives all 114 names from four hash-verified lock Git blobs and validates actual success shapes in individually pinned terminal Git blobs. [Ledger](ledger.json) gives each row and evidence/provenance path at the indicated immutable snapshot. Source/proof version mapping is a documented review decision; the script verifies joins and receipt roots, not general API semantics. No guest replay.
