"""One bounded offline _ppoly additive link and original LX meter. No guest."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile
if len(sys.argv)!=4 or sys.argv[3]!="--explicit-link": raise SystemExit("explicit authorization required")
p=Path(sys.argv[1]).resolve(); d=Path(sys.argv[2]).resolve()
q=d/"link-plan.json"; share=d.parent.parent
previous=share/"metered-profile/profile.metered.wasm"
meter=p/"../.sites-checkout/fixtures/site-wasi/meter-wat.py"
w=p/"wabt-native/bin"; sdk=p/"upstream-src/build/tools/wasi-sdk-34.0-x86_64-linux/bin"
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
pins={q:"94cb7177932b745d719a45bb9e8d1028d27ebdc4acb8641fc48fa8e24c1d4956",
      previous:"7ffd237b1f92c716c8e07a105c696747cf98e1a3870161f4444b63d27af07393",
      d.parent/"interpolate-ppoly.zip":"75e844770850a35f78740d2859f1119697fefd8a5fe0b4c5c6f0707dc61fd3eb",
      meter:"de214b5d87e5417ac125d0aec8a3e9cc00e3c0970fea64447596d29bb1fd4503",
      sdk/"wasm-ld":"ec1daef61bc84256bf7c4a8491b3ea9abcc7163d9aaf6aa8e8bc6faa18f99043",
      w/"wasm-strip":"007614e8451b339e3908d9de8858894b57013349e463bcd19893ef4c2d9690e2",
      w/"wasm-objdump":"da2ecdb49478f65a4ccf9165a775e6f63920f5691d7d2242ed54265a1d59224d",
      w/"wasm2wat":"0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5",
      w/"wat2wasm":"d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1",
      w/"wasm-validate":"7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c"}
if any(sha(x)!=h for x,h in pins.items()): raise ValueError("producer identity differs")
plan=json.loads(q.read_text())
if any(sha(Path(x))!=h for x,h in plan["file_sha256"].items()): raise ValueError("link input differs")
if (d/"terminal.json").exists(): raise ValueError("existing terminal")
scratch=Path(tempfile.mkdtemp(prefix="lx-ppoly-meter-",dir="/tmp"))
env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":str(scratch)}
attempt=d/"attempt.json"; final=d/"profile.metered.wasm"
with attempt.open("x") as f: json.dump({"plan_sha256":sha(q),"guest_called":False},f)
def run(label,args,sec):
    with (d/(label+".log")).open("xb") as log:
        r=subprocess.run(["/usr/bin/timeout","--kill-after=3s",str(sec),*map(str,args)],
                         cwd=plan["cwd"],env=env,stdout=log,stderr=subprocess.STDOUT)
    if r.returncode: raise RuntimeError(f"{label} exit {r.returncode}")
def abi(f):
    t=subprocess.check_output([w/"wasm-objdump","-x",f],text=True,timeout=20)
    types=dict(re.findall(r"type\[(\d+)\] ([^\n]+)",t))
    imports={name:types[sig] for sig,name in re.findall(r"sig=(\d+) [^\n]+ <- (wasi_snapshot_preview1\.\w+)",t)}
    assert "Import[42]:" in t and len(imports)==42 and "initial=640 max=1536" in t
    assert "Export[3]:" in t and all('-> "'+n+'"' in t for n in ("memory","_start","__l1_remaining"))
    return imports
try:
    run("compile",plan["compilation"],30)
    run("link",plan["link"],100)
    assert not any(x in (d/"link.log").read_text() for x in ("signature mismatch","duplicate symbol"))
    stripped=d/"profile.stripped.wasm"; wat=scratch/"input.wat"; metered=scratch/"metered.wat"
    run("strip",[w/"wasm-strip",d/"profile.raw.wasm","-o",stripped],30)
    run("disassemble",[w/"wasm2wat","--enable-all",stripped,"-o",wat],60)
    run("original-meter",[sys.executable,meter,wat,metered],90)
    run("assemble",[w/"wat2wasm","--enable-all",metered,"-o",final],100)
    run("validate",[w/"wasm-validate","--enable-all",final],30)
    assert abi(final)==abi(previous)
    a=previous.read_bytes(); b=final.read_bytes()
    ns=plan["registrations"]; name="scipy.interpolate._ppoly"
    assert len(ns)==52 and all(n.encode()+b"\0" in b for n in ns)
    assert [n for n in ns if n.encode()+b"\0" not in a]==[name]
    assert sha(previous)==pins[previous]
    result={"status":"metered_verified_static","sha256":sha(final),"bytes":len(b),"predecessor_sha256":sha(previous),
            "meter_sha256":sha(meter),"native_registration_count":52,"addition":name,"wasm_import_signatures":42,
            "memory_max_mib":96,"guest_called":False,"stop_observed":True}
except Exception as e:
    result={"status":"blocked","problem":repr(e),"guest_called":False,"stop_observed":True}
with (d/"terminal.json").open("x") as f: json.dump(result,f,sort_keys=True);f.write("\n")
print(json.dumps(result,sort_keys=True))
if result["status"]!="metered_verified_static":sys.exit(1)
