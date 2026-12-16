"""Hash exact link closure from the historical terminal. Never invokes a compiler or WASM."""
import argparse, hashlib, json, pathlib
p=argparse.ArgumentParser()
p.add_argument("original",type=pathlib.Path); p.add_argument("cpython",type=pathlib.Path)
p.add_argument("provider_manifest",type=pathlib.Path); p.add_argument("sdk",type=pathlib.Path)
p.add_argument("meter",type=pathlib.Path);p.add_argument("wabt",type=pathlib.Path)
a=p.parse_args()
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
link=a.original/"link"; native=a.original/"native"
def tree(root):
    files={x.relative_to(root).as_posix():sha(x) for x in sorted(root.rglob("*")) if x.is_file()}
    assert files
    return dict(count=len(files),sha256=hashlib.sha256(json.dumps(files,sort_keys=True,separators=(",",":")).encode()).hexdigest())
pins=json.loads(a.provider_manifest.read_text())
old=json.loads((link/"link.started.json").read_text())
cc=json.loads((link/"binding.started.json").read_text())
assert not old["guest_allowed"] and not cc["guest_allowed"]
argv=old["argv"]
assert argv[0]==str(a.sdk/"bin/clang")
assert "-Wl,--initial-memory=41943040" in argv and "-Wl,--max-memory=100663296" in argv
argv_providers=[pathlib.Path(s).relative_to(native).as_posix() for s in argv if s.startswith(str(native)+"/")]
assert argv_providers==[v["path"] for v in pins["required_in_python_link_order"]]
providers={v["path"]:sha(native/v["path"]) for v in pins["required_in_python_link_order"]}
assert providers=={v["path"]:v["object_sha256"] for v in pins["required_in_python_link_order"]} and len(providers)==31
sdk={k:sha(a.sdk/k) for k in pins["sdk_members"]}
assert sdk==pins["sdk_members"]
base={s:sha(a.cpython/s) for s in argv if s.endswith((".o",".a")) and not s.startswith("/")}
assert sum(s.endswith(".o") for s in base)==236 and len(base)==243
external=[pathlib.Path(s) for s in argv if s.endswith(".a") and s.startswith("/")]
assert len(external)==20 and len(set(external))==20 and external[-1].name=="libz.a"
assert sha(link/"candidate.metered.wasm")=="afd877923dbd25e5a692e343a8088d6b662ff853652169f36718caea262f1ddb"
wabt={n:sha(a.wabt/n) for n in ("wasm-strip","wasm2wat","wat2wasm","wasm-validate","wasm-objdump")}
print(json.dumps(dict(
    compiler_tools=sdk,compiler_aliases={n:sha(a.sdk/"bin"/n) for n in ("clang","clang++","wasm-ld")},
    compiler_sysroot=tree(a.sdk/"share/wasi-sysroot"),py_objects_and_archives=base,providers=providers,
    external_archives={s.relative_to(a.sdk.parents[1]).as_posix():sha(s) for s in external},baseline_registrations_sha256=sha(link/"inittab.o"),
    headers=dict(python=tree(a.cpython.parents[1]/"Include"),python_config=sha(a.cpython/"pyconfig.h"),
                 lightgbm=tree(native/"lightgbm-4.6.0/include")),
    meter_sha256=sha(a.meter),wabt=wabt,typed_baseline_sha256=sha(link/"base.abi"),
    historical_argv=dict(compile=sha(link/"binding.started.json"),link=sha(link/"link.started.json")),
    limits=dict(native_wall_seconds=720,minimum_memavailable_kib=4194304,minimum_free_scratch_kib=524288,
                initial_wasm_bytes=41943040,max_wasm_bytes=100663296,typed_imports=42)),indent=2,sort_keys=True))
