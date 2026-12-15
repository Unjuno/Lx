"""Read back the second, distinct QuTiP 5.2.0 release-prefix receipt."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parent
PINS = {
    "build_release_prefix.py": "c490095f4aacb310194acb9c5d71c040b025858e84b42d494213d9e327bbc5db",
    "import_release_prefix.py": "3bd857e8748a168a93bb4540f85df8ce20d06fe49e18a0282339bc8b8d537826",
    "oracle.py": "07747cd3924ed4cfba2977a1c3c0fffb00c7c0fcb2f31aa22fce6c2176d23e83",
    "run_once.mjs": "0cd417f61b8a4e0d7d6e8127140bf5d228fb8f07fabe68b46c92d4c1589e051c",
    "qobj_next.py": "9246edb030f12c653168029bff70c2b17a9f9a71dc4bb95cab3db9ffe8e53a85",
    "qobj-release-attempt.json": "591db20095ad8b78f7fa049e7c03aa7e4300309b030c23cf3d4b49abd8b4f1df",
    "qobj-release-terminal.json": "05529c49e5fbe44427135389f314ee3ed5d1780ad2d5b20d0b335183da0cc7da",
}


def check(value, why):
    if not value:
        raise ValueError(why)


def main():
    for name, expected in PINS.items():
        check(sha256((ROOT / name).read_bytes()).hexdigest() == expected, "digest: " + name)
    staged = json.loads((ROOT/"qobj-release-attempt.json").read_bytes())
    receipt = json.loads((ROOT/"qobj-release-terminal.json").read_bytes())
    check(staged.pop("state") == "invocation_pending_or_started"
          and all(receipt[k] == v for k,v in staged.items()), "journal mismatch")
    check(receipt["guest_calls"] == 1 and receipt["stop_observed"] is True
          and receipt["package_pass"] is False and receipt["public_qobj_executed"] is False
          and receipt["hosted_transfer"] is False, "not a QuTiP or Sites pass")
    check(receipt["fuel_cap"] == 520000000 and 0 < receipt["fuel_used"] <= receipt["fuel_cap"]
          and receipt["memory_max_mib"] == 96, "bounded guest")
    raw = receipt["stdout"].encode()
    check(len(raw) == receipt["stdout_bytes"] <= receipt["stdout_cap_bytes"]
          and sha256(raw).hexdigest() == receipt["stdout_sha256"], "stdout evidence")
    check(len(receipt["stderr"].encode()) == receipt["stderr_bytes"] <= receipt["stderr_cap_bytes"],
          "stderr evidence")
    verify_genuine_blocker = run_path(str(ROOT/"oracle.py"))["validate"]
    if receipt["verified_expected_blocker"] is True:
        check(receipt["exit_code"] == 0 and receipt["termination"] is None
              and receipt["stderr_bytes"] == 0, "observation exit")
        data = json.loads(raw)
        check(verify_genuine_blocker(data) == receipt["oracle_errors"]
              and receipt["observed_module_not_found"] == data["module_not_found"],
              "blocker observation")
        negatives = 0
        for key, wrong in {"scope":"complete","public_qobj_executed":True,
                           "qutip_version_loaded":None,"source_frames":[],
                           "module_not_found":"qutip.version","warnings":[0]}.items():
            mutant = deepcopy(data)
            mutant[key] = wrong
            try:
                verify_genuine_blocker(mutant)
            except ValueError:
                negatives += 1
            else:
                raise ValueError("oracle accepts a false scope or outcome")
        check(negatives == 6, "negative control count")
    else:
        negatives = 0
        check(receipt["oracle_errors"] is None, "unexpected evidence is not verified")
    ref = run_path(str(ROOT/"qobj_next.py"))["reference"]()
    check(ref == [[14,3+1j],[3-1j,10]], "future Qobj acceptance oracle")
    print(json.dumps({"readback": "PASS", "expected_blocker_matched": receipt["verified_expected_blocker"],
                      "observed_module_not_found": receipt["observed_module_not_found"],
                      "package_pass": False, "new_guest_calls": 0, "negative_controls": negatives},
                     sort_keys=True))


if __name__ == "__main__":
    main()
