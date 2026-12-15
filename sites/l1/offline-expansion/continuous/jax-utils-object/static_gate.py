"""One pinned JAX C++ header syntax gate, never links or invokes a guest."""
import hashlib,json,os,pathlib,re,subprocess,sys,time

def sha(b):
    return hashlib.sha256(b).hexdigest()

def exact(f,h):
    data=f.read_bytes()
    if sha(data)!=h: raise ValueError(f"wrong SHA: {f.name}")
    return data

def record(path,d):
    with path.open("x") as f:
        f.write(json.dumps(d,indent=2,sort_keys=True)+"\n")
        f.flush(); os.fsync(f.fileno())

def main(root,cpy,sdk):
    manifest=exact(root/"source-manifest.json","4c966048ede31726254835404316e91568d743b1fdac4169afd540806a4a66be")
    pins=json.loads(manifest)
    assert len(pins)==150
    for name,entry in pins.items():
        assert re.fullmatch(r"[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*",name) and ".." not in name
        b=exact(root/name,entry["sha256"])
        assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==entry["git_blob"]
    utility=root/"origin/jaxlib/utils.cc"
    exact(utility,"5c7241a31ef69cd66f65ace157f898a25ec09457dd163cc74247cdaeb69258bb")
    exact(root/"overlay/absl/base/config.h","3aab9a9d3d7757af9f8b16c4826c6a876bc86985f67bd5e13500d1f924e9cabf")
    inc=cpy/"Include"; conf=cpy/"cross-build/wasm32-wasip1"
    exact(inc/"Python.h","16a0a81c86d9483bab034b94686cdba00ce49ed7332e6409ce7177382b4516c5")
    exact(conf/"pyconfig.h","cd3cc769fbf9af8c64e327b6f0e24fb24ea44e375a047a661ae606b2b3ed2456")
    clang=sdk/"bin/clang++"
    clangsha="061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea"
    exact(clang,clangsha)
    flags=["--target=wasm32-wasip1","-std=c++17","-fwasm-exceptions","-DNB_BUILD=1",
           "-DNB_SHARED=1","-fsyntax-only","-ferror-limit=1","-fno-color-diagnostics","-x","c++"]
    includes=[root/"overlay",root/"nanobind/include",root/"abseil",inc,conf]
    command=[str(clang),*flags]
    for p in includes: command.extend(["-I",str(p)])
    command.append(str(utility))
    r=dict(scope="genuine JAX utils.cc C++ syntax only; no XLA implementation, linker, or guest",
        jax="c8032a9904eeb2410995425f817929f507fe22d5",
        xla_manifest_revision="df971129bd82e381954da0185b534220e21798a4",
        nanobind="b4b933111fa61815f3f5b509fde80c24f029ac26",
        abseil="fb3621f4f897824c0dbe0615fa94543df6192f30",
        fixture_sha256=sha(utility.read_bytes()),compiler_sha256=clangsha,
        dependency_bundle_manifest_sha256=sha(manifest), verified_blobs=len(pins),
        compiler_flags=flags,timeout_s=35,guest_calls=0,linker_calls=0, compiler_calls=1)
    attempt=root/"p23-syntax"; attempt.mkdir(exist_ok=False)
    record(attempt/"attempt.json",dict(r,state="pending_or_started"))
    started=time.monotonic()
    try:
        p=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=35)
        def normalized(s):
            for actual,label in [(root,"$SOURCE"),(cpy,"$CPYTHON"),(sdk,"$WASI_SDK")]:
                s=s.replace(os.fsencode(actual),label.encode())
            return s
        stderr=normalized(p.stderr)
        r.update(exit_code=p.returncode,stop_observed=True,duration_s=time.monotonic()-started,
            stderr_bytes=len(p.stderr),stderr_sha256=sha(stderr),stdout_bytes=len(p.stdout),
            first_fatal=next((line for line in stderr.decode().splitlines() if "error:" in line),None),
            stderr=stderr.decode(errors="replace")[:4000],lexical_only=True)
    except subprocess.TimeoutExpired:
        r.update(exit_code=124,stop_observed=True,duration_s=time.monotonic()-started,
                 first_fatal="syntax process timed out before reporting a compiler boundary")
    record(attempt/"terminal.json",r)
    print(json.dumps(r,sort_keys=True))
if __name__=="__main__":
    main(*map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:]))
