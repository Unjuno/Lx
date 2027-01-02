/* Source-only CP315.2 wasm32-WASIp1 static adapter to genuine XLA 0.67
   CreatePjrtApi implementation. No dynamic loader, fake table or IREE. */
#if !defined(LX_STATIC_WASIP1_REFERENCE_INTERPRETER) || !defined(__wasip1__) || !defined(__wasi__) || !defined(__wasm32__)
#error "Requires selected static p1 reference target"
#endif
#include <Python.h>
#include "xla/pjrt/plugin/lx_static_reference/same67-p1-cp315-startup.h"
#include "xla/pjrt/c/pjrt_c_api.h"
#if PY_MAJOR_VERSION != 3 || PY_MINOR_VERSION != 15 || PY_MICRO_VERSION != 2
#error "Requires CPython 3.15.2 target"
#endif
extern const PJRT_Api* GetLxStableHloP1PjrtApi(void);
static PyObject* c_api(PyObject* self, PyObject* ignored) {
  (void)self;(void)ignored;
  const PJRT_Api* a=GetLxStableHloP1PjrtApi();
  if (!a || a->struct_size<PJRT_Api_STRUCT_SIZE ||
      a->pjrt_api_version.major_version!=0 || a->pjrt_api_version.minor_version!=67 ||
      !a->PJRT_Plugin_Initialize || !a->PJRT_Plugin_Attributes ||
      !a->PJRT_Client_Create || !a->PJRT_Client_Destroy ||
      !a->PJRT_Client_Compile || !a->PJRT_Client_BufferFromHostBuffer ||
      !a->PJRT_LoadedExecutable_Execute || !a->PJRT_LoadedExecutable_Destroy ||
      !a->PJRT_Buffer_Destroy || !a->PJRT_Buffer_ToHostBuffer ||
      !a->PJRT_Event_Await || !a->PJRT_Event_Destroy || !a->PJRT_Event_OnReady ||
      !a->PJRT_Error_GetCode || !a->PJRT_Error_Message || !a->PJRT_Error_Destroy) {
    PyErr_SetString(PyExc_RuntimeError,"actual static same67 PJRT API unavailable");
    return NULL;
  }
  return PyCapsule_New((void*)a,"pjrt_c_api",NULL);
}
static PyMethodDef methods[]={{"c_api",c_api,METH_NOARGS,"Return actual statically linked PJRT API."},{NULL,NULL,0,NULL}};
static struct PyModuleDef module={PyModuleDef_HEAD_INIT,"jaxlib._lx_static_pjrt",NULL,-1,methods};
PyMODINIT_FUNC PyInit__lx_static_pjrt(void){return PyModule_Create(&module);}

/* Concrete selected CP315 startup hook. Must be called once by the actual
   owner bootstrap before any Python initialization; failure prevents startup.
   Merely linking the library is not proof that this hook was called. */
int LxRegisterStaticP1PjrtBeforePythonInitialize(void) {
  static int attempted = 0;
  if (attempted || Py_IsInitialized()) return -1;
  attempted = 1;
  return PyImport_AppendInittab("jaxlib._lx_static_pjrt",
                                PyInit__lx_static_pjrt);
}
