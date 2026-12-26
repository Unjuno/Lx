# CPython 3.13.18 WASIp1 static provider

This offline source-preflight recipe pins the official CPython release and WASI SDK 34.0 and emits the exact cross-configuration and static-library command plan. It does not download, install, invoke a compiler, link a target interpreter, execute a Wasm guest, or activate a Site. The existing common recipe dispatcher discovers it without a workflow change.

## Materials

Obtain the official release archives identified by `profile.json` from their official sources. Preserve the [official CPython license and notices](https://github.com/python/cpython/blob/v3.13.18/LICENSE) and applicable bundled third-party notices. Verify their exact byte counts and SHA-256 before extracting into separate fresh directories; do not overlay existing sources or SDKs. The material preflight checks both public archive pins, the selected release/source anchors and selected SDK compiler/sysroot anchors. An extracted SDK/source tree still needs trusted custody; selected anchors are not a complete independent archive-to-tree proof. A compatible native host Python 3.13 is required for the official freezer. The measured host was 3.13.5. If the SDK needs native libedit.so.0, use an already verified compatible host installation or isolated public package; no system installation is performed here.

## Common dispatcher

From the repository root, with the exact recipe directory installed:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py check cpython-wasip1
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py test cpython-wasip1
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run cpython-wasip1 prepare.py -- preflight \
  --source-root "$SRC" --sdk-root "$SDK" --build-root "$BUILD" \
  --build-python "$PY" --source-archive "$SOURCE_ARCHIVE" --sdk-archive "$SDK_ARCHIVE"
```

Supply distinct canonical absolute paths without whitespace for the verified public materials and a fresh build directory. Optional `--host-libedit-dir` is an explicit native loader directory, not a target library or installation request.

`plan` emits the exact configure and static build command/environment without reading materials. `preflight` verifies materials and the fresh build path first, then emits the same plan. For a separately authorized offline build, create the fresh build directory; invoke the emitted configure argv with its exact environment and working directory, then run the generated-configuration check:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run cpython-wasip1 prepare.py -- configured \
  --source-root "$SRC" --sdk-root "$SDK" --build-root "$BUILD" --build-python "$PY"
```

Its source-only checks require the 32-bit WASIp1 sizes, enabled GIL, exact static library target, genuine host freezer and disabled target host runner. A separately authorized build operator then invokes only the emitted `/usr/bin/make -j2 libpython3.13.a` from the configured build directory. Do not use `make all`, the target interpreter executable, shared library or install targets in this stage. The measured build used a bounded CPU2 profile and output/disk monitoring; this recipe does not itself impose a hard filesystem sandbox, memory quota or process control policy. Do not treat the emitted plan as authorization to execute it.

## Measured provider stage

The official CPython target configure and static-only build completed successfully. The generated static archive contained 43,232,228 bytes, 289 genuine relocatable Wasm members and 3,251 GNU index entries. An independent selected-object proof verified nine strong typed function definitions across seven current members (857 actual function/code frames), not a full-archive independent rehash or full opcode validation. Retained build diagnostics contain 52 warning lines and zero error lines; configure also reported non-triplet tools, a shell test warning and bundled libmpdec fallback. This measured result does not promise byte-identical output on a different host (debug locations/toolchain context can vary).

No target interpreter link or guest execution has occurred. The static archive does not establish full transitive provider closure; separately built native dependencies including bundled libmpdec where needed, complete package initialization, original calculations, independent application-result retention and formal Site readiness are outside this recipe.

See `profile.json` for exact public input pins and stage boundaries. Neither official source archives nor generated object bytes are distributed here.
