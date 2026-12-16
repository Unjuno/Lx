"""Offline LightGBM provider plan / byte verifier. Does not invoke native tools."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import tarfile

HERE=Path(__file__).resolve().parent
BASE_SHA="e6a4eb6f72bb32255722c3a5acc67cf1bbc2465066231d8f9d486b75fa0b3c92"
RANK_SHA="7b662a7ac3177f1e0347f18154b9dcaa5275f4c66a6096a2fffa6778741d2fd0"
LGB_SHA="cb1c59720eb569389c0ba74d14f52351b573af489f230032a1c9f314f8bab7fe"
SDK_SHA="b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4"
RANK_HEADER_BLOB="8227c7b65658098701064845ba29e58bbcae0137"
PUBLIC_HEADER_BLOB="8f8137df1f4817a05bc29cbb80e018f2704684b2"
ARCHIVE_ROOT="lightgbm-4.6.0"
SERIAL_ADAPTER="serial_network_wasip1.cc"

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def file_sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def git_blob(b):
    return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()

def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()

def recipes():
    cached=HERE/"build_booster_release.py"
    newer=HERE/"build_python_ranking.py"
    check(file_sha(cached)==BASE_SHA and file_sha(newer)==RANK_SHA,"recipe drift")
    return runpy.run_path(str(cached)),runpy.run_path(str(newer))

def make_plan(lgb,sdk):
    old,ranking=recipes()
    check(lgb.stat().st_size==1703705 and file_sha(lgb)==LGB_SHA,"bad original sdist")
    check(sdk.stat().st_size==192383077 and file_sha(sdk)==SDK_SHA,"bad official WASI SDK")
    gate=old["gate"]
    objects={old["directory"](source)+"/"+old["object_name"](source):(source,digest)
             for source,digest in old["OBJECTS"].items() if source!="booster_probe.cc"}
    check(len(objects)==31 and set(objects)==set(ranking["NATIVE"]),"unexpected provider membership")
    check(file_sha(HERE/SERIAL_ADAPTER)==old["LOCAL"][SERIAL_ADAPTER],"serial ABI adapter differs")
    with tarfile.open(lgb,"r:gz") as ar:
        source_bytes={}
        def member(name):
            item=ar.getmember(ARCHIVE_ROOT+"/"+name)
            check(item.isfile(),"sdist member is not a regular file: "+name)
            with ar.extractfile(item) as f: return f.read()
        for source,expected in old["SOURCES"].items():
            raw=member("src/"+source)
            check(sha(raw)==expected,"upstream source differs: "+source)
            source_bytes[source]=expected
        rank_header=member("src/objective/rank_objective.hpp")
        api_header=member("include/LightGBM/c_api.h")
        check(git_blob(rank_header)==RANK_HEADER_BLOB and git_blob(api_header)==PUBLIC_HEADER_BLOB,
              "ranking/header source identity differs")
        vendor={f:sha(member(f)) for f in
                ("external_libs/eigen/Eigen/Core","external_libs/fmt/include/fmt/format.h",
                 "external_libs/fast_double_parser/include/fast_double_parser.h")}
        license_pin=sha(member("LICENSE"))
    sdk_members={"bin/clang-23":old["CXX_SHA"],"bin/lld":old["LINKER_SHA"],
                 old["UNWIND"].removeprefix(gate.SDK+"/"):old["UNWIND_SHA"]}
    with tarfile.open(sdk,"r:gz") as ar:
        for name,expected in sdk_members.items():
            p=ar.getmember(gate.SDK+"/"+name)
            check(p.isfile() and sha(ar.extractfile(p).read())==expected,"pinned SDK member differs: "+name)
    records=[]
    for path,expected in ranking["NATIVE"].items():
        source,digest=objects[path]
        check(digest==expected,"historical/consumer object digest mismatch")
        other=source==SERIAL_ADAPTER
        records.append({"path":path,"source":source if other else ARCHIVE_ROOT+"/src/"+source,
                        "source_sha256":old["LOCAL"][source] if other else source_bytes[source],
                        "object_sha256":digest,"cwd":"object-v2/"+old["directory"](source),
                        "argv":old["compiler_for"](source)})
    check(any(r["source"].endswith("/objective/objective_function.cpp") for r in records)
          and any(r["source"].endswith("/metric/dcg_calculator.cpp") for r in records),
          "missing rank objective or scored metric provider")
    return {"format":"lx-lightgbm-4.6.0-native-providers-1","compiler_runs":0,
            "object_bytes_observed":False,"origin_recipe":BASE_SHA,"target_recipe":RANK_SHA,
            "source_archive":LGB_SHA,"sdk_archive":SDK_SHA,"sdk_members":sdk_members,
            "source_license_sha256":license_pin,"ranking_header_blob":RANK_HEADER_BLOB,
            "public_header_blob":PUBLIC_HEADER_BLOB,"vendor_headers":vendor,
            "required_in_python_link_order":records,
            "bounded_rebuild_stages":[[r["path"] for r in records[i:i+8]] for i in range(0,len(records),8)],
            "maximum_guest_memory_bytes":100663296,"guest_started":False}

def verify_objects(manifest, expected_sha, root):
    raw=manifest.read_bytes()
    check(sha(raw)==expected_sha,"provider manifest is not the approved artifact")
    data=json.loads(raw)
    check(canonical(data)==raw and data["format"]=="lx-lightgbm-4.6.0-native-providers-1",
          "bad provider manifest format")
    roots=recipes()[1]["NATIVE"]
    counts=0
    check([(r["path"],r["object_sha256"]) for r in data["required_in_python_link_order"]]==list(roots.items()),
          "manifest does not exactly match consumer provider order")
    resolved_root=root.resolve()
    for path,digest in roots.items():
        p=root/path
        check(p.resolve().is_relative_to(resolved_root) and not p.is_symlink() and p.is_file(),
              "missing or unsafe provider: "+path)
        check(p.stat().st_size<=16*1024*1024,"provider exceeds byte ceiling: "+path)
        with p.open("rb") as f: check(f.read(8)==b"\0asm\1\0\0\0","bad WASM header: "+path)
        check(file_sha(p)==digest,"object bytes differ from historical receipt: "+path)
        counts+=1
    return {"verified_objects":counts,"compiler_runs":0,"guest_started":False,"manifest_sha256":expected_sha}

def main():
    p=argparse.ArgumentParser()
    q=p.add_subparsers(dest="command",required=True)
    make=q.add_parser("plan")
    make.add_argument("source",type=Path)
    make.add_argument("sdk",type=Path)
    v=q.add_parser("verify-objects")
    v.add_argument("manifest",type=Path)
    v.add_argument("expected_sha")
    v.add_argument("objects",type=Path)
    a=p.parse_args()
    if a.command=="plan": o=make_plan(a.source,a.sdk)
    else: o=verify_objects(a.manifest,a.expected_sha,a.objects)
    print(canonical(o).decode(),end="")

if __name__=="__main__": main()
