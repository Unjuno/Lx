#!/usr/bin/env python3
"""Add only the genuine statically bound LX LightGBM Python bridge. Never run a guest."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess

CPY = "Python-3.15.2"
SDK = "tools/wasi-sdk-34.0-x86_64-linux"
SOURCE = "lightgbm-4.6.0"
BASE_LINK = "1b0800cd74a6dc99320af6b9256095ae43304bb4c8e71ba4dec7792f6ac0bad0"
BASE_C = "21d5b400925e6fe29c8bb95cdb6a487825c7ada306bb24943c9515166a56043a"
BASE_WASM = "76e54299817b0315e9156f24534bf7e711d8cbc47d21d09a12b3300b5e104f8e"
BASE_OBJECTS = "970adf88a2f6df54abe13473b0dd8ac17d80511fe65ec28938a4a8b5eb3e59cd"
CLANG = "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea"
LINKER = "ec1daef61bc84256bf7c4a8491b3ea9abcc7163d9aaf6aa8e8bc6faa18f99043"
PYCONFIG = "cd3cc769fbf9af8c64e327b6f0e24fb24ea44e375a047a661ae606b2b3ed2456"
PYTHON_H = "16a0a81c86d9483bab034b94686cdba00ce49ed7332e6409ce7177382b4516c5"
SOURCES = {"lx_lightgbm.cc":"07712fb3d8871b5ff7af76a6f41e7847f1ce5fa4d7d937a167f48b6c589f8af8",
           "serial_model_gate.hpp":"6e66d56a35b4025f7bc6f7cc9bc43f8ec7101464eccd2d8745ba778dbfdffa77"}
NATIVE = {
  "booster-provider-object-link-20261216T0104Z/serial_network_wasip1.o": "90b9ec88cb85467fc74e59a7a4ee305c85541ba2d23ff79e1b2561d8c0a41134",
  "c-api-provider-20261216T0058Z/c_api.o": "55d2ced0d41e0bdd5e825293b386bc47034a9d3d1024277e5226572ebd8bff29",
  "serial-provider-closure-20261216T0100Z/io__config.o": "4815b51b349de71652c798f4522db3f4ba86dba1fd0e2113ca11ed3c1f92619a",
  "serial-provider-closure-20261216T0100Z/io__config_auto.o": "599fd49c0e2b8af261366e230765b72deb8d399c7038b13daf2d090a08086690",
  "serial-provider-closure-20261216T0100Z/treelearner__serial_tree_learner.o": "e083f6ba3d5529449b9400d1eb5172d5a445263dfd9b6a2802d33c56b5f49220",
  "serial-provider-closure-20261216T0100Z/io__dataset_loader.o": "bf2b7372d9b116b729d4c3b283a5a27aa8cc49a359dc9ca47cce5ed4e72017c9",
  "serial-provider-closure-20261216T0100Z/io__dataset.o": "57387b7fdfa6879c37aac7f7ed1e166cf56c1499ce102e797fc2303b9b533be1",
  "serial-provider-closure-20261216T0100Z/io__bin.o": "25f0ac09b727f217835fb47777889e6e9afac5b3979f61873ea41da9889898d0",
  "booster-provider-object-link-20261216T0104Z/io__file_io.o": "f063399178aff9642f714fdb96ca142d40a3813f0763e401151e164ab4df1e7d",
  "booster-provider-object-link-20261216T0104Z/io__json11.o": "5109c87abcb907e99b87bb848d5d284e2b27a0e32bb933c49f76af9b24495be6",
  "booster-provider-object-link-20261216T0104Z/io__metadata.o": "b88018a57a5de7204118a11606f5dd729bc2aee9cc97d6f98e90dcecf9c53e50",
  "booster-provider-object-link-20261216T0104Z/io__parser.o": "983735e33c90c034438a750f8106e2f7984d039f8e7c134722d4b42827b85ce9",
  "booster-provider-object-link-20261216T0104Z/io__train_share_states.o": "e7bf88731ed24b3e6a598639655eebb4cb8a58b0470f8f4d3cb0fa2c8f28ca68",
  "booster-provider-object-link-20261216T0104Z/io__tree.o": "e3442eaf446e2dde5ba761ec4a6da14a31bc1cd73030b58102a6b8eec62738ca",
  "booster-provider-object-link-20261216T0104Z/treelearner__feature_histogram.o": "912868722bcb6eb8dd5b7d3f9cbc3f0e51d3931ecc58e1cef7ba58b81681d329",
  "booster-provider-object-link-20261216T0104Z/treelearner__gradient_discretizer.o": "0ba23476692dd309193325c6339df1f5626aa31357b4315d50fe2a466a848902",
  "booster-provider-object-link-20261216T0104Z/utils__openmp_wrapper.o": "b0f0045243733a14bfc94d2b4e9278f86874725541820e5f35297b7b8950975b",
  "booster-provider-object-link-20261216T0104Z/boosting__boosting.o": "e102e53ca3068d2e1ab2b9fd96d30c67a686aac946241c95a67c48b222cd2a67",
  "booster-provider-object-link-20261216T0104Z/boosting__gbdt.o": "6a8a1e155229d81b02b6a3d05443f952c25847511695b2989eaf10e66be0af52",
  "booster-provider-object-link-20261216T0104Z/boosting__gbdt_model_text.o": "724186d1d8847b9a38e55036e94e1bfcd01032b4478afca33148c7c90504c9ba",
  "booster-provider-object-link-20261216T0104Z/boosting__gbdt_prediction.o": "1c9c74511b6cad2a6bf2dda4bb38dee7c52880e38936b7f18e0984993062a24f",
  "booster-provider-object-link-20261216T0104Z/boosting__prediction_early_stop.o": "81fd70e9d869013c85f63ab0fdd62576c31b287a1ba9cfc1dac36cd40ad92ac9",
  "booster-provider-object-link-20261216T0104Z/boosting__sample_strategy.o": "1c01ce07d141bc010673afe8d64ed49af5b2c5801efc2e5b841c4f6ac26ab54c",
  "booster-provider-object-link-20261216T0104Z/treelearner__tree_learner.o": "9afc6d4edeac1338f99d10e9d21eea2b18e487f7f2852dc3f9962fd6ab92aae6",
  "booster-provider-object-link-20261216T0104Z/treelearner__linear_tree_learner.o": "5015def04308953747e45575271b15ef47dda413ec795fd13dede548e0d76f9f",
  "booster-provider-object-link-20261216T0104Z/treelearner__data_parallel_tree_learner.o": "9e2000dfe8c025633464181b2686e809dba3fb18d965d0e1fbc818d57b786716",
  "booster-provider-object-link-20261216T0104Z/treelearner__feature_parallel_tree_learner.o": "167e03f90b4cc1bf7d2c38a38d4a75f4386b291e525bcca8bbeba18506396954",
  "booster-provider-object-link-20261216T0104Z/treelearner__voting_parallel_tree_learner.o": "1deb5250b4c1cc56daef1290cfeef4ff86346b7aa4f89c0be2d73297bb67bd78",
  "booster-provider-object-link-20261216T0104Z/metric__metric.o": "2ea550b8200e37d9b1460e75ff75bcea54a9fc035f7dc47e75fd680f88c0a14d",
  "booster-provider-object-link-20261216T0104Z/metric__dcg_calculator.o": "2a9237b5b90802fdd0d5ef3135d3522a0b5abd51b2a913086c058f89811a4e4f",
  "booster-provider-object-link-20261216T0104Z/objective__objective_function.o": "7ce82055b3b5d576bf393f9b0c9bf27bb80b00e810ab86d856e415cbd7482bc9"
}

def require(ok,message):
    if not ok:
        raise ValueError(message)

def pin(path,digest):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==digest, "hash mismatch: "+path.name)
    return data

def once(journal, name, argv, cwd, limit):
    with (journal/(name+".started.json")).open("x") as f:
        json.dump({"argv":argv,"guest_allowed":False},f)
        f.flush()
        os.fsync(f.fileno())
    status={}
    try:
        with (journal/(name+".out")).open("xb") as o,(journal/(name+".err")).open("xb") as e:
            p=subprocess.Popen(argv,cwd=cwd,env={"LC_ALL":"C","TZ":"UTC","TMPDIR":str(journal)},
                               stdin=subprocess.DEVNULL,stdout=o,stderr=e,start_new_session=True)
            try:
                status["exit"]=p.wait(timeout=limit)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGTERM)
                try:
                    p.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    os.killpg(p.pid,signal.SIGKILL)
                    p.wait()
                status["exit"]=p.returncode
                raise
        require(status["exit"]==0 and not (journal/(name+".err")).stat().st_size,name+" failed")
    except Exception as e:
        status["error"]=str(e)
        raise
    finally:
        with (journal/(name+".terminal.json")).open("x") as f:
            err=journal/(name+".err")
            if err.exists():
                b=err.read_bytes()
                status["stderr_sha256"]=sha256(b).hexdigest()
                if b:
                    status["stderr_excerpt"]=b.decode(errors="replace")[:10000]
            json.dump(status,f,indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())

def plan(archive, native, source, out):
    base=archive/"upstream-src/build"
    cross=base/CPY/"cross-build/wasm32-wasip1"
    compiler=base/SDK/"bin/clang"
    cxx=base/SDK/"bin/clang++"
    for f in (compiler,cxx):
        pin(f,CLANG)
    pin(base/SDK/"bin/wasm-ld",LINKER)
    pin(base/"out/l1-numpy-command.wasm",BASE_WASM)
    pin(cross/"pyconfig.h",PYCONFIG)
    pin(base/CPY/"Include/Python.h",PYTHON_H)
    for f,h in SOURCES.items():
        pin(source/f,h)
    for f,h in NATIVE.items():
        require(pin(native/f,h).startswith(b"\0asm\1\0\0\0"),"not native WASI object")
    original=pin(base/"l1-link/inittab.c",BASE_C)
    log=pin(base/"l1-link/build.log",BASE_LINK).decode()
    lines={}
    for line in log.splitlines():
        match=re.search(r" -o (Modules/inittab\.o|python\.wasm)(?: |$)",line)
        if match:
            k=match[1]
            require(k not in lines,"repeated baseline command")
            lines[k]=shlex.split(line)
    require(set(lines)=={"Modules/inittab.o","python.wasm"},"missing saved command")
    c,ld=lines["Modules/inittab.o"],lines["python.wasm"]
    prior=Path(ld[0]).parents[3]
    require(str(ld[0])==str(prior/SDK/"bin/clang") and c[0]==ld[0],"different baseline driver")
    def rebase(a):
        if a.startswith(str(prior)+"/"):
            return str(base/Path(a).relative_to(prior))
        require(not a.startswith("/"),"unexpected absolute path")
        return a
    c,ld=[rebase(a) for a in c],[rebase(a) for a in ld]
    require(ld[1:7]==["-z","stack-size=16777216","-Wl,--stack-first","-Wl,--initial-memory=41943040",
                      "-fwasm-exceptions","-Wl,--max-memory=100663296"],"runtime caps changed")
    require(c[c.index("-c")+1]=="../../Modules/inittab.c" and
            ld.count("Modules/inittab.o")==1 and ld.count("-lc++")==1,"missing exact anchor")
    originals={}
    for a in ld:
        if a.endswith((".o",".a")) and a!="Modules/inittab.o":
            f=(cross/a).resolve()
            require(f.is_relative_to(base),"baseline input escaped archive")
            originals[f.relative_to(base).as_posix()]=sha256(f.read_bytes()).hexdigest()
    aggregate=sha256(json.dumps(originals,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    require(len(originals)==263 and aggregate==BASE_OBJECTS,"baseline object closure changed")
    require(original.count(b"static int registered = 0;")==1 and original.endswith(b"}\n") and
            original.count(b"PyImport_AppendInittab(")==13 and b"lx_lightgbm" not in original,"baseline registration drift")
    updated=original.replace(b"static int registered = 0;",
         b"extern PyObject *PyInit_lx_lightgbm(void);\nstatic int registered = 0;",1)
    updated=updated[:-2]+b'''    if (PyImport_AppendInittab("lx_lightgbm", PyInit_lx_lightgbm) < 0) {
        Py_FatalError("cannot register lx_lightgbm");
    }
}
'''
    c[c.index("-c")+1]=str(out/"inittab.c")
    c[c.index("-o")+1]=str(out/"inittab.o")
    ld[ld.index("Modules/inittab.o")]=str(out/"inittab.o")
    ld[ld.index("-o")+1]=str(out/"lx_lightgbm.raw.wasm")
    target=ld.index("-lc++")
    ld[target:target]=[str(out/"lx_lightgbm.o"),*[str(native/f) for f in NATIVE]]
    ld.insert(1,"-Wl,--fatal-warnings")
    bridge=[str(cxx),"--no-default-config","--target=wasm32-wasip1","--sysroot="+str(base/SDK/"share/wasi-sysroot"),
            "-std=c++17","-O2","-fvisibility=hidden","-ffp-contract=off","-fwasm-exceptions","-mllvm",
            "-wasm-use-legacy-eh=false","-I"+str(base/CPY/"Include"),"-I"+str(cross),
            "-I"+str(native/SOURCE/"include"),"-c",str(source/"lx_lightgbm.cc"),"-o",str(out/"lx_lightgbm.o")]
    return updated,c,bridge,ld,cross

def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument("archive",type=Path)
    p.add_argument("native_objects",type=Path)
    p.add_argument("source_dir",type=Path)
    p.add_argument("fresh_output",type=Path)
    p.add_argument("--build-once",action="store_true")
    args=p.parse_args()
    archive,native,source,out=[getattr(args,x).resolve() for x in ("archive","native_objects","source_dir","fresh_output")]
    require(not out.exists() and not out.is_relative_to(archive),"use fresh output outside baseline")
    updated,c,bridge,ld,cross=plan(archive,native,source,out)
    evidence={"baseline_registration_count":13,"candidate_registration_count":14,"base_objects":263,
              "reused_booster_objects":len(NATIVE),"inittab_sha256":sha256(updated).hexdigest(),
              "guest_allowed":False,"compiler_runs":0,"link_runs":0}
    if not args.build_once:
        print(json.dumps(dict(evidence,status="verified-inputs-only"),indent=2))
        return
    out.mkdir(mode=0o700)
    try:
        with (out/"inittab.c").open("xb") as f:
            f.write(updated)
        evidence["compiler_runs"]+=1
        once(out,"binding",bridge,cross,65)
        evidence["compiler_runs"]+=1
        once(out,"inittab",c,cross,30)
        evidence["link_runs"]+=1
        once(out,"link",ld,cross,45)
        raw=(out/"lx_lightgbm.raw.wasm").read_bytes()
        require(raw.startswith(b"\0asm\1\0\0\0"),"bad output ABI")
        evidence.update(status="linked-not-run",raw_bytes=len(raw),raw_sha256=sha256(raw).hexdigest())
    except Exception as e:
        evidence.update(status="failed-no-retry",error=str(e))
        raise
    finally:
        (out/"terminal.json").write_text(json.dumps(evidence,indent=2)+"\n")
        print(json.dumps(evidence,indent=2))

if __name__=="__main__":
    main()
