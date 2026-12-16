"""Admit the bounded LX Gaussian Cube project; default never compiles/starts a guest."""
import argparse
from datetime import datetime,timezone
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

R=Path(__file__).resolve().parent
PINS = {
    "oracle.py": "90edd7ce9fface355588ae89f20cbec9b9f0eb23d4c9609cbc358d7514cf0339",
    "source.txt": "d7d81f3d6b83b733e3cfd99f2f19edd3a639360d3e9859b40c5de3071e221149",
    "python315.zip": "9a9c86ea397a92cfd71cf67d1561a2e8b2aa1d3a2ed6d9b0fa549e1918c7a36a",
    "project.zip": "80736f47a2a14e0cfe2e7f731a1df82b5806508d1c7f745ca3406c6f139fb120",


    "project-bundle.mjs": "27c9bfbfe22248f5bac368a853e7924ed98b7d816acc68bb7e3100df19dfa51e",
    "transfer-session.mjs": "df5f8296dd6cfb1d898a0faddc00413497af0c0db1ae4b48c09c79cca2714e1e",


    "python315-metered.wasm": "9aad004e94bcf47c9b199ccfce0a3d4afb146efcf3ecb2549d4b1b8e5e9c29a7",
    "shim/dist/debug.js": "a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328",
    "shim/dist/fd.js": "9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c",
    "shim/dist/fs_mem.js": "85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324",
    "shim/dist/fs_opfs.js": "4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869",
    "shim/dist/index.js": "7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605",
    "shim/dist/strace.js": "ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be",
    "shim/dist/wasi.js": "168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa",
    "shim/dist/wasi_defs.js": "0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194",
    "shim/package.json": "4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c",
    "site-wasi-runtime.mjs": "4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5",
}
FILES = ("python315-metered.wasm","python315.zip","site-wasi-runtime.mjs","project.zip","project-bundle.mjs","transfer-session.mjs",
         "shim/package.json","shim/dist/debug.js","shim/dist/fd.js","shim/dist/fs_mem.js","shim/dist/fs_opfs.js",
         "shim/dist/index.js","shim/dist/strace.js","shim/dist/wasi.js","shim/dist/wasi_defs.js")
NODE = """
import {readFileSync as read} from 'node:fs';
import {createWasiRunner} from './site-wasi-runtime.mjs';
import {l1ProjectProgram} from './project-bundle.mjs';
const project = {entry_module:'job',argv:[]};
const wasm=new WebAssembly.Module(read('python315-metered.wasm'));
const run=createWasiRunner(wasm,read('python315.zip'),new Uint8Array(0),Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]));
const output=run(l1ProjectProgram(project),{fuel:650000000,
  projectFiles:[{name:'project.zip',data:read('project.zip')}]});
process.stdout.write(JSON.stringify(output));
"""


def require(ok,label):
    if not ok:
        raise ValueError(label)


def read(path,cap,pin):
    require(not path.is_symlink() and path.is_file() and 0<path.stat().st_size<=cap,str(path))
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,str(path)+" changed")
    return data


def abi(raw):
    p=BytesIO(raw)
    require(p.read(8)==bytes.fromhex("0061736d01000000"),"WASM header")
    def leb():
        t=0
        for bits in range(0,35,7):
            b=p.read(1)[0]
            t|=(b&127)<<bits
            if b<128:return t
        raise ValueError("LEB")
    imports, exports, memory = set(), {}, None
    while kind:=p.read(1):
        length=leb()
        end=p.tell()+length
        if kind==bytes([2]):
            for _ in range(leb()):
                require(p.read(leb())==b"wasi_snapshot_preview1","import module")
                label=p.read(leb()).decode("ascii")
                require(label not in imports and leb()==0,"function import")
                imports.add(label)
                leb()
        elif kind==bytes([5]):
            memory=[leb(),leb(),leb(),leb()]
        elif kind==bytes([7]):
            for _ in range(leb()):
                name=p.read(leb()).decode("ascii")
                exports[name]=leb()
                leb()
        p.seek(end)
    require(len(imports)==43 and "fd_renumber" in imports and memory==[1,1,640,1536],"memory and ABI")
    require([exports.get(n) for n in ("_start","memory","__l1_remaining")]==[0,2,3],"metered exports")
    require(b"scipy.sparse._sparsetools" in raw and b"numpy._core._multiarray_umath" in raw,"native NumPy and SciPy sparse on pinned runtime")


