"""Verify text records only. Never invokes a compiler, linker, or guest."""
from hashlib import sha256
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PIN = {
    "receipt-attempt.json": "a87b50313d5870bb6d1e636bff4ded4c1b472727b890c3b336ad8d42c4c8a49c",
    "receipt-pass.json": "3aca5270d14898976768c606cbfeccc8f1a9f9bd8ed413069ae5178d508bf27e",
    "fixture.py": "ed71474f30003573431c8decf466ae2d88449e28683dd634e72e7e0c018bc2f7",
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify():
    for name, expected in PIN.items():
        require(sha256((ROOT/name).read_bytes()).hexdigest()==expected, f"record mismatch: {name}")
    start,terminal,evidence=[json.loads((ROOT/n).read_bytes())
                             for n in ("receipt-attempt.json","receipt-pass.json","evidence.json")]
    require(start["status"]=="started" and start["stop_observed"] is False, "start state")
    require(terminal["status"]=="public_qobj_and_legacy_sesolve_pass"
            and terminal["stop_observed"] is True and terminal["guest_calls"]==1,
            "no unique completed pass")
    keys=("wasm_sha256","zip_sha256","loader_sha256","fixture_sha256","fuel_cap")
    require(all(start[k]==terminal[k] for k in keys) and start["fixture_sha256"]==PIN["fixture.py"],
            "start/terminal inputs differ")
    out=terminal["out"]
    require(out["exit_code"]==0 and out["termination"] is None and terminal["error"] is None,"guest failed")
    require(out["fuel_used"]==486322126 and terminal["fuel_cap"]==650000000
            and evidence["native"]["memory_max_mib"]==96, "limits differ")
    value=json.loads(out["stdout"])
    require(value==terminal["value"] and value["version"]=="5.2.0" and value["idxint_bits"]==32
            and value["method"]=="scipy zvode adams" and value["gram_trace"]==24, "output identity")
    require(value["qobj_git_blob"]=="a9f1e6cd40f0ccf696c4b1bfce31940f928ca4f5"
            and value["sesolve_git_blob"]=="50e9f1f39ca49e7ec499d996234a95a8a5072c87","upstream identity")
    observed=value["expectation"]
    require(len(observed)==2 and all(abs(a-math.cos(t))<=1e-5 for a,t in zip(observed,(0,math.pi))),
            "legacy observable differs")
    for err in ("sesolve_error","grid_error","phase_observable_error","phase_state_norm_error"):
        require(math.isfinite(value[err]) and 0<=value[err]<=1e-5, err)
    prior=evidence["prior_guest_observations"]
    require(len(prior)==2 and {r["blocker"] for r in prior}==
            {"optional_mkl_discovery","optional_coefficient_cache"},"prior stages differ")
    require(all(r["stop_observed"] and r["guest_calls"]==1 and r["exit_code"]==1
                and r["wasm_sha256"]==terminal["wasm_sha256"] for r in prior),
            "earlier attempts were not reconciled")
    native=evidence["native"]
    require(len(evidence["objects"])==27 and native["registrations"]==83 and native["imports"]==42
            and native["wasm_sha256"]==terminal["wasm_sha256"] and native["strong_collisions"]=={},
            "native evidence differs")
    print("PASS: pinned text evidence, unchanged limits, reconciled prior stops, and recorded observables")


if __name__=="__main__":
    verify()
