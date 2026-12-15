"""Verify one saved bounded guest without launching another job."""
from hashlib import sha256
from pathlib import Path
import json, sys

def check(where):
    d = Path(__file__).resolve().parent
    start = json.loads((where / "started.json").read_bytes())
    end = json.loads((where / "terminal.json").read_bytes())
    def digest(data):
        return sha256(data).hexdigest()
    assert all(end[k] == v for k,v in start.items())
    assert end["scope"] == "local_wasi_pair_A_generic_hdbscan_six_returns"
    assert end["hosted"] is False and end["fresh_guest_count"] == 1
    assert end["wasm_sha256"] == "03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652"
    assert end["stdlib_sha256"] == "b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1"
    assert end["loader_sha256"] == "a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83"
    assert end["project_sha256"] == "6fc421c39d6110a1d03f8b931ca23f315e7e2071edb0ec83b10dcf914a23ff98"
    for f,k in [("fixed.py", "fixed_sha256"), ("run.mjs", "runner_sha256")]:
        assert digest((d/f).read_bytes()) == end[k]
    result = end["result"]
    assert end["fuel_cap"] == 650_000_000 and 0 < result["fuel_used"] <= end["fuel_cap"]
    assert result["exit_code"] == 0 and result["stderr"] == "" and result["termination"] is None
    data = result["stdout"].encode()
    assert (len(data), digest(data)) == (end["stdout_bytes"],end["stdout_sha256"])
    ref = (d/"host.json").read_bytes()
    assert digest(ref) == "00a61880206c7a380c47e9f1e2ab3b2416fbc4f1595c1502328ad56e5c623aa0"
    assert json.loads(data) == json.loads(ref)
    print("PASS: both fixtures match all six normalized returns")

if __name__ == "__main__":
    check(Path(sys.argv[1]))
