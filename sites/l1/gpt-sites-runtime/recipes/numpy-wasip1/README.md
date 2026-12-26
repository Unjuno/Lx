# NumPy 2.2.6 public consumer headers for WASIp1

This source-preflight recipe complements `cpython-wasip1`. It prepares a reproducible **consumer-header profile**, not a NumPy extension/library build. It is intended to help native consumers such as h5py use genuine target C headers instead of host NumPy headers.

## Evidence and limits

The official NumPy 2.2.6 source release is pinned by exact size, SHA-256 and BLAKE2b-256. The measured source extraction contained 7,822 regular files (64,905,189 bytes); the actual header profile selected 88 stock inputs (3,178,380 bytes), and both stock generators completed without fabricated source inputs.

A real WASI SDK 34 target Clang compile-to-LLVM-IR with the genuine CPython 3.13.18 target headers measured 20 values. In particular, pointer and `npy_intp` are 4 bytes, long double is 16 bytes, complex long double is 32 bytes, and the target is little-endian. The public configuration uses the official NumPy template and ABI/API versions `0x02000000` / `0x00000013`. The explicit serial profile sets `NPY_NO_SMP=1`; this is a profile decision, not a general NumPy restriction.

The two unmodified upstream API generators ran on the host standard-library Python. A genuine target consumer compiled with static assertions for 8-bit bytes, 128-bit long double, `NPY_COMPLEX256 == NPY_CLONGDOUBLE` and the 32-byte `npy_complex256` type. A subsequent independent selected-artifact check joined the generated `PyArray_FromAny` header slot 69 to its generated C initialization slot 69, verified the exact reversible CPU header and found one actual strong pointer-to-pointer consumer function. The target dependency file had 216 entries; nonempty consumer diagnostics were retained, not interpreted as a clean run.

**No target NumPy module/library was linked or imported.** This is not a runtime dtype test, complete NumPy build, guest execution, result retrieval, or Site certification.

## Source-only checks

From the repository root:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py list
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py check numpy-wasip1
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py test numpy-wasip1
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py test all
```

These commands discover and check the manifest and run source-only unit tests. They do not invoke a compiler, the official code generators, NumPy, a guest or a deployment. A repository workflow may have path filters; a changed recipe is not evidence that a particular CI run was triggered.

Run the entry point directly with operator-supplied paths:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/numpy-wasip1/prepare.py plan
python3 -IB sites/l1/gpt-sites-runtime/recipes/numpy-wasip1/prepare.py preflight \
  --archive /path/to/numpy-2.2.6.tar.gz --source /path/to/extracted/numpy-2.2.6
```

`preflight` verifies the official archive digests, selected public source anchors, current regular/canonical source paths, license-presence and the stock template include closure. It does not extract the archive or establish equality of every file in a separately supplied extracted tree. The operator should use a reviewed safe extraction from the exact archive.

## Reproducible profile workflow

The JSON plan lists the actual target ABI probe and consumer compile-only command forms, the exact stock generator/header roster, and the two upstream host codegen commands. Replace bracketed roles with the operator's genuine, verified tool and source paths. Do not use host Python or NumPy headers as target headers.

1. Use the genuine target `pyconfig.h` and source `Include/` established by the companion CPython recipe. Obtain an actual target ABI probe IR using the included `probe.c`. It must describe `wasm32-unknown-wasip1`, little-endian 32-bit pointers and the exact measured 20-field profile.
2. Use the exact selected upstream inputs listed in `profile.json`; retain the upstream notices. For stock `.src` inputs, preserve every existing recursively included stock template under the official source tree, rather than inventing missing include files.
3. Render the public template and one explicit CPU header derivative, without changing the original source. The existing Emscripten branch is preserved. The separate branch applies only when the genuine target compiler defines `__wasi__` and `__wasm32__`. Never define a fake Emscripten macro. This is reversible and does not replace any NumPy algorithms.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/numpy-wasip1/prepare.py render-headers \
  --source /path/to/extracted/numpy-2.2.6 --probe-ir /path/to/probe.ll
```

This emits JSON with the two source-derived headers and hashes; it does not write files. Stage them only in a fresh derived include tree, with the upstream license notices. Copy the official selected installed headers, and run the two exact upstream API generators in a bounded host-standard-library Python process against the selected source closure. Keep their generated H/C files and copy the two generated H files into the derived `include/numpy` tree.

4. For actual compile-only, use the included `consumer.c` and the derived include directory, the target CPython source/config and the official WASI SDK. Preserve the genuine compiler result and independently verify the actual object and dependency evidence. Never link or execute it under this source-preflight recipe.

To check supplied derived outputs:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/numpy-wasip1/prepare.py verify-derived \
  --source /path/to/extracted/numpy-2.2.6 --probe-ir /path/to/probe.ll \
  --derived /path/to/derived-output --consumer-object /path/to/consumer.o
```

The optional object argument checks the exact previously independently typed object pin. A different object hash requires a fresh typed proof, not a declaration that the object is invalid. The verifier checks all 25 installed stock header copies against the supplied source (with the reversible CPU exception), the exact 28-file derived include namespace, config and two generated header copies, and the generated API C/H pins. It does not establish equality of every extracted source file with the archive, original same-attempt custody or a runtime.

Upstream inputs are operator supplied, not bundled here. See NumPy's [official license](https://github.com/numpy/numpy/blob/v2.2.6/LICENSE.txt) and [bundled notices](https://github.com/numpy/numpy/blob/v2.2.6/LICENSES_bundled.txt). Preserve the relevant notices for source/header redistribution.
