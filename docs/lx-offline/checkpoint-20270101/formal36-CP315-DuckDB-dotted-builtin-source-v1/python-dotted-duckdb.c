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
#ifdef LX_DUCKDB_STATIC_BINDING
extern PyObject* PyInit_duckdb(void);
#endif

int
main(int argc, char **argv)
{
    if (PyImport_AppendInittab("polars.polars", PyInit_polars) == -1) {
        return 1;
    }
#ifdef LX_DUCKDB_STATIC_BINDING
    if (PyImport_AppendInittab("duckdb.duckdb", PyInit_duckdb) == -1) {
        return 1;
    }
#endif
    return Py_BytesMain(argc, argv);
}
#endif
