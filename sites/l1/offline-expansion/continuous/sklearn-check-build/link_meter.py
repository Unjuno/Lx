import gzip, hashlib, json, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0,"/workspace/shared/lx-opt-6VfAW1")
from link_python import resolve_recipe, verify_tools, SDK, CROSS, LINKER, TABLE, sha
from meter_python import meter, WABT
from run_python import inspect
root,wabt,donor,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
here=Path(__file__).resolve().parent
obj=here/"check-build-wasi-1/_check_build.o"
def check(path,pin):
    if sha(path.read_bytes())!=pin:
        raise ValueError(f"pin mismatch: {path}")
verify_tools(root)
check(root/SDK/"wasm-ld", LINKER)
check(obj,"f48bed8d78777984e9efe83d6c847c47f73bd12f518180a477343bc5f5341ad7")
for name,pin in WABT.items():
    check(wabt/name,pin)
table=root/"l1-scipy-link/inittab.c"
check(table,TABLE)
args=resolve_recipe(root)
baseline=gzip.decompress((donor/"python315-metered.wasm.gz").read_bytes())
assert sha(baseline)=="03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652"
out.mkdir()
at=time.monotonic()
receipt={"scope":"offline_link_meter_loader_admission_only","guest_count":0}
def invoke(args,**kwargs):
    subprocess.run(args,check=True,timeout=135,**kwargs)
try:
    r=(here/"probe_main.c").read_text().split("int main(",1)[0]
    r+='\n__attribute__((constructor)) static void register_sklearn_probe(void) {\n if (PyImport_AppendInittab("sklearn.__check_build._check_build", init_sklearn_check_build) < 0) __builtin_trap();\n}\n'
    (out/"register.c").write_bytes(table.read_bytes()+r.encode())
    invoke([root/SDK/"clang","--target=wasm32-wasip1","-Oz","-I"+str(root/"Python-3.15.2/Include"),"-I"+str(root/CROSS),"-c",out/"register.c","-o",out/"register.o"])
    compact=out/"compact.wasm"; metered=out/"metered.wasm"
    args[args.index("python.wasm")]=str(compact)
    i=args.index("Modules/inittab.o")
    args[i:i+1]=[str(out/"register.o"),str(obj)]
    invoke(args+["-Wl,--strip-all","-Wl,--threads=1","-Wl,--compress-relocations"],cwd=root/CROSS)
    with tempfile.TemporaryDirectory(dir=out) as td:
        plain=Path(td)/"plain.wat"; met=Path(td)/"meter.wat"
        invoke([wabt/"wasm2wat","--enable-all",compact,"-o",plain])
        with plain.open("rb") as src,met.open("wb") as dst:
            receipt["functions"],receipt["loops"]=meter(src,dst)
        invoke([wabt/"wat2wasm","--enable-all",met,"-o",metered])
    invoke([wabt/"wasm-validate","--enable-all",metered])
    raw=metered.read_bytes()
    abi=inspect(raw)
    assert len(raw)<32*1024**2 and abi["memory"]==[640,1536]
    assert [(n,k) for n,k,_ in abi["exports"]]==[("memory",2),("_start",0),("__l1_remaining",3)]
    receipt.update(compact_sha256=sha(compact.read_bytes()),metered_sha256=sha(raw),metered_bytes=len(raw),memory=abi["memory"])
    invoke(["node",here/"admit.mjs",metered,donor])
    receipt["status"]="PASS"
except Exception as exc:
    receipt.update(status="FAIL",reason=str(exc))
    raise
finally:
    receipt["elapsed_s"]=time.monotonic()-at
    (out/"link-result.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(receipt)
