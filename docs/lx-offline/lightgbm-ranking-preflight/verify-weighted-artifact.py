"""Check host-side terminal and bounded private model recovery, without launch."""
import base64,json,pathlib,sys,zlib
from weighted_artifact_fixture import PIN,MAX,FIT_TERM,verified_model,checked_result
import hashlib
phase,terminal,original,model_file=sys.argv[1:]
assert hashlib.sha256(pathlib.Path(original).read_bytes()).hexdigest()==FIT_TERM
old=json.loads(json.loads(pathlib.Path(original).read_bytes())["stdout"])["regression"]["weighted"]
t=json.loads(pathlib.Path(terminal).read_bytes())
assert t["exit_code"]==0 and t["termination"] is None and t["stderr"]==""
assert 0<t["fuel_used"]<=(100_000_000 if phase=="fit" else 80_000_000)
r=json.loads(t["stdout"]);assert r["phase"]=="artifact-"+phase and r["model_sha256"]==old["sha256"]==PIN
assert checked_result(**r["metrics"])==r["metrics"]
assert r["metrics"]=={k:old[k] for k in ("scores","leaves","gain")}
dest=pathlib.Path(model_file)
if phase=="fit":
    assert r["training_calls"]==1
    b=base64.b64decode(r["private_model_deflate_b64"],validate=True)
    assert len(b)<=MAX
    d=zlib.decompressobj()
    raw=d.decompress(b,MAX+1)
    assert d.eof and not d.unused_data and not d.unconsumed_tail
    assert len(raw)==r["model_size"]; verified_model(raw)
    import os
    fd=os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(raw);f.flush();os.fsync(f.fileno())
else:
    assert phase=="reload" and r["training_calls"]==0 and "private_model_deflate_b64" not in r
    raw=dest.read_bytes();verified_model(raw);assert len(raw)==r["model_size"]
print(json.dumps(dict(phase=phase,model_sha256=PIN,model_size=len(raw),original_scores=True),sort_keys=True))
