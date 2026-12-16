#!/usr/bin/env python3
"""Relink the known terminal’s exact objects; never rebuild or run a guest."""
from pathlib import Path
from runpy import run_path
from time import perf_counter
import json

gate=run_path("serial_probe_v2.py")
root=Path("object-v2")
prior=root/"booster-provider-object-link-20261216T0104Z"
out=root/"booster-relink-20261216T0107Z"
terminal=(prior/"terminal.json").read_bytes()
assert gate["sha"](terminal)=="0f666c19803c9bd66ab54fbb6e5401c17bc432f5295ec88b1d782c752669eb12"
rec=json.loads(terminal)
assert rec["link"]["link_exit"]==1 and not rec["guest_attempted"]
assert gate["sha"]((prior/"link.err").read_bytes())==rec["link"]["stderr"]["sha256"]
providers={p["argv"][-1]:p["object"]["sha256"] for p in rec["provider_records"]}
providers.update({f.replace("/","__").replace(".cpp",".o"):h for f,h in rec["artifact_reuse"].items()})
providers["c_api.o"]="55d2ced0d41e0bdd5e825293b386bc47034a9d3d1024277e5226572ebd8bff29"
cmd=rec["link"]["argv"]
assert gate["sha"]((root/gate["CXX"]).read_bytes())==gate["CXX_SHA"]
assert gate["sha"]((root/(gate["SDK"]+"/bin/wasm-ld")).read_bytes())=="ec1daef61bc84256bf7c4a8491b3ea9abcc7163d9aaf6aa8e8bc6faa18f99043"
unwind=gate["SDK"]+"/share/wasi-sysroot/lib/wasm32-wasip1/eh/libunwind.a"
assert gate["sha"]((root/unwind).read_bytes())=="7f54f7d31f7c31cf7921b7ea1c4addda6c72771eecf33a34cf491d8033d2feb9"
for f in cmd:
    if f.endswith(".o"):
        assert gate["sha"]((prior/f).read_bytes())==providers[Path(f).name]
changed=[f if f.startswith("../") or not f.endswith(".o") else "../"+prior.name+"/"+f
         for f in cmd[:-2] if f not in ("-mllvm","-wasm-use-legacy-eh=false")]
changed+=["-Wl,--max-memory=100663296","-Wl,-z,stack-size=1048576","../"+unwind,"-o","booster.wasm"]
out.mkdir(mode=0o700,exist_ok=False)
r={"state":"started","argv":changed,"compiler_runs":0,"guest_allowed":False,
   "prior_terminal_sha256":gate["sha"](terminal),
   "durable_start":"af36ec1701b46e15fd5b76ba625e2fc54f7bc224"}
gate["record"](out/"started.json",r)
before=perf_counter()
try:
    gate["bounded"](out,changed,"link",45,r)
    raw=(out/"booster.wasm").read_bytes()
    assert raw[:8]==b"\0asm\1\0\0\0"
    r.update(state="linked-not-run",module_bytes=len(raw),module_sha256=gate["sha"](raw))
except Exception as e:
    err=(out/"link.err").read_bytes()
    r.update(state="failed",error=str(e),stderr_sha256=gate["sha"](err),
             stderr_excerpt=err.decode(errors="replace")[:10000])
r["wall_seconds"]=round(perf_counter()-before,3)
gate["record"](out/"terminal.json",r)
print(json.dumps(r,indent=2))
if r["state"]!="linked-not-run":raise SystemExit(1)
