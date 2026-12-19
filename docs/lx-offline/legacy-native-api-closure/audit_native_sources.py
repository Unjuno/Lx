"""Verify fixed public native-API evidence without imports, a guest or network."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re


PINS = {
    "legacy-cases.py": "38887d3f52ed187cabcb4b04152dd3dbd412d003308f5a6e042cd04f19a0c25c",
    "legacy-result.jsonl": "ddc669eeed1e261fe3e259b62df2f5bc914ada593a6f875a04fc3ee5cc122b3e",
    "legacy-wheels.json": "3f2ceecabcbcfa5985943cd305815bf72ae715f4fc536b7d731e236413018839",
    "project-contract.mjs": "a8f70ac26636eddd2008ed8fb1f304ad511cb78220993a393c6eec1550a4e2cd",
    "pywt-meson.build": "275bab0a173445d5a1ef26dcd077c2e6085680c00b6a0c5cc9fa33c794406b22",
    "jaxlib-init.py": "6fc42b0d520d4f116d6c47b94b350eb0aeaf3982de69fb944f212463b24056de",
    "torch-init.py": "9801e75447c7f585545f989f8a21940b60e0c4cc888effb2f08e739664b4b904",
    "v71-acceptance.md": "2ad7d42534b962de238019dfcdd39dc302369d79a834db834ce59be89b3e5d32",
}
MAX_SOURCE_BYTES = 128 * 1024
CASE_IMPORTS = {
    "wavelets": ("wavedec(x,'db2',mode='periodization')", "waverec(c,'db2',mode='periodization')",
                 "np.arange(16,dtype=float)", "atol=1e-10"),
    "jax": ("jax.default_backend()=='cpu'", "jax.jit(jax.grad(", "jnp.array([2.,4.])"),
    "torch": ("torch.set_num_threads(1)", "torch.manual_seed(7)", "torch.version.cuda is None",
              "(x.square().sum()).backward()", "torch.allclose(x.grad,2*x.detach())"),
}
CASE_WHEELS = {
    "wavelets": (("pywavelets", "1.8.0"),),
    "jax": (("jax", "0.5.3"), ("jaxlib", "0.5.3")),
    "torch": (("torch", "2.7.1+cpu"),),
}


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def wheel_tag(name: str) -> str:
    need(name.endswith(".whl") and "/" not in name and "\\" not in name, "wheel basename")
    parts = name[:-4].rsplit("-", 3)
    need(len(parts) == 4 and "-" in parts[0] and all(parts), "wheel tag")
    return "-".join(parts[1:])


def read_inputs(directory: Path) -> dict[str, bytes]:
    out = {}
    for name in PINS:
        with (directory / name).open("rb") as fp:
            data = fp.read(MAX_SOURCE_BYTES + 1)
        need(len(data) <= MAX_SOURCE_BYTES, f"source too large: {name}")
        out[name] = data
    return out


def audit(raw: dict[str, bytes]) -> dict:
    need(raw.keys() == PINS.keys(), "snapshot names differ")
    for name, pin in PINS.items():
        need(len(raw[name]) <= MAX_SOURCE_BYTES and hashlib.sha256(raw[name]).hexdigest() == pin,
             f"pin mismatch: {name}")
    s = {name: data.decode("utf-8") for name, data in raw.items()}
    module = ast.parse(s["legacy-cases.py"])
    declarations = [n.value for n in module.body if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == "CASES" for t in n.targets)]
    need(len(declarations) == 1, "legacy CASES declaration")
    cases = dict(ast.literal_eval(declarations[0]))
    logs = list(enumerate([json.loads(line) for line in s["legacy-result.jsonl"].splitlines()], 1))
    summary = logs[-1][1]
    need(summary["kind"] == "summary" and summary["hosted_calls"] == 0
         and summary["all_cases_recorded"] is True and summary["failures"] == 0,
         "expected original Linux summary")

    wavelets = sorted(re.findall(r"\['(_[a-z]+)', fs\.copyfile\('\1\.pyx'\)\]", s["pywt-meson.build"]))
    need(wavelets == ["_cwt", "_dwt", "_pywt", "_swt"]
         and "py.extension_module" in s["pywt-meson.build"], "PyWavelets native module registry")
    need("import jaxlib.cpu_feature_guard" in s["jaxlib-init.py"]
         and "import jaxlib.xla_client" in s["jaxlib-init.py"]
         and "xla_client._xla.jax_jit" in s["jaxlib-init.py"], "jaxlib native XLA/JIT entry")
    need("from torch._C import *" in s["torch-init.py"]
         and "from torch._C import _initExtension" in s["torch-init.py"], "Torch native initialization")
    project = s["project-contract.mjs"]
    need("'runner_project_run'" in project and "No native extensions or package installation." in project,
         "public project contract")
    need("8,192-byte stored solution" in s["v71-acceptance.md"]
         and "No claim is made that all workloads were rerun" in s["v71-acceptance.md"],
         "historical v71 acceptance scope")

    lock_records = json.loads(s["legacy-wheels.json"])
    native = {"wavelets": wavelets, "jax": ["jaxlib.cpu_feature_guard", "jaxlib.xla_client", "XLA CPU/JIT"],
              "torch": ["torch._C", "CPU autograd"]}
    report = {}
    for name, expressions in CASE_IMPORTS.items():
        need(all(expr in cases[name] for expr in expressions), f"original operation: {name}")
        matching = [(i, r) for i, r in logs if r.get("kind") == "case" and r.get("name") == name]
        need(len(matching) == 1, f"unique legacy result: {name}")
        line, row = matching[0]
        result, terminal = row["result"], row["result"]["result"]
        need(row["pass"] is True and result["state"] == "succeeded" and result["stop_observed"] is True
             and type(terminal["exit_code"]) is int and terminal["exit_code"] == 0, f"legacy terminal: {name}")
        pins = []
        for dist, version in CASE_WHEELS[name]:
            rows = [x for x in lock_records if x["name"].lower() == dist]
            need(len(rows) == 1 and rows[0]["version"] == version, f"locked version: {dist}")
            wheel = rows[0]
            tag = wheel_tag(wheel["filename"])
            if dist == "jax":
                need(tag == "py3-none-any", "pure jax distribution tag")
            else:
                need(tag.startswith("cp312-cp312-manylinux") and tag.endswith("_x86_64"),
                     f"old Linux platform tag: {dist}")
            pins.append({"distribution": dist, **{k: wheel[k] for k in ("version", "filename", "bytes", "sha256")},
                         "tag": tag})
        report[name] = {
            "legacy_linux": {"result_line": line, "state": result["state"],
                             "stop_observed": result["stop_observed"], "exit_code": terminal["exit_code"]},
            "wheels": pins,
            "native_requirements": native[name],
            "legacy_native_wheel_transport": "unsupported",
            "current_v71_case_run_and_readback": "not_established",
        }
    return {
        "schema": "lx.legacy-native-api-evidence/v1", "status": "blocked_pending_target_native_evidence",
        "scope": "static audit of pinned public sources and old receipts only",
        "historical_v71_public_acceptance": "other workloads; not a current native API readback",
        "guests_started": 0, "site_calls": 0, "source_sha256": PINS, "cases": report,
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("captures", type=Path)
    args = p.parse_args()
    try:
        report = audit(read_inputs(args.captures))
    except (ValueError, OSError) as e:
        p.error(str(e))
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
