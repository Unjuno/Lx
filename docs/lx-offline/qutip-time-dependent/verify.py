"""Read back the recorded time-dependent evidence; no guest runs."""
import hashlib
import json
import math
from pathlib import Path
NAMES = ("x", "y", "z", "excited")
TOL = 2e-6

HERE=Path(__file__).resolve().parent
PINS={
    "fixture.py":"3785e92729f6c34fcf33fef479850d83e0fc11f6b9e69cbe86e4a0a6fd47350f",
    "host-oracle.json":"774a44d3a4a4a60ac384a157bd5e7c8664e94bae7e49d798e4e72a5e5c3da3fd",
    "receipt-attempt.json":"804c35240a1f37c276c2d65f3bb5cc9f66571570e07cf69efe85e7040d5bdc53",
    "receipt-terminal.json":"5396e5b7f15139972131a2c37ce39448fb59c8f85e46786e75b7cc44c815e163",
}
LEGACY_TERMINAL="3aca5270d14898976768c606cbfeccc8f1a9f9bd8ed413069ae5178d508bf27e"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    for p,h in PINS.items():
        require(digest((HERE/p).read_bytes())==h,"wrong artifact: "+p)
    legacy_path=HERE.parent/"qutip-public-sesolve/receipt-pass.json"
    if legacy_path.is_file():
        require(digest(legacy_path.read_bytes())==LEGACY_TERMINAL,"legacy receipt changed")
    start,end=(json.loads((HERE/n).read_bytes())
               for n in ("receipt-attempt.json","receipt-terminal.json"))
    require(start["status"]=="started" and start["stop_observed"] is False
            and end["status"]=="time_dependent_public_qutip_pass"
            and end["stop_observed"] and end["guest_calls"]==1 and end["prior_fixture_preserved"],"journal state")
    keys=("wasm_sha256","zip_sha256","loader_sha256","fixture_sha256","fuel_cap")
    require(all(start[k]==end[k] for k in keys) and end["fuel_cap"]==650000000,"inputs changed")
    out=end["out"]
    require(out["exit_code"]==0 and out["termination"] is None and out["fuel_used"]==487422059
            and end["elapsed_ms"]==4063,"unexpected run evidence")
    require(digest(out["stdout"].encode())==
            "4bd01f8f82f64a1b2062db43af981de32ab17a5b75d3965ed1e3ddd9cb80379a",
            "stdout differs")
    rows=[json.loads(t) for t in out["stdout"].splitlines()]
    require(rows==end["results"] and [r["kind"] for r in rows]==
            ["rotating","sampled_cubic","provenance"],"wrong workload proof")
    ref=json.loads((HERE/"host-oracle.json").read_bytes())
    require(ref["native_qubit_executed"] is False and all(0<=x<2e-11 for x in ref["rk4_vs_exact_spinor"].values()),
            "host reference did not independently agree")
    for row,points in zip(rows,(10,8)):
        name=row["kind"]
        m=row["metrics"]
        require(row["status"]=="pass" and m["points"]==points and m["method"]=="scipy zvode adams",
                "wrong solver: "+name)
        require(set(m["observable_error"])==set(m["final"])==set(NAMES),"observables differ")
        require(all(math.isfinite(x) and 0<=x<=TOL for x in
                    [*m["observable_error"].values(),m["absolute_state_error"],
                     m["norm2_error_without_normalization"]]),"observable/state mismatch")
        require(all(abs(m["final"][n]-ref["final_expected"][name][n])<=TOL for n in NAMES),
                "final state disagrees with independent reference")
    require(abs(rows[0]["metrics"]["commutator_frobenius"]-ref["commutator_frobenius"])<1e-13,
            "commutator mismatch")
    require(rows[1]["metrics"]["knot_count"]==7 and rows[1]["metrics"]["interpolation_error"]<1e-12,
            "sampled interpolation mismatch")
    require(rows[2]["vode"]=="scipy.integrate._vode" and rows[2]["scipy_spline"]=="scipy.interpolate._dierckx"
            and rows[2]["qutip_version"]=="5.2.0","unexpected native provider")
    print("PASS: recorded driven-Hamiltonian and interpolated-pulse observables, state errors and native identity")


if __name__=="__main__":
    main()
