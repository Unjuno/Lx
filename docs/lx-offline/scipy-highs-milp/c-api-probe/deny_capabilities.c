/* Fixture-only capability restriction. Never forward to a host WASI import. */
#include <wasi/api.h>

/* Use the declarations from the pinned SDK to make ABI drift a compiler error. */
__typeof__(__wasi_environ_get) __wrap___wasi_environ_get;
__typeof__(__wasi_environ_sizes_get) __wrap___wasi_environ_sizes_get;
__typeof__(__wasi_path_open) __wrap___wasi_path_open;

__wasi_errno_t __wrap___wasi_environ_get(uint8_t **environ, uint8_t *buffer) {
    (void)environ;
    (void)buffer;
    return __WASI_ERRNO_SUCCESS; /* Empty environment: no entries and no bytes. */
}

__wasi_errno_t __wrap___wasi_environ_sizes_get(__wasi_size_t *count, __wasi_size_t *size) {
    *count = 0;
    *size = 0;
    return __WASI_ERRNO_SUCCESS;
}

__wasi_errno_t __wrap___wasi_path_open(
    __wasi_fd_t fd, __wasi_lookupflags_t dirflags, const char *path,
    __wasi_oflags_t oflags, __wasi_rights_t base, __wasi_rights_t inheriting,
    __wasi_fdflags_t flags, __wasi_fd_t *opened) {
    (void)fd;
    (void)dirflags;
    (void)path;
    (void)oflags;
    (void)base;
    (void)inheriting;
    (void)flags;
    (void)opened;
    return __WASI_ERRNO_NOTCAPABLE; /* No host call, no output descriptor. */
}
