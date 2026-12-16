"""Fault-tester with zero native compiles; frozen real manifest + synthetic objects."""
import json
from pathlib import Path
import runpy
import shutil
import sys
import tempfile

F=Path(__file__).resolve().parent
M=runpy.run_path(str(F/"launch-provider-stage.py"))
ARGS=Path(sys.argv[1]),Path(sys.argv[2])
real=M["read_json"](F/"provider-object-manifest.json",M["MANIFEST_SHA"])
assert M["P"]["make_plan"](*ARGS)==real
assert [len(real["bounded_rebuild_stages"][n]) for n in range(4)]==[8,8,8,7]
assert len(real["required_in_python_link_order"])==31
for row in real["required_in_python_link_order"]:
    assert row["argv"][0]=="../wasi-sdk-34.0-x86_64-linux/bin/clang++"
    assert row["argv"][-1]==Path(row["path"]).name and "--no-default-config" in row["argv"]
    assert "--target=wasm32-wasip1" in row["argv"] and "-O0" in row["argv"]

def rejects(fn,kind=(ValueError,FileExistsError)):
    try: fn()
    except kind: pass
    else: raise AssertionError("should refuse invalid state")

with tempfile.TemporaryDirectory() as t:
    p=Path(t)
    obj=b"\0asm\1\0\0\0\0\t\7linking\2"
    names=["prov/a.o","prov/b.o","prov/c.o"]
    fixture={"bounded_rebuild_stages":[names[:2],names[2:]],"required_in_python_link_order":[
      {"path":name,"object_sha256":M["sha"](obj),"cwd":"object-v2/prov",
       "argv":["fixture-only-not-a-program",Path(name).name]} for name in names]}
    sha=M["sha"](M["wire"](fixture)); start="9"*40; series="lightgbm-providers-fixture"
    go={"series":series,"manifest":sha,"stage":0,"start":start,"previous":[],
        "expires":1700000100,"state":"approved"}
    M["approval"](go,sha,0,1700000000)
    rejects(lambda: M["approval"](go,sha,0,1700000100))
    rejects(lambda: M["approval"](dict(go,stage=1),sha,1,1700000000))
    def prepare(stage):
        root=stage/"object-v2"; root.mkdir()
        return root
    def success(argv,cwd,log,wall):
        assert argv[0]=="fixture-only-not-a-program" and wall>0
        assert (cwd.parent.parent/"started.json").is_file()
        (cwd/argv[-1]).write_bytes(obj)
        log.write_text("fixture only")
        return 0
    def run(tag,fn=success):
        return M["run_stage"](fixture,sha,go,0,p/tag,prepare,runner=fn)
    assert run("success")==0
    rejects(lambda:run("success"))
    output=p/"success"
    receipt=json.loads((output/"checkpoint.json").read_bytes())
    assert M["restore"](fixture,sha,series,0,receipt,output/"providers.zip",p/"recovered")==2
    assert (p/"recovered"/"prov/b.o").read_bytes()==obj
    rejects(lambda: M["restore"](real,M["MANIFEST_SHA"],series,0,receipt,output/"providers.zip"))
    assert run("incomplete",lambda *a:0)==97
    assert not (p/"incomplete"/"terminal.json").exists()
    assert run("compiler-error",lambda *a:31)==31
    assert not (p/"compiler-error"/"terminal.json").exists()
    def disconnect(*_): raise ConnectionError("no native terminal observed")
    rejects(lambda:run("disconnect",disconnect),ConnectionError)
    assert (p/"disconnect"/"started.json").is_file()
    assert not (p/"disconnect"/"terminal.json").exists() and not (p/"disconnect"/"failure.json").exists()
    rejects(lambda:run("disconnect"))
    def mismatch(argv,cwd,log,wall):
        rc=success(argv,cwd,log,wall)
        (cwd/argv[-1]).write_bytes(obj+b"wrong")
        return rc
    assert run("bad-hash",mismatch)==97
    def alter(argv,cwd,log,wall):
        rc=success(argv,cwd,log,wall)
        if argv[-1]=="b.o":
            (cwd/"a.o").write_bytes(obj+b"x")
        return rc
    rejects(lambda:run("alter-first",alter))
    assert not (p/"alter-first"/"terminal.json").exists()
    prev=p/"prior"; prev.mkdir()
    shutil.copyfile(output/"checkpoint.json",prev/"stage-00.json")
    shutil.copyfile(output/"providers.zip",prev/"stage-00.zip")
    binding={"state":"released","stage":0,"start":start,"remote_terminal":"7"*40,
             "terminal_sha256":M["fsha"](output/"terminal.json"),
             "bundle_sha256":receipt["bundle_sha256"],
             "receipt_sha256":M["fsha"](prev/"stage-00.json")}
    future=dict(go,stage=1,start="8"*40,previous=[binding])
    M["approval"](future,sha,1,1700000000); M["prior"](fixture,sha,future,prev)
    rejects(lambda:M["approval"](dict(future,previous=[dict(binding,state="uncertain")]),sha,1,1700000000))
    (prev/"stage-00.zip").write_bytes(b"incomplete")
    rejects(lambda:M["prior"](fixture,sha,future,prev))
print("31 real provider commands/source pins and official SDK manifest PASS; fixture restore exact; absent object, wrong hash, mutation, observed compiler failure, unresolved disconnection/replay, expired/missing predecessor, incompatible plan and truncated prior checkpoint refused; native compiles/link/guests=0")
