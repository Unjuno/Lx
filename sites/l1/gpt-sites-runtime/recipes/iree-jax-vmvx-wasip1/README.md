# Fixed JAX gradient: IREE WASIp1/VMVX source profile

This is a build-host **source-preflight** recipe for the existing LX
WASIp1-oriented runtime work. It does not add a Site, change routing, supply a
private runtime or module, install JAX, execute CMake/Ninja, invoke a compiler,
link a runtime, or dispatch a guest.

## Evidence and boundaries

The publicly documented original case is JAX 0.5.3 / jaxlib 0.5.3 on CPU:
the JIT gradient of the sum of squares at input `[1, 2]` is the vector
`[2, 4]`. The measured local route exported that original computation from
JAX, compiled a genuine VMVX module and linked a genuine IREE
WASIp1/VMVX single-thread local-sync command runtime. The final fixed original
guest returned a `2xf32` result with values `[2, 4]`, one start and exit
code 0; the same retained result was independently checked without a replay.
This is a scoped, path-free owner-reported local scientific result. It is
**not** a full target CPython/JAX/JAXlib package port, an analytical/eager
replacement, general JAX operation coverage, a new runtime distribution, or
formal Site admission. The source recipe and its deterministic tests do not
re-run or independently certify that guest.

The earlier actual attempts are distinct from the successful local result:

- The offline cross configure initially failed because the explicit SDK root
  was not propagated into CMake's nested try-compile. The wrapper below
  carries the root into that platform-variable mechanism and fails closed if
  the SDK root or resource directories are missing.
- Native target compilation/linking exposed unavailable POSIX dynamic-loading
  and periodic profiling thread capabilities. The narrow WASI branches
  explicitly reject dynamic modules, configured MPI, and active periodic
  flush when threads are disabled; the genuine static VMVX route and
  applicable stock non-WASI behavior remain intact.
- An earlier actual guest failed before reading the module from stdin because
  file I/O was compiled out. The stdin-only WASI adaptation keeps the real
  standard-input implementation; it does not enable named-file read/write,
  mapping, or new filesystem access.
- A later actual guest consumed the full module input but failed in local-sync
  default custom-pool construction because the official single-thread JS
  proactor does not implement notifications. The narrow no-custom-pool
  profile leaves the real stock direct allocation, waits, signals and
  deallocation path in place. Explicit custom pool requests/backend queries
  are unavailable; there is no fake notification, successful dummy pool,
  skipped wait, or fabricated return status.

The successful local route used the official JS proactor Worker companion.
It has six typed proactor imports in addition to fifteen WASIp1 imports, so
the linked runtime is **not a pure WASIp1-only command**. A suitable genuine
host with the required bounded Worker semantics is a separate prerequisite.
No host permission or private material is supplied by this package.

Original case reference:
[legacy native API closure](../../../../../docs/lx-offline/legacy-native-api-closure/README.md).
See [upstream notice](UPSTREAM-NOTICE.md) for source attribution.

## Exact public source profile

- IREE repository: `iree-org/iree`, commit
  `358baa59dcf3a94ae3314e18828f9bc5de56fbf6` (tree `c206ecc2149d98d742bf1a8dc2f2d16211cb1f49`).
- Measured cross profile: WASI SDK 34.0 x86-64 Linux, clang resource version
  23, `wasm32-wasip1` no-EH C++ include/library paths, CMake 3.31.8,
  Ninja 1.13.1. The pinned IREE source normally defaults to SDK 30; the
  measured offline route explicitly overrides that with SDK 34, with no
  download fallback.
