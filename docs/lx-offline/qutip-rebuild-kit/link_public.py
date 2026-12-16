"""Isolated offline link/meter; does not execute QuTiP."""
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys

from prepare import SDK, WASIPY
from reconstruct import digest, record, require

METER_SHA = "de214b5d87e5417ac125d0aec8a3e9cc00e3c0970fea64447596d29bb1fd4503"


def main(root, job, work, meter):
    require(digest(meter)==METER_SHA, "unrecognized original LX meter")
    journal = job/"link-attempt.json"
    require(not journal.exists() and not (job/"link-terminal.json").exists(), "no link replay")
    require(not any((job/n).exists() for n in ("inittab.o","python.raw.wasm","python315-metered.wasm")),
            "unknown link artifact")
    plan = json.loads((job/"plan.json").read_bytes())
    objects = json.loads((job/"compile-terminal.json").read_bytes())
    names = set(plan["modules"])|set(plan["extra_cpp"])
    require(objects["status"]=="all_direct_objects_scanned" and not objects["collisions"]
            and not objects["blocked"] and objects["stop_observed"] and objects["plan_sha256"]==digest(job/"plan.json")
            and set(objects["reports"])==names, "direct symbol gate not passed")
    require(all(digest(job/(n+".o"))==r["object_sha256"] for n,r in objects["reports"].items()),
            "reconstructed object changed")
    require(all(digest(Path(n))==h for n,h in plan["inputs"].items()),"donor changed")
    require(digest(job/"python315.zip")==plan["runtime_zip_sha256"],"ZIP changed")
    env={"PATH":"/usr/bin:/bin","LC_ALL":"C","HOME":str(job),"TMPDIR":str(job)}
    log=(root/"l1-scipy-link/build.log").read_text()
    require("signature mismatch" not in log and "duplicate symbol" not in log, "archived donor issues")
    record(journal, {"status":"link_started","guest":False,
                     "plan_sha256":digest(job/"plan.json"),"stop_observed":False})
    phases={}
    wabt=work/"wabt-native/bin"

    def run(label,args,seconds):
        with (job/(label+".v2.stdout")).open("xb") as f,(job/(label+".v2.stderr")).open("xb") as e:
            p=subprocess.Popen(args,cwd=plan["cwd"],env=env,stdout=f,stderr=e,
                               stdin=subprocess.DEVNULL,start_new_session=True)
            try:
                code=p.wait(timeout=seconds)
            except BaseException:
                try:
                    os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait()
                raise
        phases[label]={"exit":code}
        require(code==0,f"{label} exit {code}")
        return (job/(label+".v2.stdout")).read_text(errors="replace")

    try:
        envsdk=root/SDK
        definitions = {s for r in objects["reports"].values() for s in r["strong"]}
        # Audit plugin strong symbols against all already pinned link inputs too,
        # conservatively rejecting even a potential archive-member clash.
        donor_output = run("donor-symbols",[envsdk/"bin/llvm-nm","-A","-P","--extern-only",
                           "--defined-only","--no-demangle",
                           *[p for p in plan["inputs"] if p.endswith((".o",".a",".so"))]],30)
        diag=(job/"donor-symbols.v2.stderr").read_text().splitlines()
        require(all(line.endswith("no symbols") for line in diag),"unexpected nm stderr")
        collisions = {}
        for row in donor_output.splitlines():
            provider,sep,cols = row.rpartition(": ")
            fields = cols.split()
            if sep and len(fields)==4:
                name,kind,_,_ = fields
                if name in definitions and kind not in "UvwVWCu":
                    collisions.setdefault(name,[]).append(Path(provider).name)
            elif row and not row.endswith("no symbols"):
                raise ValueError("unknown donor symbol row")
        require(not collisions, "strong symbol clash with donor: "+str(collisions)[:1000])
        run("compile-registry",[envsdk/"bin/clang","--no-default-config","--target=wasm32-wasip1",
             "--sysroot="+str(envsdk/"share/wasi-sysroot"),"-fwasm-exceptions",
             "-I"+str(root/"Python-3.15.2/Include"),"-I"+str(root/WASIPY),"-c",
             job/"inittab.c","-o",job/"inittab.o"],30)
        result=run("link",plan["link"],100)
        result += (job/"link.v2.stderr").read_text(errors="replace")
        require(not re.search(r"signature mismatch|duplicate symbol|undefined symbol",result),
                "native link diagnostic")
        raw,wat,mwat,final=[job/n for n in ("python.raw.wasm","python.wat","python.metered.wat",
                                            "python315-metered.wasm")]
        stripped=job/"python.stripped.wasm"
        run("strip",[wabt/"wasm-strip",raw,"-o",stripped],45)
        run("disassemble",[wabt/"wasm2wat","--enable-all",stripped,"-o",wat],120)
        run("meter",[sys.executable,meter,wat,mwat],150)
        run("assemble",[wabt/"wat2wasm","--enable-all",mwat,"-o",final],120)
        run("validate",[wabt/"wasm-validate","--enable-all",final],60)
        a=run("dump-new",[wabt/"wasm-objdump","-x",final],30)
        b=run("dump-donor",[wabt/"wasm-objdump","-x",work/"l1-scipy-ode.metered.wasm"],30)
        def abi(t):
            types=dict(re.findall(r"type\[(\d+)\] ([^\n]+)",t))
            return {name:types[sig] for sig,name in re.findall(
                r"sig=(\d+) [^\n]+ <- (wasi_snapshot_preview1\.\w+)",t)}
        observed=abi(a)
        require("Import[42]:" in a and len(observed)==42 and observed==abi(b),"WASI host imports changed")
        require("initial=640 max=1536" in a and "Export[3]:" in a and all(
            '-> "'+n+'"' in a for n in ("_start","memory","__l1_remaining")), "wrong LX ABI")
        result={"status":"linked_metered_static","bytes":final.stat().st_size,
                "wasm_sha256":digest(final),"zip_sha256":plan["runtime_zip_sha256"],
                "registrations":plan["registrations"],"memory_max_mib":96,"imports":42}
    except BaseException as exc:
        result={"status":"blocked","error":repr(exc)[:500]}
        raise
    finally:
        result.update({"stop_observed":True,"guest_executed":False,"phases":phases,
                       "plan_sha256":digest(job/"plan.json")})
        record(job/"link-terminal.json",result)
        print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    _, b, p, w, meter, auth=sys.argv
    require(auth=="--fresh-link","requires fresh authorization")
    main(*[Path(n).resolve(strict=True) for n in (b,p,w,meter)])
