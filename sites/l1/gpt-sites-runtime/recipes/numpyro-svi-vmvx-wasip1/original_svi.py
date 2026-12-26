"""PREPARE_ONLY: genuine original NumPyro SVI CPU reference and JAX export.

This source has not been imported or executed. A separately approved exact
host actor must establish the package roots, host versions and custody first.
No target compiler, Wasm runtime, guest, download, installation or repository
mutation is invoked by this module.
"""
ACTIVE = False
HOST_FLOAT_EPS = 2.0 ** -23
FLOAT_BOUND_MULTIPLIER = 32
EXPECTED_JAX = "0.5.3"
EXPECTED_NUMPYRO = "0.18.0"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_host_package_roots(authority):
    """Prospective host-only checks. No package import before activation."""
    require(ACTIVE, "PREPARE_ONLY: exact host approval required")
    import os
    import sys
    import platform
    import importlib.metadata as metadata
    from pathlib import Path

    require(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,
            "require isolated -I -S -B interpreter")
    require(sys.implementation.name == "cpython" and
            sys.implementation.cache_tag == authority["pythonCacheTag"] and
            platform.system() == "Linux" and platform.machine() == "x86_64" and
            platform.python_version() == authority["pythonVersion"] == "3.13.5",
            "exact authorized host ABI")
    require(os.environ.get("JAX_PLATFORMS") == "cpu",
            "explicit CPU case; do not fall back to another platform")
    # No system/user site-packages entries. The separately approved actor
    # supplies exactly the verified source checkout and wheel extraction roots.
    roots = authority["verifiedImportRoots"]
    require(isinstance(roots, list) and len(roots) > 0 and
            len(roots) == len(set(roots)), "exact import root roster")
    root_paths = [Path(x) for x in roots]
    require(all(p.is_absolute() and p.resolve() == p and p.is_dir()
                and not p.is_symlink() for p in root_paths),
            "canonical verified import roots")
    require(not any("site-packages" in Path(x).parts or
                    "dist-packages" in Path(x).parts for x in sys.path),
            "unexpected ambient site package path")
    sys.path[:0] = roots

    expected = {
        "jax": "0.5.3", "jaxlib": "0.5.3", "numpy": "2.2.6",
        "scipy": "1.15.3", "ml-dtypes": "0.5.1",
        "opt-einsum": "3.4.0", "multipledispatch": "1.0.0",
        "tqdm": "4.67.1", "flatbuffers": "25.2.10",
        "absl-py": "2.1.0",
    }
    # This checks the real packaged distribution metadata only in the verified
    # wheel roots. Exact wheel SHA, extraction manifest and ELF custody must
    # already have been established by the outer actor.
    distributions = {}
    for base in authority["verifiedWheelRoots"]:
        require(base in roots, "unverified wheel root")
        for d in metadata.distributions(path=[base]):
            name = d.metadata["Name"].lower().replace("_", "-")
            if name in expected:
                require(name not in distributions, "duplicate distribution")
                distributions[name] = d.version
    require(distributions == expected, "exact selected wheel versions")

    import numpy as np
    import scipy
    import ml_dtypes
    import jax
    import jaxlib
    import numpyro
    import opt_einsum
    import multipledispatch
    import tqdm
    import flatbuffers
    import absl.logging
    from jax import export

    module_roots = authority["verifiedModuleRoot"]
    modules = {
        "numpy": np, "scipy": scipy, "ml_dtypes": ml_dtypes,
        "jax": jax, "jaxlib": jaxlib, "numpyro": numpyro,
        "opt_einsum": opt_einsum, "multipledispatch": multipledispatch,
        "tqdm": tqdm, "flatbuffers": flatbuffers, "absl": absl,
    }
    require(set(module_roots) == set(modules), "module role roster")
    for name, module in modules.items():
        base = Path(module_roots[name])
        p = Path(module.__file__).resolve()
        require(str(base) in roots and p.is_relative_to(base),
                "import from unexpected root: " + name)
    require(numpyro.__version__ == EXPECTED_NUMPYRO and
            jax.__version__ == EXPECTED_JAX and
            jaxlib.__version__ == EXPECTED_JAX and
            np.__version__ == expected["numpy"] and
            scipy.__version__ == expected["scipy"] and
            ml_dtypes.__version__ == expected["ml-dtypes"],
            "runtime version identity")
    require(jax.default_backend() == "cpu", "original CPU case")
    require(jax.config.jax_default_prng_impl == "threefry2x32" and
            jax.config.jax_threefry_partitionable is True and
            jax.config.jax_enable_x64 is False,
            "recorded stock JAX 0.5.3 default PRNG/precision profile")
    return np, jax, export


