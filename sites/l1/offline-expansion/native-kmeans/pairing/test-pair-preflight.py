#!/usr/bin/env python3
"""Preflight control tests; the positive case is a synthetic file, not LX."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

script=Path(__file__).with_name("verify-kmeans-pair.py")
spec=importlib.util.spec_from_file_location("kmeans_pair",script)
gate=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    positive=d/"positive.bin"
    positive.write_bytes(b"test data")
    expected=sha256(b"test data").hexdigest()
    assert gate.verify_file(positive,"synthetic",expected,9)=={"bytes":9,"sha256":expected}
    for n,size,name in [("same-size-wrong.zip",33388683,"Python ZIP"),("same-size-wrong.wasm",57189096,"metered Wasm")]:
        with (d/n).open("xb") as f:f.truncate(size)
    def run(z,w):
        return subprocess.run([sys.executable,"-IB",script,
          "--python-zip",d/z,"--wasm",d/w,"--runner-dir",d/"absent-runner"],
          capture_output=True,timeout=30)
    same=run("same-size-wrong.zip","same-size-wrong.wasm")
    assert same.returncode==2 and not same.stdout
    assert b"Python ZIP SHA-256 mismatch" in same.stderr
    assert b"metered Wasm SHA-256 mismatch" in same.stderr
    assert b"site-wasi-runtime.mjs" in same.stderr
    (d/"too-small.zip").write_bytes(b"PK")
    small=run("too-small.zip","same-size-wrong.wasm")
    assert small.returncode==2 and not small.stdout and b"Python ZIP length mismatch" in small.stderr
    alt=run("missing.zip","missing.wasm")
    assert alt.returncode==2 and not alt.stdout and b"missing.zip" in alt.stderr and b"missing.wasm" in alt.stderr
print(json.dumps({"tests_passed":5,"positive_is_synthetic":True,"guest_starts":0,
   "real_pair_retested_after_cloud_reset":False,
   "controls":["synthetic exact bytes accepted","same-size bad ZIP SHA rejected",
               "same-size bad Wasm SHA rejected","bad length rejected","missing artifacts/runner rejected"]},
   sort_keys=True,indent=2))
