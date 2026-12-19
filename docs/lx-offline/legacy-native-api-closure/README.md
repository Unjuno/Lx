# Original PyWavelets, JAX and Torch: native dependency boundary

All three fixed cases succeeded in the original Linux CPU runtime. None of
these three cases has verified current Sites execution and saved-result
readback in the sources checked here. This comparison does not assert that
a target build is impossible or that any current Site is down.

| Old case | Exact exercise | First missing evidence for the original API on LX |
| --- | --- | --- |
| PyWavelets 1.8.0 | 16-point ramp, db2, periodization, multilevel decomposition and reconstruction | A genuine CPython/WASI build and static registration of the four upstream Cython modules (_cwt, _dwt, _pywt, _swt), linked against the target CPython/NumPy and existing LX metering inputs. The prior standalone 3,131-byte C kernel and numerical transport diagnostic are not this binding. |
| JAX 0.5.3 and jaxlib 0.5.3 | CPU backend; JIT of gradient of sum of squares at [1, 2] gives [2, 4] | A compatible, verifiable jaxlib/XLA CPU client and compiled execution in the target runtime. The pure jax wheel imports the native dependency; an analytical gradient or eager-only replacement is not this case. |
| Torch 2.7.1+cpu | CPU/no CUDA, one thread, seed 7; square, sum and backward on the 2×2 tensor | A compatible, verifiable native torch._C CPU/autograd closure. Manual multiplication would agree with [2,4;6,8] but would not exercise that API. |

The old native wheels are CPython 3.12 manylinux x86-64 assets, not the LX
WASI target. The separate public Project contract disallows native
extensions or installation. The historical v71 acceptance describes other
jobs; it is not a current byte-level dependency, worker, or storage
readback. Do not substitute a directory upload, a numerically equivalent
kernel, another engine, or a package import for this evidence.

**Smallest next decision:** prefer PyWavelets. First obtain the matching
WASI SDK 34, target CPython 3.15.2 headers/pyconfig and relocatable link
inputs, target NumPy 2.5.4 C headers, and the existing registration/metering
recipe. Start with one bounded static link/registration checkpoint, not
three cold builds. A module-only link is a checkpoint, not a completed
original API. Then run the genuine original input on one pinned local LX
pair with independent coefficient and reconstruction checks. Formal
Sites execution and same-attempt stored-result reads are separately
approved and verified. Leave JAX and Torch blocked unless those authentic
native target closures become available. The broader [native
preflight](../legacy-operation-ledger/NATIVE-PREFLIGHT.md) still applies.

## Reproduce the evidence audit

Copy the eight exact public files below as data, preserving their bytes.
The auditor uses only the Python standard library. It never executes
the captured code, imports the three packages, downloads wheels,
or connects to a Site. The emitted [evidence](evidence.json) is a
deterministic static audit, not a new numerical run.

| Local filename | Immutable reference / upstream release |
| --- | --- |
| legacy-cases.py | [Old fixture, lines 15–18](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L15-L18) |
| legacy-result.jsonl | [Old terminal records, lines 5/7/8](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verification.jsonl#L5-L8) |
| legacy-wheels.json | [Old resolved wheel lock](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/wheel-lock.json) |
| project-contract.mjs | [Separate public Project declaration](https://github.com/Unjuno/Lx/blob/352b19b93ca2f726aa1b6d3182d4fd2be3a91cdb/research-runner.mjs) |
| v71-acceptance.md | [Historical production acceptance](https://github.com/Unjuno/Lx/blob/ef673b7a5298699e452f434823231b21d6b450c5/sites/l1/production-acceptance-v71.md) |
| pywt-meson.build | [PyWavelets 1.8.0 extension registrations](https://github.com/PyWavelets/pywt/blob/v1.8.0/pywt/_extensions/meson.build#L96-L110) |
| jaxlib-init.py | [JAX 0.5.3 native library imports](https://github.com/jax-ml/jax/blob/jax-v0.5.3/jax/_src/lib/__init__.py#L80-L94) |
| torch-init.py | [Torch 2.7.1 native initialization](https://github.com/pytorch/pytorch/blob/v2.7.1/torch/__init__.py#L392-L409) |

    p=docs/lx-offline/legacy-native-api-closure
    python3 -IB "$p/audit_native_sources.py" CAPTURE_DIRECTORY
    LX_NATIVE_AUDIT_INPUTS=CAPTURE_DIRECTORY python3 -IB -m unittest discover -s "$p" -p test_audit.py

The capture suite includes exact pins and rejection of a changed byte in
each source. Without the captures, only the wheel-tag tests run.