def load(runtime):
    inputs={}
    for name in FILES:
        cap = 48<<20 if name.endswith(".wasm") else 32<<20 if name=="python315.zip" else 262144
        inputs[name]=read(runtime/name,cap,PINS[name])
    for name in ("oracle.py","source.txt"):
        inputs[name]=read(R/name,65536,PINS[name])
    abi(inputs["python315-metered.wasm"])
    with ZipFile(BytesIO(inputs["python315.zip"])) as stdlib:
        require(sha256(stdlib.read("ase/io/cube.py")).hexdigest()=="afdd8de31f3e88bb382fd9f3f78c7c7cd60130c4d284e3b3b0ae790b9d117ca1","official source on retained ASE profile")
    loader=inputs["site-wasi-runtime.mjs"]
    require(loader.count(b"fd_pwrite fd_renumber fd_sync")==1 and b"__l1_remaining" in loader
            and b"collect(4000)" in loader and b"collect(2000)" in loader,"fixed loader limits")
    return inputs


def journal(path,record):
    with path.open("x") as stream:
        json.dump(dict(record,utc=datetime.now(timezone.utc).isoformat()),stream,sort_keys=True,indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("runtime",type=Path)
    parser.add_argument("--run",action="store_true")
    parser.add_argument("--journal",type=Path)
    args=parser.parse_args()
    if args.run != (args.journal is not None):
        parser.error("--run and --journal must be paired")
    data=load(args.runtime)
    report=dict(scope="ordinary-lx-ase-cube-coarsening-direct-no-plugin-discovery",sha256=PINS,
                runner=sha256(Path(__file__).read_bytes()).hexdigest(),
                max_memory_mib=96,initial_memory_mib=40,fuel_cap=650000000,stdout_cap=4000,stderr_cap=2000)
    if not args.run:
        print(json.dumps(dict(report,state="preflight",instances=0),sort_keys=True))
        return
    require(not args.journal.exists() and not args.journal.is_symlink(),"prior journal; do not retry")
    p=subprocess.run(["node","--version"],capture_output=True,text=True,timeout=5,check=True)
    require(p.stdout.strip()=="v24.24.0","Node version")
    args.journal.mkdir()
    start,end=args.journal/"started.json",args.journal/"terminal.json"
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for name,body in data.items():
            destination=root/name
            destination.parent.mkdir(parents=True,exist_ok=True)
            with destination.open("xb") as f:f.write(body)
        journal(start,dict(report,state="pending_or_started"))
        mark=time.monotonic()
        p=subprocess.run(["node","--input-type=module","-"],input=NODE,cwd=root,text=True,
                         capture_output=True,timeout=90,check=True)
        duration=time.monotonic()-mark
        result=json.loads(p.stdout)
        ok=(result["exit_code"]==0 and result["termination"] is None and not p.stderr
            and not result["stderr"] and 0<result["fuel_used"]<=report["fuel_cap"]
            and len(result["stdout"].encode())<=report["stdout_cap"])
        audit=None
        if ok:
            q=subprocess.run(["python3","-IB","oracle.py"],cwd=root,text=True,input=result["stdout"],
                             capture_output=True,timeout=15)
            ok=q.returncode==0
            audit=json.loads(q.stdout) if ok else q.stderr[-1200:]
        receipt=dict(report,**result,state="terminal",instances=1,elapsed_s=duration,verified=ok,
                     oracle=audit,started_sha256=sha256(start.read_bytes()).hexdigest())
        journal(end,receipt)
        print(json.dumps(receipt,sort_keys=True))
        require(ok,"recorded unsuccessful terminal; do not retry")


if __name__=="__main__":
    main()
