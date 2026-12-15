"""Meter the already-linked SCS module; this program does not start a guest."""
import hashlib,json,subprocess,sys,tempfile,time
from pathlib import Path
from threading import Timer
from io import BytesIO
from meter_python import meter, WABT
from run_python import inspect
PIN="ebbec2a50c5a5373811717705d57c621d9f6beba5731d381b8205007e7593419"
def sha(b): return hashlib.sha256(b).hexdigest()
def leb(f):
    n=0
    for shift in range(0,35,7):
        b=f.read(1)[0];n|=(b&127)<<shift
        if b<128:return n
    raise ValueError("leb")
def uleb(n):
    a=bytearray()
    while n>=128:a.append((n&127)|128);n>>=7
    a.append(n);return bytes(a)
def sections(b):
    f=BytesIO(b[8:]);out={}
    while tag:=f.read(1):
        n=leb(f);out[tag[0]]=f.read(n)
    return out
def verify(original,instrumented):
    x,y=map(sections,(original,instrumented))
    assert x.keys()==y.keys() and {k for k in x if x[k]!=y[k]}=={3,6,7,10}
    a,b=BytesIO(x[10]),BytesIO(y[10])
    count=leb(a); assert leb(b)==count+1
    prefix=b"\x10"+uleb(count+len(inspect(original)["imports"]))
    calls=0
    for _ in range(count):
        old,new=a.read(leb(a)),b.read(leb(b))
        body=BytesIO(old)
        for _ in range(leb(body)):leb(body);body.read(1)
        n=body.tell()
        assert prefix not in old and new[n:].startswith(prefix) and new.replace(prefix,b"")==old
        calls+=new.count(prefix)
    assert b.read(leb(b)) and not b.read(1) and not a.read(1)
    return count,calls
def main(inp,tools,out,execute):
    original=inp.read_bytes();assert sha(original)==PIN and not out.exists()
    for n,h in WABT.items():assert sha((tools/n).read_bytes())==h,n
    base=inspect(original)
    assert base["memory"]==[640,1536] and len(base["imports"])==42
    print(json.dumps(dict(compact=PIN,bytes=len(original),wabt=WABT)),flush=True)
    if not execute:return
    out.mkdir(mode=0o700)
    stamp={"compact":PIN}
    start=time.monotonic()
    try:
        with tempfile.TemporaryDirectory(dir="/tmp",prefix="lx-scs-wat-") as td:
            wat=Path(td)/"metered.wat"
            with wat.open("xb") as dst,subprocess.Popen([tools/"wasm2wat","--enable-all",inp],stdout=subprocess.PIPE) as p:
                watchdog=Timer(120,p.kill);watchdog.start()
                try:
                    n,l=meter(p.stdout,dst)
                    if p.wait(timeout=10):raise RuntimeError("wasm2wat")
                finally:
                    watchdog.cancel()
                    if p.poll() is None:p.kill()
            wasm=out/"metered.wasm"
            subprocess.run([tools/"wat2wasm","--enable-all",wat,"-o",wasm],timeout=120,check=True)
        subprocess.run([tools/"wasm-validate","--enable-all",wasm],timeout=45,check=True)
        raw=wasm.read_bytes();abi=inspect(raw)
        assert abi["memory"]==base["memory"] and abi["imports"]==base["imports"] and len(raw)<32<<20
        assert [(x,t) for x,t,_ in abi["exports"]]==[("memory",2),("_start",0),("__l1_remaining",3)]
        assert verify(original,raw)==(n,n+l)
        stamp.update(status="PASS",sha256=sha(raw),bytes=len(raw),functions=n,loop_headers=l,unchanged_function_bodies=n)
    except Exception as e:
        stamp.update(status="FAIL",reason=type(e).__name__)
        raise
    finally:
        stamp["elapsed_s"]=time.monotonic()-start
        (out/"scs-meter-result.json").write_text(json.dumps(stamp,indent=2)+"\n")
        print(json.dumps(stamp))
if __name__=="__main__":
    if len(sys.argv) not in (4,5) or (len(sys.argv)==5 and sys.argv[4]!="--meter"):
        raise SystemExit("meter_scs.py ORIGINAL WABT_BIN FRESH_OUT [--meter]")
    main(*(Path(s).resolve() for s in sys.argv[1:4]),len(sys.argv)==5)
