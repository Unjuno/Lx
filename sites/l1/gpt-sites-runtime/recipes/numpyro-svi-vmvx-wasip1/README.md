# Original NumPyro SVI: source and host-wheel preflight for the VMVX route

This is a **source-preflight** recipe for the existing LX WASIp1-oriented
migration. It does not install or import NumPyro/JAX, extract a wheel, execute
the native host source, invoke IREE or another compiler, link a runtime,
dispatch a Wasm guest, save a private result, or modify a Site.

## Exact original case and measured scope

The original public legacy check is
[`recovery/linux-cpu/verify_science_plus.py`](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_science_plus.py#L15),
at the pinned legacy commit in the profile. It calls stock NumPyro 0.18.0
and JAX/JAXlib 0.5.3:

- latent `x` sampled from Normal(0, 1), observation `y` from
  Normal(x, 1) with observed value 0.5;
- AutoNormal guide, Adam(0.05), Trace_ELBO, and
  `svi.init(jax.random.PRNGKey(3))`;
- ten chained calls to `svi.update(state)`. The old acceptance was
  finite final loss and CPU backend, not an independently recorded numeric
  final-loss baseline.

The reported measured current-host route runs the actual stock model, guide,
optimizer, RNG splitting and loss, once for the native reference and once
through a genuine dynamic-key JAX export call. Twenty-seven ordered arrays
(120 elements) include ten losses, initial and final state leaves, each
chained RNG key, optimizer iteration and optimizer payload after each of the
ten calls, and final constrained parameters. The current host comparison
checks exact shapes/dtypes and integer values, and finite f32 values within a
predeclared per-element bound. It is not a handwritten optimizer, an analytic
replacement, a fixed final loss, or proof of parity with the historical
environment.

The historical Python version was 3.12.3. The measured current host uses
CPython 3.13.5, NumPy 2.2.6, SciPy 1.15.3 and the exact selected host wheel lock
in this recipe. The original historical result did not retain a numeric
baseline, so the current native reference is a distinct measured reference.

A genuine corrected IREE VMVX compile of the dynamic StableHLO export and an
independent structural artifact check were also reported. The VM bytecode
entry has one buffer-view reference input and 27 result references, and the
external ABI includes a rank-one unsigned 32-bit key and three unsigned result
tensors. The VMVX executable entry conventions were structurally checked.
This is **compile/ABI evidence**, not a Wasm calculation result, a complete
target CPython/JAX/JAXlib/NumPyro port, a full runtime verifier, or formal Site
qualification. This package supplies no executable module, runtime, private
result, or private artifact identity.

## Official public inputs

The lock records the pinned NumPyro source package subtree, all 87 stock Git
blob identities (1,366,075 selected source bytes), and six additional exact
SHA-256 checks for the core source roles. The verifier reconstructs the
package subtree's Git hash from the actual verified blobs. A full Git
checkout outside the package directory is not certified or traversed.

The ten exact selected compatible host wheels are public PyPI assets with
official filenames, versions, exact sizes, SHA-256 and core METADATA
SHA-256 values. They total 166,363,626 compressed bytes. In particular the
selected NumPy wheel is 2.2.6, not a different version acquired during an
earlier experiment. The lock includes the direct official asset URLs for
operator verification; this recipe never downloads them.

The wheel verifier checks the full compressed archive SHA, then reads the
ZIP directory and exact ordinary regular member contents against the wheel's
RECORD SHA/size roster and core METADATA identity. It rejects ambiguous paths,
symlinks, duplicates, unsafe members, unexpected relocation requirements and
bounded expansion overruns. It does not extract or install any wheel,
execute entrypoints or scripts, or activate .pth files. It reads the
compressed archive for its SHA and reads the selected members for ZIP/RECORD
verification; it does not claim the whole physical archive is read only once.
An operator must separately arrange and verify the actual isolated host
environment and native dynamic-library prerequisites.

See [upstream notices](UPSTREAM-NOTICE.md). No upstream package code or wheel
binary is redistributed by this package.

## Offline preflight

Use the existing recipe dispatcher and absolute operator paths:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py check numpyro-svi-vmvx-wasip1
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py test numpyro-svi-vmvx-wasip1
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run numpyro-svi-vmvx-wasip1 prepare_source.py -- profile
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run numpyro-svi-vmvx-wasip1 prepare_source.py -- \
  verify-source --source /path/to/pinned-numpyro-checkout
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run numpyro-svi-vmvx-wasip1 prepare_source.py -- \
  verify-wheels --wheelhouse /path/to/verified-official-wheelhouse
```

The optional manual wheel preflight streams and verifies all selected member
contents without extraction. Existing CI tests never download or read the
real large wheels; they use tiny synthetic stdlib fixtures.

The supplied `original_svi.py` is an inert, pinned source-level design
of the original reference and genuine dynamic export. It does not run from
the dispatcher and contains no active command-line execution. A separate
controlled operator process would need the exact verified NumPyro source,
selected isolated wheel roots, host ABI and native dependencies, explicit CPU
configuration, limits, and permission to execute the actual scientific code.

## Separate VMVX compilation and target execution prerequisites

The compatible official native IREE release and pinned runtime source
profile are recorded in this lock and the existing
[fixed-JAX IREE source recipe](../iree-jax-vmvx-wasip1/README.md). Obtain and
verify the operator-local compiler independently. The source-preflight
package invokes no compiler; the following is the separately measured
target command profile, not an executable recipe entrypoint:

```sh
iree-compile --iree-input-type=stablehlo \
  --iree-hal-target-device=local \
  --iree-hal-local-target-device-backends=vmvx \
  --iree-opt-const-eval=false \
  /path/to/verified-dynamic-export.mlir -o /path/to/new-output.vmfb
```

The optional compile-time constant-evaluation JIT is explicitly disabled.
The pinned IREE compiler picks a separate host backend for such eager
evaluation; it may otherwise use a native host linker despite the VMVX
target selection. This flag leaves genuine global initializer computation
to the target module rather than substituting a host-computed result. It
does not change the selected VMVX target or replace the original dynamic
calculation.

The target input is the actual legacy key produced by the stock key API, not
a constant final result. A separately authorized compatible IREE local-sync
VMVX runtime and genuine Worker host are required to dispatch that artifact.
A proper target numerical check must compare every ordered tensor against
the independently verified current reference, maintain its unsigned
encodings and exact integer state, and account for the stock runtime's
six-significant-digit float display when evaluating actual printed f32
values. It must retain the same actual attempt evidence and independently
verify it; no target calculation or saved result is certified by this
source-only package.

No public recipe test, successful host export, successful target compile,
or structural ABI verification is a substitute for actual target
calculation and numerical verification.
