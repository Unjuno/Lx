#include "Python.h"
extern PyObject *PyInit_sparsefuncs_fast(void);
extern const char *_PyImport_SwapPackageContext(const char *);
static PyObject *init_sklearn_sparsefuncs_fast(void)
{
    const char *old = _PyImport_SwapPackageContext("sklearn.utils.sparsefuncs_fast");
    PyObject *result = PyInit_sparsefuncs_fast();
    _PyImport_SwapPackageContext(old);
    return result;
}

int main(int argc, char **argv)
{
    if (PyImport_AppendInittab("sklearn.utils.sparsefuncs_fast", init_sklearn_sparsefuncs_fast) < 0)
        return 78;
    return Py_BytesMain(argc, argv);
}
