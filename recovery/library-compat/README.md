# L1: reusable pure-Python dependency bundles (candidate)

Scope: broaden library choice without per-library Worker rebuilds. The canonical v68 restore remains unchanged. No Site, job history, input data, credentials or quota changes are made by this code.

## Current v68-compatible path

Use locally downloaded, explicitly reviewed wheels with trusted SHA-256 values from the source release. The converter reads bytes only, never imports the wheel, contacts a network or installs anything. Python 3.10+ and packaging 25.0 (local conversion dependency) are needed.

```sh
python dispatch/prepare_wheels.py --wheel WHEEL_SHA256 package-1.0-py3-none-any.whl --output dependency.zip > bundle.json
```

Repeat --wheel SHA256 PATH to combine a compatible group in one ZIP. The output JSON records original hashes, versions, Requires-Python, Requires-Dist, omitted typing files, output byte count and dataset_id (SHA-256). Dependency resolution is explicitly not performed: choose and pin all required transitive wheels, and check markers/extras against the actual WASI environment. Never treat a successful conversion as an import test.

The default v68 profile emits only existing permitted entry types. It preserves license bytes, omits distribution metadata and typing-only files (reported), and refuses unsupported package resources rather than silently discarding them. It checks purelib, tags, Python 3.15.2, archive paths, duplicates, and all existing 256 KiB compressed / 2 MiB expanded / 128-entry limits. Native wheels, installation layouts, and colliding paths are rejected. ZIP bytes are deterministic with the same inputs and compressor version. Wheels that need native extensions, full filesystem paths, sockets, threads or unsupported standard-library facilities remain unverified or unsupported.

An authorized operator can later register the ZIP using the existing private MCP dataset/segmented transfer procedure, verify dataset_id, and pass the content ID via inputs.dependency_ids (up to three ZIPs) to runner_submit_site_wasi. Use the original request ID for receipt lookup and collect by job ID. This branch does not perform registration or execution.

## Optional resource-aware runtime candidate (not v68)

Some wheels need .lark, .toml, .md or other resources and importlib.metadata. The opt-in resources profile preserves a restricted set of resource suffixes, METADATA and WHEEL. It deliberately does not keep the original RECORD because the archive has changed. It does not allow native extensions, .pth or wheel installation. Existing byte, entry, memory, fuel, and isolation restrictions remain unchanged.

Apply the exact-source overlay only in a disposable, locally restored v68 directory. The script first checks both source fragments, refuses mismatch or repeated application, and changes only the two local files. It does not alter the canonical restore or publish anything.

```sh
python recovery/library-compat/apply_resources.py RESTORED_DIRECTORY --check
python recovery/library-compat/apply_resources.py RESTORED_DIRECTORY
```

Rebuild and stamp the candidate with the existing recovery/restore-v68.sh build steps; validate the artifact and record the new build separately. Require capabilities.bundle_resource_profile == resources before using resource-profile ZIPs. The resource profile is not supported by currently deployed v68.

## Validation and release gates

```sh
(cd dispatch && python -m unittest -v test_prepare_wheels)
(cd recovery/library-compat && python -m unittest -v test_apply_resources)
```

Local development checks: six unit tests passed on CPython 3.13.5 / packaging 25.0. Synthetic wheel fixtures exercise deterministic repacking, multiple distributions, zipimport, metadata/resources, invalid hash, path traversal, duplicate distributions, size/entry limits, native/ABI rejection and no overwrite. Separately, installed distribution files were reconstructed as local test-wheel fixtures (not original PyPI wheels). v68-profile local CPython canaries passed for six 1.17.0, decorator 5.3.1, iniconfig 2.3.0, more-itertools 11.1.0, attrs 26.1.0, toolz 1.1.0, packaging 25.0; resource-profile local CPython canaries passed for Lark 1.3.1 (bundled common grammar) and pyparsing 3.3.2. These do not prove WASI compatibility. Original PyPI wheel verification, full v68 reconstruction, WASI regression tests, and hosted acceptance remain pending.

Before release: run the unchanged v68 restoration and baseline canaries, test the resource overlay on actual reconstructed sources, run genuine CPython/WASI with an immutable package/resource ZIP and numerical or parser assertions, compare base NumPy/SciPy fuel and timings, and verify invalid archives and legacy bundles. Test a fresh authorized MCP receipt, terminal result and artifact only after explicit approval. Keep L2-L10 untouched until L1 is validated. Do not call this a deployed release.
