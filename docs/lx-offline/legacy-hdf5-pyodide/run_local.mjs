import assert from "node:assert/strict";
import fs from "node:fs";
import {createHash} from "node:crypto";
import {performance} from "node:perf_hooks";
import {fileURLToPath,pathToFileURL} from "node:url";
const sha=b=>createHash("sha256").update(b).digest("hex");
const dir=fileURLToPath(new URL(".",import.meta.url));
const pins={
  "pyodide-lock.json":"5dc2fc119108bc148c7457dc86e7675b5c87e1cafd420b9c34c1eaef7b36c010",
  "pyodide.mjs":"1bb8cc14f9405aaa7cd4e00c12edd0a8539de9cc026618d6ee5a9663f367dc70",
  "pyodide.asm.mjs":"22514b8be6980e28a02c8b1d6387ce8dfe666fc4edf8d547cff5dce29ff4d972",
  "pyodide.asm.wasm":"e14d49ceca9b4a0e274ea918f3a898de2d3880b6e5573a6cfe1a2267ecc70329",
  "python_stdlib.zip":"2bd3394a145bfbbe5bbc9d9d6ab9136abbb986c6fef6c142b3a2962227aa5c28",
  "h5py-3.13.0-cp314-cp314-pyemscripten_2026_0_wasm32.whl":"2e25205901ed3d47d1651ee55fa9eacc29473785fee2b64d9dac5a5d27f738f2",
  "numpy-2.4.6-cp314-cp314-pyemscripten_2026_0_wasm32.whl":"a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf",
  "pkgconfig-1.6.0-py3-none-any.whl":"721ee452ae0f46f7d41b0e8bc27ce5e2036e4691f1a8c08ec6b5ace221c6e1f1",
};
for(const [name,v] of Object.entries(pins))assert.equal(sha(fs.readFileSync(dir+name)),v);
const py=`
import base64, json, os, sys
from pathlib import Path
import numpy as np, h5py
p='/tmp/sample.h5'
assert not Path(p).exists()
with h5py.File(p,'w') as f:
    f.create_dataset('x',data=np.arange(12).reshape(3,4),compression='gzip')
with h5py.File(p,'r') as f:
    x=f['x']
    data=x[:]
    assert x.shape == (3,4) and int(data.sum()) == 66
    assert data.tolist() == [[0,1,2,3],[4,5,6,7],[8,9,10,11]]
    assert x.compression=='gzip'
    meta={'values':data.tolist(),'dtype':data.dtype.name,'shape':list(x.shape),
          'sum':int(data.sum()),'gzip_level':x.compression_opts,'hdf5_version':h5py.version.hdf5_version,
          'h5py':h5py.__version__,'numpy':np.__version__,'python':sys.version.split()[0], 'platform':sys.platform}
raw=Path(p).read_bytes()
os.unlink(p)
assert not Path(p).exists()
meta['base64']=base64.b64encode(raw).decode('ascii')
json.dumps(meta,separators=(',',':'),sort_keys=True)
`;
assert(!fs.existsSync("hdf5-a.started.json")&&!fs.existsSync("hdf5-a.terminal.json"));
const start=JSON.stringify({scope:"isolated unmodified public Emscripten build; not an LX runtime or a Site call", pins, source_sha256:sha(py), started_utc:new Date().toISOString(), node:process.version})+"\n";
fs.writeFileSync("hdf5-a.started.json",start,{flag:"wx"});
let fetchCalls=0; globalThis.fetch=()=>{fetchCalls++; throw Error("external fetch forbidden");};
const before=performance.now();
try{
 const {loadPyodide}=await import(pathToFileURL(dir+"pyodide.mjs").href);
 const rt=await loadPyodide({indexURL:dir,packages:["h5py"],jsglobals:Object.create(null),stdout:()=>{},stderr:()=>{}});
 const ready=performance.now();
 const result=JSON.parse(rt.runPython(py)); const t=performance.now();
 assert.equal(fetchCalls,0);
 assert.equal(result.h5py,"3.13.0");
 assert.equal(result.numpy,"2.4.6");
 const raw=Buffer.from(result.base64,"base64");
 assert(raw.length>0&&raw.length<64*1024);
 assert.equal(raw.toString("base64"),result.base64);
 const end={scope:"isolated stock Pyodide 314.0.8 (Emscripten standalone); not WASI, LX, or persistence proof",
  state:"terminal",exit:0,guests:1,hosted_jobs:0,external_fetch_calls:fetchCalls,boot_and_install_ms:ready-before,execution_ms:t-ready,
  start_sha256:sha(start),artifact_bytes:raw.length,artifact_sha256:sha(raw),result,utc:new Date().toISOString()};
 fs.writeFileSync("hdf5-a.terminal.json",JSON.stringify(end,null,2)+"\n",{flag:"wx"});
 fs.writeFileSync("sample.h5",raw,{flag:"wx"});
 const {base64,...publicValues}=result;
 console.log(JSON.stringify({state:end.state,boot:ready-before,run:t-ready,values:publicValues,bytes:raw.length,artifact:end.artifact_sha256}));
}catch(e){
 fs.writeFileSync("hdf5-a.terminal.json",JSON.stringify({scope:"isolated attempt",state:"failed",message:String(e?.message??e).slice(0,800),start_sha256:sha(start),external_fetch_calls:fetchCalls,hosted_jobs:0})+"\n",{flag:"wx"});
 throw e;
}
