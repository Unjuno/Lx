#include "Python.h"
extern PyObject *PyInit__check_build(void);
extern const char *_PyImport_SwapPackageContext(const char *);

static PyObject *init_sklearn_check_build(void)
{
    const char *old = _PyImport_SwapPackageContext("sklearn.__check_build._check_build");
    PyObject *result = PyInit__check_build();
    _PyImport_SwapPackageContext(old);
    return result;
}

int main(int argc, char **argv)
{
    if (PyImport_AppendInittab("sklearn.__check_build._check_build",
                              init_sklearn_check_build) < 0)
        return 78;
    return Py_BytesMain(argc, argv);
}
