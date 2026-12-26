#include <Python.h>
#include <numpy/arrayobject.h>
#include <numpy/ufuncobject.h>
#if !defined(__wasi__) || !defined(__wasm32__) || defined(__EMSCRIPTEN__)
#error "Exact WASI wasm32 target required"
#endif
#ifndef NPY_CPU_WASM
#error "Wasm CPU branch not selected"
#endif
_Static_assert(sizeof(void*) == 4, "target pointer ABI");
_Static_assert(CHAR_BIT == 8, "target byte width");
_Static_assert(sizeof(npy_intp) == sizeof(void*), "NumPy pointer size");
_Static_assert(sizeof(npy_longdouble) == NPY_SIZEOF_LONGDOUBLE, "target long double");
_Static_assert(sizeof(npy_clongdouble) == NPY_SIZEOF_COMPLEX_LONGDOUBLE, "target complex long double");
_Static_assert(NPY_BYTE_ORDER == NPY_LITTLE_ENDIAN, "Wasm byte order");
_Static_assert(NPY_ABI_VERSION == 0x02000000, "NumPy stock ABI");
_Static_assert(NPY_API_VERSION == 0x00000013, "NumPy stock API");
_Static_assert(NPY_NO_SMP == 1, "explicit serial profile");
_Static_assert(NPY_BITSOF_LONGDOUBLE == 128, "actual target long double bit width");
_Static_assert(NPY_COMPLEX256 == NPY_CLONGDOUBLE, "stock complex256 alias");
_Static_assert(sizeof(npy_complex256) == 32, "actual target complex256 size");
PyObject *lx_numpy_consumer_probe(PyObject *o) {
 return PyArray_FromAny(o, NULL, 0, 0, 0, NULL);
}
