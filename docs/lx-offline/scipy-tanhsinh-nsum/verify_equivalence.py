"""Independently verify a saved public-v38 SciPy receipt; no WASI execution."""
import argparse
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WASM = "fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096"
ZIP = "f5117df147ff477e1b796249a3c28352ae3dd2e055eaf75b4b667a8063f803e9"
FIXTURE = "224bc47ab4bb7ef8fd1c3a2ddbe49a8b0ed197bebd55f535e84dcdce10f9c776"
ARCHIVED = "8dfa5f18a752d9d7567eabac9f6c9be66526b2f1cb43ada6e40d8d9b92a02fd4"


def demand(condition, message):
    if not condition:
        raise ValueError(message)


def verify(record, archived_bytes):
    demand(sha256(archived_bytes).hexdigest() == ARCHIVED, "wrong archived receipt")
    historical = json.loads(archived_bytes)
    guest = record["execution"]
    demand(guest["profile"] == "public-v38" and guest["wasm"] == WASM
           and guest["zip"] == ZIP and guest["fixture"] == FIXTURE, "wrong runtime or fixture")
    demand(guest["state"] == "terminal" and guest["verified"] is True and guest["instances"] == 1
           and guest["exit_code"] == 0 and guest["termination"] is None and guest["stderr"] == "",
           "guest did not finish successfully")
    demand(guest["fuel_cap"] == 650000000 and 0 < guest["fuel_used"] <= guest["fuel_cap"]
           and guest["memory_max_mib"] == 96 and len(guest["stdout"].encode()) <= 4000,
           "resource limit mismatch")
    digest = sha256(guest["stdout"].encode()).hexdigest()
    demand(digest == record["candidate_stdout_sha256"], "stored stdout SHA-256 mismatch")
    old = json.loads(historical["stdout"], parse_float=Decimal)
    new = json.loads(guest["stdout"], parse_float=Decimal)
    demand(new["scipy"] == old["scipy"] == "1.18.1", "wrong SciPy version")
    with localcontext() as ctx:
        ctx.prec = 60
        pi = Decimal("3.1415926535897932384626433832795028841971693993751058209749445923")
        finite = sum(Fraction(1, n*(n+3)) for n in range(2, 15, 3))
        references = {
            "finite_stride": (Decimal(finite.numerator) / finite.denominator, Decimal("2e-12")),
            "infinite_tail": (Decimal(1) / (2**6), Decimal("2e-10")),
            "log_gaussian": (-Decimal(800) + pi.sqrt().ln(), Decimal("2e-10")),
            "singular_endpoint": (pi / 2, Decimal("2e-10")),
        }
        demand(set(new["cases"]) == set(old["cases"]) == set(references), "case inventory mismatch")
        results = {}
        for key, (ref, tol) in references.items():
            row, baseline = new["cases"][key], old["cases"][key]
            for observed in (row, baseline):
                demand(observed["status"] == 0 and observed["success"] is True
                       and observed["nfev"] > 0 and Decimal(observed["value"]).is_finite(), key)
            measured = Decimal(row["value"])
            error = abs(measured - ref)
            history = abs(measured - Decimal(baseline["value"]))
            demand(error <= tol and history <= tol, f"numerical mismatch: {key}")
            results[key] = {"analytic_error": str(error), "archived_error": str(history), "atol": str(tol)}
    return {"cases": results, "stdout_byte_identical": guest["stdout"] == historical["stdout"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terminal", type=Path, nargs="?", default=ROOT / "public-v38-validation/terminal.json")
    args = parser.parse_args()
    print(json.dumps(verify(json.loads(args.terminal.read_bytes()), (ROOT / "guest-terminal.json").read_bytes()),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
