#ifndef XLA_PJRT_PLUGIN_LX_STATIC_REFERENCE_CP315_STARTUP_H_
#define XLA_PJRT_PLUGIN_LX_STATIC_REFERENCE_CP315_STARTUP_H_

#ifdef __cplusplus
extern "C" {
#endif

/* Call exactly once in cold startup before any Python initialization.
   A negative result must prevent startup. The owner entrypoint must really
   call this linked function; the declaration alone supplies no built-in. */
int LxRegisterStaticP1PjrtBeforePythonInitialize(void);

#ifdef __cplusplus
}
#endif

#endif
