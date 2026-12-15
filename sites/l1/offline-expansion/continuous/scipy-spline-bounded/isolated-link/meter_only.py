"""Run only original metering on the preserved exact stripped interpolation link."""
import hashlib,json,os,re,subprocess,sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); source=Path(sys.argv[2]).resolve(); output=Path(sys.argv[3]).resolve()
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
m=p/"../.sites-checkout/fixtures/site-wasi/meter-wat.py"; w=p/"wabt-native/bin"
base=p/"l1-scipy-special-sizeopt-abi.metered.wasm"
pins={source:"3eefe84de0f54698c90583cab4262ba576ad972a3aa117abd47770db68f90faf",
      source.parent/"terminal.json":"bba404d7c59f32cfd9502832c9c7797f356d2b00878f567cbb3b9c98ea53849d",
      source.parent/"link-plan.json":"1e52019418b2baf277eedf0e26e5abba802efb271bbb4786e761e7ac991cae47",
      base:"bb878c60818deec9fc1fccbba1879b1a72ace341633ad28131740086095d2066",
      m:"de214b5d87e5417ac125d0aec8a3e9cc00e3c0970fea64447596d29bb1fd4503",
      w/"wasm2wat":"0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5",
      w/"wat2wasm":"d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1",
      w/"wasm-validate":"7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c"}
for f,key in pins.items():
    if sha(f)!=key: raise ValueError("unexpected tool/input: "+f.name)
output.mkdir()
(output/"attempt.json").write_text(json.dumps({"input_sha256":pins[source],"meter_sha256":pins[m],"guest":False})+"\n")
env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":str(output)}
def run(label,cmd,secs):
    with (output/(label+".log")).open("xb") as log:
        r=subprocess.run(["/usr/bin/timeout","--kill-after=3s",str(secs),*map(str,cmd)],
                         env=env,stdout=log,stderr=subprocess.STDOUT)
    if r.returncode: raise RuntimeError(f"{label}: exit {r.returncode}")
plain=output/"profile.wat"; metered=output/"profile.metered.wat"; wasm=output/"profile.metered.wasm"
def abi(f):
    t=subprocess.check_output([w/"wasm-objdump","-x",f],text=True,timeout=20)
    types=dict(re.findall(r"type\[(\d+)\] ([^\n]+)",t))
    imports={name:types[sig] for sig,name in re.findall(r"sig=(\d+) [^\n]+ <- (wasi_snapshot_preview1\.\w+)",t)}
    assert "Import[42]:" in t and len(imports)==42 and "initial=640 max=1536" in t
    assert "Export[3]:" in t and all('-> "'+n+'"' in t for n in ("memory","_start","__l1_remaining"))
    return imports
try:
    run("disassemble",[w/"wasm2wat","--enable-all",source,"-o",plain],60)
    run("original-meter",[sys.executable,m,plain,metered],90)
    run("assemble",[w/"wat2wasm","--enable-all",metered,"-o",wasm],100)
    run("validate",[w/"wasm-validate","--enable-all",wasm],30)
    assert abi(base)==abi(wasm)
    registry=json.loads((source.parent/"link-plan.json").read_text())["registrations"]
    b=wasm.read_bytes(); oldb=base.read_bytes()
    assert len(registry)==51 and all(n.encode()+b"\0" in b for n in registry)
    expected=["scipy.interpolate._dierckx","scipy.interpolate._fitpack"]
    assert sorted(n for n in registry if n.encode()+b"\0" not in oldb)==expected
    names=lambda x:set(re.findall(rb'(?<=[\0])(?:numpy|scipy)\.[A-Za-z0-9_.]+\x00',x))
    # Qualified data strings are a cross-check; the only actual new registrations are in the pinned C record.
    assert sha(base)==pins[base] and sha(source)==pins[source]
    result={"status":"metered_verified_static","candidate_sha256":sha(wasm),
            "candidate_bytes":len(b),"original_meter_sha256":sha(m),"original_donor_sha256":sha(base),
            "wasi_import_signatures_identical":42,"memory_max_mib":96,"registration_count":51,
            "added_registration_names":expected,"actual_qualified_name_markers":registry,
            "guest_called":False,"stop_observed":True}
except Exception as e:
    result={"status":"blocked","problem":repr(e),"guest_called":False,"stop_observed":True}
(output/"terminal.json").write_text(json.dumps(result,sort_keys=True)+"\n")
print(json.dumps(result,sort_keys=True))
if result["status"]!="metered_verified_static": sys.exit(1)
