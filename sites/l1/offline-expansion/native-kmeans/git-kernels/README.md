# Pinned KMeans WASI kernels: compile evidence

The official scikit-learn 1.9.1 Git source at `866c0f51e7560ef0303cbcc5f159df5382ea9e3f` compiled into four validated static WASI archives with SDK 34, CPython 3.15.2 headers and Cython 3.3.0. Source identities, build recipe and archive checksums are retained here. Place local generated archives under `native-archives/` to verify with `sha256sum -c native-archives.sha256`. No generated binaries are included.

This is not an LX runtime link or a KMeans fit. The Lloyd kernel requires the `sklearn.utils._cython_blas` API, whose name is absent in the examined archived baseline. The Git tag is not a verification of the PyPI archive.
