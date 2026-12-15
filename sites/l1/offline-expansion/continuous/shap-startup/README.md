# SHAP 0.47.2 startup gate

One archived v56 offline WASI call with two original SHAP files reached `ModuleNotFoundError: slicer`. Separate probes found `scipy.cluster` and `scipy.spatial` importable, but not `slicer`, `numba`, `llvmlite`, or `tqdm`. The diagnostic exited cleanly and used 635,223,164 of 650,000,000 fuel. This is not a complete SHAP import, TreeExplainer result, or hosted check. See the [terminal receipt](terminal.json) and independent [two-feature oracle](oracle.py).

The source prefix uses `shap/__init__.py` and `shap/_explanation.py` from the pinned official 0.47.2 tag (commit fa8c1840). This repository distributes evidence and the harness, not the upstream ZIP. The [start record](started.json) pins its digest and the donor. A new attempt is distinct and must not reuse the journal.
