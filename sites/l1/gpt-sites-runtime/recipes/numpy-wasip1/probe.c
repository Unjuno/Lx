#include <Python.h>
#include <stddef.h>
#include <sys/types.h>
#include <wchar.h>
#include <complex.h>
#if !defined(__wasi__) || !defined(__wasm32__) || defined(__EMSCRIPTEN__)
#error "Exact WASI wasm32 target required, not Emscripten"
#endif
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "WebAssembly little endian required"
#endif
#if __has_include(<endian.h>)
#include <endian.h>
#define LX_ENDIAN 1
#else
#define LX_ENDIAN 0
#endif
#if __has_include(<sys/endian.h>)
#include <sys/endian.h>
#define LX_SYS_ENDIAN 1
#else
#define LX_SYS_ENDIAN 0
#endif
#if __has_attribute(visibility)
#define LX_VISIBILITY 1
__attribute__((visibility("hidden"),used)) const unsigned lx_numpy_visibility_marker = 1;
#else
#define LX_VISIBILITY 0
#endif
__attribute__((used)) const unsigned lx_numpy_target_values[20] = {
 sizeof(short),sizeof(int),sizeof(long),sizeof(float),sizeof(complex float),
 sizeof(double),sizeof(complex double),sizeof(long double),sizeof(complex long double),
 sizeof(Py_intptr_t),sizeof(size_t),sizeof(size_t),sizeof(wchar_t),sizeof(off_t),
 sizeof(PY_LONG_LONG),sizeof(long long),LX_ENDIAN,LX_SYS_ENDIAN,LX_VISIBILITY,sizeof(void*)
};
