"""Admit the archived LX pandas+xarray pair; default never compiles/starts a guest."""
import argparse
from datetime import datetime,timezone
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

R=Path(__file__).resolve().parent
PINS = {
    "left.nc": "3023556b2b88508cc321a46066348719731c0f410dd823d0ffa62de8ba870c79",
    "right.nc": "a7e1dff183b87970a499e737ee6010f0c4b2c4f5d6a8a38d306cd564f8736138",
    "areq.json": "1b34eff73b3b28dbd31b84a7baa2a816964578b705ca163efdd9edbd0fd04ab3",
    "weighted.nc": "b10f09cfed2f7175b353a5a01ae59451d660c50405db9b6d16c4d60f93d7e1e6",
    "wreq.json": "812fbe295a4bcb2051a2c9764ffab1d78ec8b8d00d87c3ea4c3e4f5aa07eb593",
    "oracle.py": "c487113223985f65364d90da24a6cd6e339ff615fa82bbf1429a093dd9158699",
    "oracle_alignment.py": "9bfeb1d5daac6478ab6445f47a47d9ef04af3aa345f793a176648f77862395f6",
    "oracle_weighted.py": "a2f56be9cedef3be13b593f2598082b9dbf4811d199bcb89f0a91b432bdfe4fc",
    "standalone_alignment.json": "b3e0e2384a30b2caf8e43cc1b2a2b798e69a02b6c2697583a960f07b11c323ce",
    "standalone_weighted.json": "d4fc9c7627c73f75861c10a242d90e5881f344946e77f1ee01bcccc154528ff4",
    "project.zip": "b55095187c42105f83cb133fc5da2a1bead366d8b69b2911642524acf893e3fc",


    "project-bundle.mjs": "27c9bfbfe22248f5bac368a853e7924ed98b7d816acc68bb7e3100df19dfa51e",
    "transfer-session.mjs": "df5f8296dd6cfb1d898a0faddc00413497af0c0db1ae4b48c09c79cca2714e1e",


    "python315-metered.wasm": "b8a646b5fba1e48be1a91c1b3b3708f46ed53431e0f0a2fecb2e0a8750742806",
    "python315.zip": "642e67f002609732c8008163233952c4494f4bcdec8144fe82d5f8ee167c8896",
    "shim/dist/debug.js": "a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328",
    "shim/dist/fd.js": "9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c",
    "shim/dist/fs_mem.js": "85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324",
    "shim/dist/fs_opfs.js": "4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869",
    "shim/dist/index.js": "7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605",
    "shim/dist/strace.js": "ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be",
    "shim/dist/wasi.js": "168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa",
    "shim/dist/wasi_defs.js": "0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194",
    "shim/package.json": "4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c",
    "site-wasi-runtime.mjs": "df1834a2125acb0153d42aa8278964d0d523b5437eb092f30e0c4a4c469b22c0",
}
FILES = ("python315-metered.wasm","python315.zip","site-wasi-runtime.mjs","project.zip","project-bundle.mjs","transfer-session.mjs",
         "shim/package.json","shim/dist/debug.js","shim/dist/fd.js","shim/dist/fs_mem.js","shim/dist/fs_opfs.js",
         "shim/dist/index.js","shim/dist/strace.js","shim/dist/wasi.js","shim/dist/wasi_defs.js")
NODE = """
import {readFileSync as read} from 'node:fs';
import {createWasiRunner} from './site-wasi-runtime.mjs';
import {l1ProjectProgram} from './project-bundle.mjs';
const project = {entry_module:'batch_job',argv:[]};
const wasm=new WebAssembly.Module(read('python315-metered.wasm'));
const run=createWasiRunner(wasm,read('python315.zip'));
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
    require(b"pandas._libs.groupby" in raw and b"pandas._libs.tslibs.timestamps" in raw,"native pandas")


def load(runtime):
    inputs={}
    for name in FILES:
        cap = 48<<20 if name.endswith(".wasm") else 32<<20 if name=="python315.zip" else 262144
        inputs[name]=read(runtime/name,cap,PINS[name])
    for name in ('left.nc', 'right.nc', 'areq.json', 'weighted.nc', 'wreq.json', 'oracle.py', 'oracle_alignment.py', 'oracle_weighted.py', 'standalone_alignment.json', 'standalone_weighted.json'):
        inputs[name]=read(R/name,65536,PINS[name])
    abi(inputs["python315-metered.wasm"])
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
    report=dict(scope="ordinary-lx-batch-xarray-two-analyses",sha256=PINS,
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
