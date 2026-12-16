"""Verify text evidence for two actual mesolve tests and sesolve regression."""
from hashlib import sha256
import json
import math
from pathlib import Path

HERE=Path(__file__).resolve().parent
PINS={
    "fixture.py":"f14ea6f27d63b7d4649a19c26cae91cbf1a57767154845a56549db7765196e6f",
    "receipt-attempt.json":"ca35fbe977f1cabc479b98806c7a2d8aa8bc79f445ea98f3ee6b6e27a4caf918",
    "receipt-terminal.json":"c2673cced88de8d434fac66fed6f268d1da052b48efa82ba39ca04c12496cfd3",
    "host-oracle.json":"56f539ac1715a7778ffa8f0f867d86df61c1972fea36ff04567d6f5e2718ca37",
    "overlay.py":"cd20a09ba8dce3662832adee04b05a559115110f7291a1b8dfc7e0990d651ecb",
    "overlay-preflight.json":"81992c94b1b980bfa733bab4f588763167b037b9f518cdef971671a164da7967",
}
MESOLVE="ad24b095e6f7139b026a4d7c7df8bb42d7dc5a14"
SESOLVE="50e9f1f39ca49e7ec499d996234a95a8a5072c87"
SUPER="706c2826b72aaf7a837d9359cd8abe8075471d04"
NAMES={"ground","excited","x","y","z"}


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def digest(b):
    return sha256(b).hexdigest()


def main():
    for f,h in PINS.items():
        require(digest((HERE/f).read_bytes())==h,"file mismatch: "+f)
    start,terminal,overlay,oracle=[json.loads((HERE/n).read_bytes()) for n in
        ("receipt-attempt.json","receipt-terminal.json","overlay-preflight.json","host-oracle.json")]
    require(start["status"]=="started" and start["stop_observed"] is False
            and terminal["status"]=="open_system_public_mesolve_pass" and terminal["stop_observed"] is True
            and terminal["guest_calls"]==1 and terminal["prior_fixtures_preserved"],"one-shot status")
    for k in ("wasm_sha256","zip_sha256","loader_sha256","fixture_sha256","fuel_cap"):
        require(start[k]==terminal[k],"runtime mismatch: "+k)
    for k in ("wasm_sha256","zip_sha256","fuel_cap"):
        require(overlay[k]==terminal[k],"overlay mismatch: "+k)
    require(overlay["added_member"]=="qutip/solver/mesolve.py"
            and overlay["changed_member"]=="qutip/solver/__init__.py"
            and overlay["source_git_blob"]==MESOLVE and overlay["unchanged_sesolve_git_blob"]==SESOLVE
            and overlay["built_or_linked"] is False and overlay["guest_executed"] is False
            and overlay["memory_max_mib"]==96 and overlay["fuel_cap"]==650000000,
            "native limits or overlay scope differs")
    require(oracle["kind"]=="independent_host_lindblad_oracle" and not oracle["native_mesolve_executed"]
            and all(0<=e<5e-11 for e in oracle["rk4_vs_exact_density"].values()),"host oracle")
    out=terminal["out"]
    require(out["exit_code"]==0 and out["termination"] is None and out["fuel_used"]==488440638
            and terminal["elapsed_ms"]==4768 and terminal["error"] is None,"guest status")
    require(digest(out["stdout"].encode())==
            "138282bd4a771ed6b7d139d132445f16510ffbe600de19ec43f0edd190d6c6fa","stdout mismatch")
    rows=[json.loads(s) for s in out["stdout"].splitlines()]
    require(rows==terminal["results"] and [r["kind"] for r in rows]==
            ["damping_dephasing","thermal_balance","provenance"],"workloads differ")
    for row in rows[:2]:
        m=row["metrics"]
        require(row["status"]=="pass" and m["points"]==8 and m["num_collapse"]==2
                and m["method"]=="scipy zvode adams","solver evidence")
        require(all(math.isfinite(m[k]) and 0<=m[k]<=2e-8 for k in ("trace_error","hermiticity_error"))
                and m["min_eigenvalue"]>=0 and m["min_eigenvalue_after_initial"]>0,
                "raw density invariants")
        require(set(m["observable_error"])==set(m["final"])==NAMES,"missing observables")
        require(all(0<=v<=2e-6 for v in [m["matrix_error"],m["eigenvalue_error"],*m["observable_error"].values()]),
                "analytic mismatch")
        ref=oracle["final_expected"][row["kind"]]
        require(all(abs(m["final"][k]-ref[k])<=2e-6 for k in NAMES),"final state disagrees with independent reference")
    p=rows[2]
    require(p["mesolve_git_blob"]==MESOLVE and p["sesolve_git_blob"]==SESOLVE
            and p["superoperator_git_blob"]==SUPER and p["vode"]=="scipy.integrate._vode"
            and p["qutip_version"]=="5.2.0" and 0<=p["closed_regression_error"]<=2e-6,
            "genuine source/platform or closed regression differs")
    print("PASS: mesolve text evidence, density invariants, and preserved sesolve")


if __name__=="__main__":
    main()
