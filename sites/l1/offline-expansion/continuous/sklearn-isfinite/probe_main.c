#include "Python.h"
extern PyObject *PyInit__isfinite(void);
extern const char *_PyImport_SwapPackageContext(const char *);

static PyObject *init_sklearn_isfinite(void)
{
    const char *old = _PyImport_SwapPackageContext("sklearn.utils._isfinite");
    PyObject *result = PyInit__isfinite();
    _PyImport_SwapPackageContext(old);
    return result;
}

int main(int argc, char **argv)
{
    if (PyImport_AppendInittab("sklearn.utils._isfinite", init_sklearn_isfinite) < 0)
        return 78;
    return Py_BytesMain(argc, argv);
}
