/* Minimal main program -- everything is loaded from the library */

#include "Python.h"

#ifdef MS_WINDOWS
int
wmain(int argc, wchar_t **argv)
{
    return Py_Main(argc, argv);
}
#else
extern PyObject* PyInit_polars(void);

int
main(int argc, char **argv)
{
    if (PyImport_AppendInittab("polars.polars", PyInit_polars) == -1) {
        return 1;
    }
    return Py_BytesMain(argc, argv);
}
#endif
