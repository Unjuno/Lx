#!/usr/bin/env python3
"""Independent exact-pair positives and same-length rejection, no guest."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
GATE=HERE/"verify-kmeans-pair.py"
assert GATE.is_file(),"pairing verifier is not implemented"
good_wasm,good_zip,runner=map(Path,sys.argv[1:])
def invoke(wasm,stdlib,root=runner):
    return subprocess.run([sys.executable,"-IB",GATE,"--wasm",wasm,"--python-zip",stdlib,
                           "--runner-dir",root],capture_output=True,timeout=30)
good=invoke(good_wasm,good_zip)
assert good.returncode==0,good.stderr
record=json.loads(good.stdout)
assert record["guest_starts"]==0 and record["wasm_compiled"] is False
assert record["python_zip"]["sha256"]=="7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3"
assert record["metered_wasm"]["sha256"]=="0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819"
assert record["runner_files_verified"]==10
cases=[]
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp)
    wrong_zip=base/"same-size-wrong.zip"
    wrong_wasm=base/"same-size-wrong.wasm"
    for p,head,good_path in ((wrong_zip,b"PK\x03\x04",good_zip),
                             (wrong_wasm,b"\x00asm\x01\x00\x00\x00",good_wasm)):
        with p.open("xb") as out:
            out.write(head)
            out.truncate(good_path.stat().st_size)
    for r,label,expected in [
        (invoke(good_wasm,wrong_zip),"same-length wrong ZIP",b"Python ZIP SHA-256 mismatch"),
        (invoke(wrong_wasm,good_zip),"same-length wrong Wasm",b"metered Wasm SHA-256 mismatch"),
        (invoke(good_wasm,base/"missing.zip"),"missing ZIP",b"missing.zip"),
        (invoke(good_wasm,good_zip,base/"absent-runner"),"missing archived runner",b"site-wasi-runtime.mjs")]:
        assert r.returncode==2 and not r.stdout and expected in r.stderr,(label,r)
        cases.append(label)
print(json.dumps({"verified":record,"rejected_before_guest":cases,"tests_passed":5,
                  "gate_source_sha256":sha256(GATE.read_bytes()).hexdigest()},sort_keys=True,indent=2))
