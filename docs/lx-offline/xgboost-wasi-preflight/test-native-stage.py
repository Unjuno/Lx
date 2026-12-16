"""In-process fault tests; no compiler, guest, network, or paid resources."""
import json
from pathlib import Path
import runpy
import tempfile

A=runpy.run_path(str(Path(__file__).with_name("launch-native-stage.py")))
K=A["K"]
H=A["SHA"]; W=A["WIRE"]
OBJ=K["MAGIC"]+b"\x00\x09\x07linking\x02"
NOW=1700000000

def reject(f):
    try: f()
    except (ValueError,FileExistsError): pass
    else: raise AssertionError("fail-closed guard accepted an invalid state")

with tempfile.TemporaryDirectory() as temp:
    root=Path(temp)
    src=root/"src"; src.mkdir()
    (src/"a.cc").write_bytes(b"one")
    (src/"b.cc").write_bytes(b"two")
    (src/"c.cc").write_bytes(b"three")
    units=[{"id":f"{i:03}.o","source":f"{n}.cc","source_sha256":H((src/f"{n}.cc").read_bytes())}
           for i,n in enumerate("abc")]
    plan={"flags":A["K"]["FLAGS"],"stages":[units[:2],units[2:]]}
    key=H(W(plan)); start="1"*40
    base={"series":"xgb-fixture-1","stage":0,"plan":key,"start":start,"previous":[],
          "expires_utc":NOW+60,"a4_disposition":"original-stop-proven-externally","state":"approved"}
    def mimic(argv,where,log,limit):
        assert limit>0 and (where/"start.json").is_file()
        Path(argv[-1]).write_bytes(OBJ)
        log.write_text("fixture only\n")
        return 0
    def stage(where,runner=mimic):
        return A["record_stage"](plan,key,base,0,src,root/"probe.cc",root/"sdk",root/where,
                                 runner=runner,monotonic=lambda:0)
    A["check_go"](base,key,0,set(),NOW)
    assert stage("ok")==0
    ok=root/"ok"
    r=json.loads((ok/"checkpoint.json").read_bytes())
    t=A["FILEHASH"](ok/"terminal.json")
    result=K["recover"](plan,key,0,start,t,r,ok/"checkpoint.zip",root/"restored")
    assert result["objects"]==2 and (root/"restored"/"000.o").read_bytes()==OBJ
    reject(lambda: stage("ok"))
    reject(lambda:A["check_go"](dict(base,a4_disposition="uncertain"),key,0,set(),NOW))
    reject(lambda:A["check_go"](dict(base,expires_utc=NOW),key,0,set(),NOW))
    reject(lambda:A["check_go"](base,key,0,{start},NOW))
    reject(lambda:A["check_go"](dict(base,stage=1),key,1,set(),NOW))
    def fail(*args): return 7
    assert stage("compiler-failure",fail)==7
    assert not (root/"compiler-failure"/"terminal.json").exists()
    assert json.loads((root/"compiler-failure"/"failure.json").read_text())["exit"]==7
    def crash(*args): raise ConnectionError("lost executor")
    try: stage("uncertain",crash)
    except ConnectionError: pass
    else: raise AssertionError("transport uncertainty was hidden")
    assert (root/"uncertain"/"start.json").exists()
    assert not (root/"uncertain"/"terminal.json").exists()
    assert not (root/"uncertain"/"failure.json").exists()
    reject(lambda: stage("uncertain"))
    def tamper(argv,where,log,limit):
        v=mimic(argv,where,log,limit)
        if Path(argv[-1]).name=="001.o":
            first=where/"objects"/"000.o"
            first.write_bytes(OBJ+b"\x00\x01\x00")
        return v
    reject(lambda: stage("tampered",tamper))
    assert not (root/"tampered"/"terminal.json").exists()
    prior=root/"prior"; prior.mkdir()
    (prior/"stage-00.json").write_bytes((ok/"checkpoint.json").read_bytes())
    (prior/"stage-00.zip").write_bytes((ok/"checkpoint.zip").read_bytes())
    released={"stage":0,"start":start,"remote_terminal":"3"*40,
              "receipt_sha256":A["FILEHASH"](prior/"stage-00.json"),"checkpoint_terminal_sha256":t,
              "bundle_sha256":r["bundle_sha256"],"state":"released"}
    later=dict(base,stage=1,start="2"*40,previous=[released])
    A["check_go"](later,key,1,set(),NOW)
    A["verify_previous"](later,prior,plan,key)
    reject(lambda:A["check_go"](dict(later,previous=[dict(released,state="uncertain")]),key,1,set(),NOW))
    (prior/"stage-00.zip").write_bytes(b"lost")
    reject(lambda:A["verify_previous"](later,prior,plan,key))
print("PASS: stage completion, exact restore, observed failure, disconnection quarantine, repeat rejection, changed object, stale GO, unresolved A4, prior-stage authorization and lost bundle; no compiler/guest")
