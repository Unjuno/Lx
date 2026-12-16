"""Validate exact Stage 0 inputs and archive checkpoint behavior, never build or run."""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/"launch-native-stage.py"))
K=A["K"]
MEMBERS=("memcmp.c.obj","strcmp.c.obj","strcpy.c.obj","strlen.c.obj","strnlen.c.obj",
         "memcpy.c.obj","memmove.c.obj","memset.c.obj")

def main(sdk, out):
    plan_file=HERE/"checkpoint-plan-v1.json"
    plan=A["READDOC"](plan_file,A["PLAN_SHA"])
    stage=plan["stages"][0]
    assert len(stage)==8 and [u["id"] for u in stage]==[f"{i:03}.o" for i in range(8)]
    source=HERE/"source-preflight-real-inputs/source"
    recomputed=K["make_plan"](source,HERE/"source-closure.json",HERE/"legacy_probe.cc",
                              HERE/"source-preflight-real-inputs/xgboost-cpu-tus.txt")
    assert K["wire"](recomputed)==plan_file.read_bytes()
    assert K["filehash"](sdk/"bin/clang-23")==A["CLANG"]
    macros=subprocess.check_output([str(sdk/"bin/clang++"),"--target=wasm32-wasip1",
                                    "-dM","-E","-x","c++","-"],input=b"")
    for line in (b"#define __wasi__ 1",b"#define __wasm32__ 1",
                 b"#define __BYTE_ORDER__ __ORDER_LITTLE_ENDIAN__",
                 b"#define __ORDER_LITTLE_ENDIAN__ 1234"):
        assert line in macros.splitlines()
    guard={"series":"xgb-real-input-guard","stage":0,"plan":A["PLAN_SHA"],"start":"1"*40,
           "previous":[],"expires_utc":1700000060,"a4_disposition":"uncertain","state":"approved"}
    try: A["check_go"](guard,A["PLAN_SHA"],0,set(),1700000000)
    except ValueError as e: assert "unresolved A4" in str(e)
    else: raise AssertionError("A4 UNCERTAIN incorrectly accepted")
    # Extract genuine, pre-existing SDK libc objects; no C/C++ compile is performed.
    # This plan key is intentionally incompatible with the production Stage 0 plan.
    libc=sdk/"share/wasi-sysroot/lib/wasm32-wasip1/libc.a"
    ar=str(sdk/"bin/llvm-ar")
    out.mkdir()
    with tempfile.TemporaryDirectory() as td:
        dir=Path(td); objects=dir/"objects"; objects.mkdir()
        rows=[]
        for i,name in enumerate(MEMBERS):
            data=subprocess.check_output([ar,"p",str(libc),name])
            K["object_format"](data)
            ident=f"{i:03}.o"
            (objects/ident).write_bytes(data)
            rows.append({"id":ident,"bytes":len(data),"sha256":K["sha"](data),"sdk_member":name})
        fixture={"format":"preexisting-sdk-objects-only-not-xgboost","stages":[rows]}
        fixture_key=K["sha"](K["wire"](fixture))
        assert fixture_key!=A["PLAN_SHA"]
        start="f"*40
        terminal=out/"sdk-fixture-verification-only-terminal.json"
        A["write_once"](terminal,{"exit":0,"plan":fixture_key,"stage":0,"start":start,
                                  "state":"success","units":[x["id"] for x in rows]})
        term_sha=K["filehash"](terminal)
        receipt=K["snapshot"](fixture,fixture_key,0,objects,start,terminal,out/"sdk-fixture-checkpoint.zip")
        A["write_once"](out/"sdk-fixture-checkpoint.json",receipt)
        # The copied bundle simulates a process/working directory boundary; it
        # does not represent a verified Library upload.
        reopened=dir/"reopened.zip"
        shutil.copyfile(out/"sdk-fixture-checkpoint.zip",reopened)
        shutil.rmtree(objects) # Own synthetic fixture inputs only.
        restored=dir/"restored"
        read=K["recover"](fixture,fixture_key,0,start,term_sha,receipt,reopened,restored)
        assert read["objects"]==8
        for row in rows:
            actual=(restored/row["id"]).read_bytes()
            assert actual==subprocess.check_output([ar,"p",str(libc),row["sdk_member"]])
        try: K["recover"](plan,A["PLAN_SHA"],0,start,term_sha,receipt,reopened,None)
        except ValueError: pass
        else: raise AssertionError("SDK fixture accepted as real Stage 0")
        for changed in (dict(receipt,start="e"*40),dict(receipt,terminal_sha256="0"*64)):
            try: K["recover"](fixture,fixture_key,0,start,term_sha,changed,reopened,None)
            except ValueError: pass
            else: raise AssertionError("checkpoint witness was ignored")
    report={"plan_sha256":A["PLAN_SHA"],"stage0_units":stage,
        "sdk_archive_sha256":plan["sdk_archive"],"sdk_libc_sha256":K["filehash"](libc),
        "sdk_fixture_plan_sha256":fixture_key,"sdk_fixture_terminal_sha256":term_sha,
        "sdk_fixture_checkpoint_receipt_sha256":K["filehash"](out/"sdk-fixture-checkpoint.json"),
        "sdk_fixture_bundle_sha256":receipt["bundle_sha256"],
        "sdk_fixture_bundle_bytes":receipt["bundle_bytes"],"fixture_rows":rows,
        "tests":{"original_a4_unresolved_refused":True,"production_stage_refused_fixture":True,
                 "exact_restore":True,"wrong_start_refused":True,"wrong_terminal_refused":True},
        "started_compile":False,"xgboost_stage0_completed":False,"started_guest":False,
        "private_remote_transfer_tested":False}
    A["write_once"](out/"stage0-real-inputs-validation.json",report)
    print(K["wire"](report).decode(),end="")
if __name__=="__main__": main(Path(sys.argv[1]),Path(sys.argv[2]))