def make_svi():
    """Exact original model, guide, optimizer and loss; new object each call."""
    import jax.numpy as jnp
    import numpyro
    import numpyro.distributions as d
    from numpyro.infer import SVI, Trace_ELBO, autoguide
    from numpyro.optim import Adam

    def model():
        x = numpyro.sample("x", d.Normal(0., 1.))
        numpyro.sample("y", d.Normal(x, 1.), obs=jnp.array(.5))

    return SVI(model, autoguide.AutoNormal(model), Adam(.05), Trace_ELBO())


def ordered_leaves(jax, tree, prefix):
    paths, treedef = jax.tree_util.tree_flatten_with_path(tree)
    labels = [prefix + jax.tree_util.keystr(path) for path, _ in paths]
    leaves = tuple(value for _, value in paths)
    return labels, leaves, str(treedef)


def run_original(key, collect_labels=False):
    """One actual stock init + ten actual stock updates, no result substitution."""
    import jax
    import jax.numpy as jnp
    svi = make_svi()
    state = svi.init(key)
    # Observation only: retain actual initial state array leaves, not Python
    # optimizer metadata or a precomputed replacement output.
    init_labels, initial, init_tree = ordered_leaves(jax, state, "initial_state")
    losses = []
    step_keys, step_counters, step_optimizer = [], [], []
    chain_labels = None
    chain_tree = None
    for _ in range(10):
        state, loss = svi.update(state)
        losses.append(loss)
        # Read-only observations of the actual chained stock state. Source
        # _NumPyroOptim.init/update stores (iteration, optimizer state).
        step_keys.append(state.rng_key)
        step_counters.append(state.optim_state[0])
        labels, leaves, treedef = ordered_leaves(
            jax, state.optim_state[1], "optimizer_after_each_update")
        if chain_labels is None:
            chain_labels, chain_tree = labels, treedef
        else:
            require(labels == chain_labels and treedef == chain_tree,
                    "stable actual optimizer leaf roster")
        step_optimizer.append(leaves)
    final_labels, final, final_tree = ordered_leaves(jax, state, "final_state")
    param_labels, params, param_tree = ordered_leaves(
        jax, svi.get_params(state), "final_constrained_params")
    chain = (jnp.stack(step_keys), jnp.stack(step_counters)) + tuple(
        jnp.stack([step[i] for step in step_optimizer])
        for i in range(len(chain_labels))
    )
    outputs = (jnp.stack(losses),) + initial + chain + final + params
    if collect_labels:
        return outputs, {
            "labels": ["losses_10_in_order"] + init_labels +
                      ["rng_after_each_update", "counter_after_each_update"] +
                      chain_labels + final_labels + param_labels,
            "initialTree": init_tree, "finalTree": final_tree,
            "optimizerChainTree": chain_tree, "paramTree": param_tree,
            "initialLeaves": len(initial), "finalLeaves": len(final),
            "optimizerChainLeaves": len(chain_labels),
            "constrainedParamLeaves": len(params),
        }
    return outputs


def _host_array_roster(np, outputs, labels):
    arrays = tuple(np.asarray(x) for x in outputs)
    require(len(arrays) == len(labels) and len(set(labels)) == len(labels),
            "exact ordered output labels")
    rows = []
    for label, a in zip(labels, arrays):
        require(a.dtype.name in ("float32", "int32", "uint32", "bool"),
                "unexpected leaf dtype: " + a.dtype.name)
        require(a.size > 0 and a.size <= 1024, "bounded nonempty output leaf")
        if a.dtype.kind == "f":
            require(np.all(np.isfinite(a)), "nonfinite original output leaf")
        rows.append({"label": label, "shape": list(a.shape),
                     "dtype": a.dtype.name, "elements": int(a.size)})
    require(sum(row["elements"] for row in rows) <= 1024,
            "bounded exact output element total")
    return arrays, rows


def _compare_host(np, expected, observed, rows):
    """Predeclared CPU witness: integer/boolean exact, f32 bounded difference."""
    require(len(expected) == len(observed) == len(rows), "exact result roster")
    differences = []
    for a, b, row in zip(expected, observed, rows):
        require(a.shape == b.shape and a.dtype == b.dtype,
                "exact host export dtype/shape")
        if a.dtype.kind == "f":
            da = np.abs(a.astype(np.float64) - b.astype(np.float64))
            lim = FLOAT_BOUND_MULTIPLIER * HOST_FLOAT_EPS * np.maximum(
                1.0, np.abs(a.astype(np.float64)))
            require(np.all(np.isfinite(b)) and np.all(da <= lim),
                    "host export float comparison HOLD")
            differences.append({"label": row["label"],
                                "maxAbsolute": float(np.max(da)),
                                "maxAllowed": float(np.max(lim))})
        else:
            require(np.array_equal(a, b), "exact integer/bool state comparison")
    return differences