- [Official SDK34 release asset](https://github.com/WebAssembly/wasi-sdk/releases/download/wasi-sdk-34/wasi-sdk-34.0-x86_64-linux.tar.gz):
  192383077 bytes,
  SHA-256 `b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4`.
  The operator must obtain and verify the exact public asset independently;
  this source recipe reads no SDK archive or compiler binary.

Eight selected official stock source files (232,808 bytes) and nine ordered
reversible adaptations produce eight verified derived files (235,538 bytes).
The source profile records each upstream Git blob, before/after SHA-256 and
unique replacement anchor. The exact build-tool changes relocate the genuine
`iree-run-module` target before the thread-dependent guard and select the
explicit no-EH WASIp1 profile with tests disabled and VMVX enabled.

This verifies selected source files, not the complete IREE/submodule checkout.
Acquire the full pinned official checkout and required runtime submodules
separately. Source preflight checks the exact selected public bytes and their
Git blob identities, not the Git working-tree metadata or the whole runtime
dependency graph.

## Offline source preflight

From the repository root, use absolute operator paths. The recipe itself
executes no external tools and downloads nothing.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py check iree-jax-vmvx-wasip1
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py test iree-jax-vmvx-wasip1
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run iree-jax-vmvx-wasip1 prepare_source.py -- \
  verify --source /path/to/pinned-stock-iree
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run iree-jax-vmvx-wasip1 prepare_source.py -- \
  stage --source /path/to/pinned-stock-iree --out /path/to/new-sparse-profile
```

The explicit `stage` command writes only eight verified adapted source files
and a path-free receipt into a fresh sparse output directory. It never writes
the original. That sparse directory is not a full IREE build tree. The
operator can place the eight staged files into a separate full verified
source derivative (not the original checkout), then verify those selected
derived bytes and their inverse to the upstream stock:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run iree-jax-vmvx-wasip1 prepare_source.py -- \
  verify-derived --source /path/to/full-source-derivative
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run iree-jax-vmvx-wasip1 prepare_source.py -- \
  wrapper --sdk /path/to/verified-sdk34 \
  --toolchain /path/to/full-source-derivative/build_tools/cmake/wasm32_wasi.cmake \
  --out /path/to/new-offline-sdk.cmake
```

The wrapper command checks the exact derived toolchain source and required
SDK directory shapes, then writes a fresh parameterized wrapper only. It
does not execute CMake or verify every SDK byte.

## Separate operator build and execution prerequisites

The measured target configuration below is a **command plan**, not an
entrypoint executed by this recipe. Provide the compatible verified native
IREE host tools (including schema generators), verified SDK34 extraction,
CMake, Ninja, and a suitable host Node executable. Use a fresh build directory
and a network-disabled build environment; the wrapper is an explicit path
guard, not a filesystem or network sandbox.

```sh
cmake -S /path/to/full-source-derivative -B /path/to/new-build -G Ninja \
  -DCMAKE_MAKE_PROGRAM=/path/to/ninja \
  -DCMAKE_TOOLCHAIN_FILE=/path/to/new-offline-sdk.cmake \
  -DCMAKE_BUILD_TYPE=Release \
  -DIREE_WASI_SDK_ROOT=/path/to/verified-sdk34 \
  -DIREE_HOST_BIN_DIR=/path/to/compatible-iree-host-tools \
  -DIREE_BUILD_COMPILER=OFF -DIREE_BUILD_TESTS=OFF \
  -DIREE_BUILD_BENCHMARKS=OFF -DIREE_BUILD_SAMPLES=OFF \
  -DIREE_ENABLE_THREADING=OFF -DIREE_HAL_DRIVER_LOCAL_SYNC=ON \
  -DIREE_HAL_EXECUTABLE_LOADER_VMVX_MODULE=ON \
  -DFETCHCONTENT_FULLY_DISCONNECTED=ON -DFETCHCONTENT_UPDATES_DISCONNECTED=ON \
  -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DNODE_EXECUTABLE=/path/to/node
cmake --build /path/to/new-build --target iree-run-module --parallel 2
```

Audit the generated target graph and independently verify the resulting
artifact before any separate approved execution. A genuine exported original
JAX computation, compiled VMVX module and authorized Worker host are separate
inputs. Neither the private compiled module/runtime nor their identities are
included here; this recipe also does not regenerate the host export or
establish exact host compiler executable custody. A source-plan test,
successful CMake configure, or linked artifact alone is not original science.

The supplied deterministic unit tests cover source profile structure,
patch/inverse mechanics, invalid inputs, no-overwrite staging boundaries, and
wrapper generation. They never execute a compiler, linker, guest or Site.
