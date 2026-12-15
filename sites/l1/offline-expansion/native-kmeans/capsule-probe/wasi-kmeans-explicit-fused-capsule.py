"""Candidate registry and native capsule only; not a KMeans fit."""
from array import array
from importlib import import_module
from importlib.machinery import BuiltinImporter, ModuleSpec, PathFinder
import json
import sys
import types

if sys.platform != "wasi":
    raise RuntimeError("WASI-only candidate probe")
expected_modules = ["numpy._core._multiarray_umath","numpy.fft._pocketfft_umath","numpy.linalg._umath_linalg","numpy.linalg.lapack_lite","numpy.random._bounded_integers","numpy.random._common","numpy.random._generator","numpy.random._mt19937","numpy.random._pcg64","numpy.random._philox","numpy.random._sfc64","numpy.random.bit_generator","numpy.random.mtrand","scipy._cyutility","scipy._lib._ccallback_c","scipy._lib._fpumode","scipy._lib._uarray._uarray","scipy._lib.messagestream","scipy.cluster.vq._vq","scipy.integrate._dop","scipy.integrate._odepack","scipy.integrate._quadpack","scipy.integrate._vode","scipy.linalg._batched_linalg","scipy.linalg._cythonized_array_utils","scipy.linalg._decomp_interpolative","scipy.linalg._decomp_update","scipy.linalg._fblas","scipy.linalg._flapack","scipy.linalg._internal_matfuncs","scipy.linalg._matfuncs_sqrtm_triu","scipy.linalg._solve_toeplitz","scipy.linalg.cython_blas","scipy.linalg.cython_lapack","scipy.optimize._group_columns","scipy.optimize._zeros","scipy.sparse._csparsetools","scipy.sparse._sparsetools","scipy.sparse.csgraph._flow","scipy.sparse.csgraph._matching","scipy.sparse.csgraph._min_spanning_tree","scipy.sparse.csgraph._reordering","scipy.sparse.csgraph._shortest_path","scipy.sparse.csgraph._tools","scipy.sparse.csgraph._traversal","scipy.sparse.linalg._dsolve._superlu","scipy.sparse.linalg._eigen.arpack._arpacklib","scipy.sparse.linalg._propack","scipy.spatial._ckdtree","scipy.spatial._distance_pybind","scipy.spatial._distance_wrap","scipy.spatial._hausdorff","scipy.special._comb","scipy.special._ellip_harm_2","scipy.special._gufuncs","scipy.special._specfun","scipy.special._special_ufuncs","scipy.special._ufuncs","scipy.special._ufuncs_cxx","scipy.special.cython_special","pandas._libs._cyutility","pandas._libs._ujson","pandas._libs.algos","pandas._libs.arrays","pandas._libs.byteswap","pandas._libs.groupby","pandas._libs.hashing","pandas._libs.hashtable","pandas._libs.index","pandas._libs.indexing","pandas._libs.internals","pandas._libs.interval","pandas._libs.join","pandas._libs.lib","pandas._libs.missing","pandas._libs.ops","pandas._libs.ops_dispatch","pandas._libs.pandas_datetime","pandas._libs.pandas_parser","pandas._libs.parsers","pandas._libs.properties","pandas._libs.reshape","pandas._libs.sas","pandas._libs.sparse","pandas._libs.testing","pandas._libs.tslib","pandas._libs.tslibs.base","pandas._libs.tslibs.ccalendar","pandas._libs.tslibs.conversion","pandas._libs.tslibs.dtypes","pandas._libs.tslibs.fields","pandas._libs.tslibs.nattype","pandas._libs.tslibs.np_datetime","pandas._libs.tslibs.offsets","pandas._libs.tslibs.parsing","pandas._libs.tslibs.period","pandas._libs.tslibs.strptime","pandas._libs.tslibs.timedeltas","pandas._libs.tslibs.timestamps","pandas._libs.tslibs.timezones","pandas._libs.tslibs.tzconversion","pandas._libs.tslibs.vectorized","pandas._libs.window.aggregations","pandas._libs.window.indexers","pandas._libs.writers","PIL._imaging","PIL._imagingmath","PIL._imagingmorph","kiwisolver._cext","matplotlib._c_internal_utils","matplotlib._image","matplotlib._path","matplotlib._qhull","matplotlib._tri","matplotlib.backends._backend_agg","matplotlib.ft2font","contourpy._contourpy","sklearn.__check_build._check_build","sklearn._cyutility","sklearn.neighbors._quad_tree","sklearn.tree._criterion","sklearn.tree._partitioner","sklearn.tree._splitter","sklearn.tree._tree","sklearn.tree._utils","sklearn.utils._isfinite","sklearn.utils._openmp_helpers","sklearn.utils._random","sklearn.utils._seq_dataset","sklearn.utils._sorting","sklearn.utils._typedefs","sklearn.utils.murmurhash","sklearn.utils.sparsefuncs_fast","sklearn.utils._cython_blas","sklearn.cluster._k_means_common","sklearn.cluster._k_means_elkan","sklearn.cluster._k_means_lloyd","sklearn.cluster._k_means_minibatch"]
absent = [name for name in expected_modules if BuiltinImporter.find_spec(name) is None]
assert not absent, absent
assert len(set(expected_modules)) == 138
# These package shells are only for the capsule's CPython parent namespaces;
# they provide no sklearn/SciPy algorithms, metadata, or native functions.
zip_sklearn_present = PathFinder.find_spec("sklearn") is not None
for name in ("scipy", "scipy.linalg", "sklearn", "sklearn.utils"):
    assert name not in sys.modules
    pkg = types.ModuleType(name)
    pkg.__package__ = name
    pkg.__path__ = []
    pkg.__spec__ = ModuleSpec(name, loader=None, is_package=True)
    sys.modules[name] = pkg
    if "." in name:
        parent, child = name.rsplit(".", 1)
        setattr(sys.modules[parent], child, pkg)

scipy = import_module("scipy.linalg.cython_blas")
wrapper = import_module("sklearn.utils._cython_blas")
assert scipy.__spec__.origin == wrapper.__spec__.origin == "built-in"
assert {"sgemm", "dgemm"} <= scipy.__pyx_capi__.keys()
names = sorted(n for n in wrapper.__pyx_capi__ if n.endswith("_gemm"))
assert len(names) == 2 and all(type(wrapper.__pyx_capi__[n]).__name__ == "PyCapsule" for n in names)
trans = wrapper.BLAS_Trans.NoTrans
assert int(trans) == 110
products = {}
for code in ("f", "d"):
    a = memoryview(array(code, [1,2,3,4])).cast("B").cast(code,(2,2))
    b = memoryview(array(code, [5,6,7,8])).cast("B").cast(code,(2,2))
    c = memoryview(array(code, [0,0,0,0])).cast("B").cast(code,(2,2))
    wrapper._gemm_memview["float" if code=="f" else "double"](trans, trans, 1.0, a, b, 0.0, c)
    products[code] = c.tolist()
    assert products[code] == [[19.0,22.0],[43.0,50.0]]
print(json.dumps({"scope":"native-registry-and-capsule-not-estimator","registry_count":len(expected_modules),
    "baseline_preserved":len(expected_modules)-5,"new_native_registrations":expected_modules[-5:],
    "status":"capsule_pass","scipy_capsule":"built-in","sklearn_capsule":"built-in",
    "gemm":products,"package_scaffolding":"empty parent namespaces",
    "sklearn_package_in_boot_zip":zip_sklearn_present,"kmeans_fit_run":False},
    sort_keys=True,separators=(",",":")))