def prepare_host_export(authority):
    """Dormant prospective one host reference and one exported-call witness.

    Return Python byte values for the separately approved outer actor to retain
    in a fresh bounded private output. This function never writes any files.
    No VMVX compilation or guest execution is implemented here.
    """
    np, jax, export = check_host_package_roots(authority)
    # Original legacy PRNGKey API, not typed key or externally substituted seed.
    key = jax.random.PRNGKey(3)
    key_impl = jax.random.key_impl(key)
    require(tuple(key.shape) == (2,) and key.dtype.name == "uint32" and
            ((isinstance(key_impl, str) and key_impl == "threefry2x32") or
             repr(key_impl) == "PRNGSpec('threefry2x32')"),
            "actual legacy key ABI")
    reference_raw, labels = run_original(key, collect_labels=True)
    reference, roster = _host_array_roster(np, reference_raw, labels["labels"])
    require(reference[0].shape == (10,) and reference[0].dtype.name == "float32" and
            np.isfinite(float(reference[0][-1])) and jax.default_backend() == "cpu",
            "original final finite-loss/CPU acceptance")
    chain_idx = 1 + labels["initialLeaves"]
    require(reference[chain_idx].shape == (10, 2) and
            reference[chain_idx].dtype.name == "uint32" and
            reference[chain_idx + 1].shape == (10,) and
            reference[chain_idx + 1].dtype.name == "int32" and
            np.array_equal(reference[chain_idx + 1],
                           np.arange(1, 11, dtype=np.int32)),
            "actual ten chained RNG keys and stock optimizer iteration counters")
    # Fresh Python SVI object is created within the trace. Never reuse the
    # reference's mutated guide prototype or constrain_fn.
    spec = jax.ShapeDtypeStruct(key.shape, key.dtype)
    exp = export.export(jax.jit(run_original), platforms=("cpu",),
                        disabled_checks=())(spec)
    require(exp.platforms == ("cpu",) and exp.nr_devices == 1 and
            exp.calling_convention_version == 9 and
            tuple(exp.module_kept_var_idx) == (0,) and
            not exp.ordered_effects and not exp.unordered_effects and
            not exp.disabled_safety_checks and not exp.uses_global_constants,
            "exact single-platform export ABI, dynamic key, no disabled checks")
    require(len(exp.in_avals) == 1 and tuple(exp.in_avals[0].shape) == (2,) and
            exp.in_avals[0].dtype.name == "uint32" and
            len(exp.out_avals) == len(roster), "exact input/output aval roster")
    for aval, row in zip(exp.out_avals, roster):
        require(list(aval.shape) == row["shape"] and aval.dtype.name == row["dtype"],
                "exact export output aval")
    # This is a host execution of the exported program, not a Wasm guest.
    current_raw = exp.call(key)
    current, current_roster = _host_array_roster(
        np, tuple(current_raw), labels["labels"])
    require(current_roster == roster, "host export output same roster")
    differences = _compare_host(np, reference, current, roster)
    mlir_text = exp.mlir_module().encode("utf-8")
    portable = bytes(exp.mlir_module_serialized)
    envelope = bytes(exp.serialize(vjp_order=0))
    # Outer actor determines and enforces exact source/output byte caps before
    # any artifact write; these are only proposed bounded per-role limits.
    require(0 < len(mlir_text) <= authority["maxMlirTextBytes"] and
            0 < len(portable) <= authority["maxPortableBytes"] and
            0 < len(envelope) <= authority["maxExportEnvelopeBytes"],
            "bounded genuine export artifacts")
    return {
        "key": np.asarray(key),
        "reference": reference, "exportedCall": current, "roster": roster,
        "treeLabels": labels, "hostDifferences": differences,
        "mlirText": mlir_text, "stablehloPortable": portable,
        "jaxExportEnvelope": envelope, "hostReferenceRuns": 1,
        "hostExportCalls": 1, "targetCompiler": 0, "guest": 0,
        "originalUpdateCountPerInvocation": 10,
        "hostBackend": "cpu", "callingConvention": 9,
        "dynamicLegacyKey": True,
        "currentEnvironment": {"python": authority["pythonVersion"],
                               "numpy": np.__version__, "jax": jax.__version__,
                               "numpyro": EXPECTED_NUMPYRO},
        "historicalEnvironment": {"python": "3.12.3", "numpy": "2.2.6",
                                  "jax": "0.5.3", "jaxlib": "0.5.3",
                                  "numpyro": "0.18.0", "scipy": "1.15.3"},
        "historicalBaseline": "finite final loss and CPU passed marker only; no numeric value",
        "historicalNumericParityProven": False,
    }


if __name__ == "__main__":
    raise SystemExit("PREPARE_ONLY: no actual invocation or CLI; use separately approved exact outer actor")
