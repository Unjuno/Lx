/* Stock Rasterio 1.4.3 native registration candidate.
 * Define LX_RASTERIO_STATIC_BINDING only for a genuine selected linked
 * guest after proving all physical initializer symbols and generated
 * Cython import semantics. Call before Python initialization.
 * This is not a custom loader or a replacement for the pure package.
 */
#include "Python.h"
#ifdef LX_RASTERIO_STATIC_BINDING
extern PyObject *PyInit__base(void);
extern PyObject *PyInit_lx_rasterio__io(void);
extern PyObject *PyInit__features(void);
extern PyObject *PyInit__env(void);
extern PyObject *PyInit__warp(void);
extern PyObject *PyInit__fill(void);
extern PyObject *PyInit__err(void);
extern PyObject *PyInit__example(void);
extern PyObject *PyInit__version(void);
extern PyObject *PyInit_crs(void);
extern PyObject *PyInit_shutil(void);
extern PyObject *PyInit__transform(void);
extern PyObject *PyInit__filepath(void);
extern PyObject *PyInit__vsiopener(void);
int
lx_register_rasterio_stock(void)
{
    if (PyImport_AppendInittab("rasterio._base", PyInit__base) == -1) {
        return -1;
    }
    if (PyImport_AppendInittab("rasterio._io", PyInit_lx_rasterio__io) == -1) {
        return -1;
    }
    if (PyImport_AppendInittab("rasterio._features", PyInit__features) == -1) {
        return -1;
    }
    if (PyImport_AppendInittab("rasterio._env", PyInit__env) == -1) {
        return -1;
    }
    if (PyImport_AppendInittab("rasterio._warp", PyInit__warp) == -1) {
        return -1;
    }
    if (PyImport_AppendInittab("rasterio._fill", PyInit__fill) == -1) {
        return -1;
    }
    if (PyImport_AppendInittab("rasterio._err", PyInit__err) == -1) {
        return -1;
    }
    if (PyImport_AppendInittab("rasterio._example", PyInit__example) == -1) {
        return -1;
    }
    if (PyImport_AppendInittab("rasterio._version", PyInit__version) == -1) {
        return -1;
    }
    if (PyImport_AppendInittab("rasterio.crs", PyInit_crs) == -1) {
        return -1;
    }
    if (PyImport_AppendInittab("rasterio.shutil", PyInit_shutil) == -1) {
        return -1;
    }
    if (PyImport_AppendInittab("rasterio._transform", PyInit__transform) == -1) {
        return -1;
    }
    if (PyImport_AppendInittab("rasterio._filepath", PyInit__filepath) == -1) {
        return -1;
    }
    if (PyImport_AppendInittab("rasterio._vsiopener", PyInit__vsiopener) == -1) {
        return -1;
    }
    return 0;
}
#endif
