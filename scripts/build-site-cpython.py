"""Bundle a fixed CPython probe for Sites; no host node/npm modules at runtime."""
import base64, hashlib, json, re, sys, zipfile
from pathlib import Path
source=Path(sys.argv[1]); dest=Path(sys.argv[2]); dest.mkdir(parents=True,exist_ok=True)
wheel=Path(sys.argv[3]) if len(sys.argv)>3 else None
assets={
'pyodide.mjs':"1bb8cc14f9405aaa7cd4e00c12edd0a8539de9cc026618d6ee5a9663f367dc70",
'pyodide.asm.mjs':"22514b8be6980e28a02c8b1d6387ce8dfe666fc4edf8d547cff5dce29ff4d972",
'pyodide.asm.wasm':"e14d49ceca9b4a0e274ea918f3a898de2d3880b6e5573a6cfe1a2267ecc70329",
'python_stdlib.zip':"2bd3394a145bfbbe5bbc9d9d6ab9136abbb986c6fef6c142b3a2962227aa5c28",
'pyodide-lock.json':"5dc2fc119108bc148c7457dc86e7675b5c87e1cafd420b9c34c1eaef7b36c010",
}
def pinned(name):
    content=(source/name).read_bytes()
    if hashlib.sha256(content).hexdigest()!=assets[name]:raise ValueError(name+" sha256 mismatch")
    return content
def one(text,match,replacement):
    if text.count(match)!=1:raise ValueError("unexpected upstream loader structure")
    return text.replace(match,replacement)
def prune_node(text):
    return re.sub(r'import\("(?:node:[^"]+|ws)"\)', '(Promise.reject(new Error("Node imports are unavailable in L1")))',text)
loader=pinned('pyodide.mjs').decode()
# Hosted workerd can expose a compatibility process shim; target Workers explicitly.
loader=one(loader,'n=typeof process=="object"&&typeof process.versions=="object"&&typeof process.versions.node=="string"&&!process.browser','n=false')
helper=re.search(r'var G=W\("([A-Za-z0-9+/=]+)"\)',loader)
if not helper:raise ValueError("fixed helper WASM not found")
(dest/'cpython-helper.wasm').write_bytes(base64.b64decode(helper[1]))
(dest/'cpython-core.wasm').write_bytes(pinned('pyodide.asm.wasm'))
loader=one(loader,'let e=await WebAssembly.compile(G);return await WebAssembly.instantiate(e)','return await WebAssembly.instantiate(l1PyHelper,{})')
loader=one(loader,'let{binary:t,response:n}=_(e+"pyodide.asm.wasm"),i=K()','let i=K()')
loader=one(loader,'let l;n?l=await WebAssembly.instantiateStreaming(n,s):l=await WebAssembly.instantiate(await t,s);let{instance:d,module:u}=l;r(d,u)','let d=await WebAssembly.instantiate(l1CPython,s);r(d,l1CPython)')
loader=one(loader,'function he(e){let t=j(e);','function he(e){let t=Promise.resolve(Uint8Array.from(atob(l1Stdlib),c=>c.charCodeAt(0)));')
deps='import l1CPython from "./cpython-core.wasm";\nimport l1PyHelper from "./cpython-helper.wasm";\nconst location = new URL("https://l1.unjuno.chatgpt.site/"); const fetch=()=>Promise.reject(new Error("offline CPython probe"));\n'
deps+='const l1Stdlib='+json.dumps(base64.b64encode(pinned('python_stdlib.zip')).decode())+';\n'
(dest/'cpython-loader.mjs').write_text(deps+prune_node(loader))
asm=one(pinned('pyodide.asm.mjs').decode(),'var ENVIRONMENT_IS_WORKER=!!globalThis.WorkerGlobalScope;','var ENVIRONMENT_IS_WORKER=true;')
asm=one(asm,'var ENVIRONMENT_IS_NODE=globalThis.process?.versions?.node&&globalThis.process?.type!="renderer";','var ENVIRONMENT_IS_NODE=false;')
if wheel:
    raw=wheel.read_bytes()
    if hashlib.sha256(raw).hexdigest()!='a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf':
        raise ValueError('NumPy wheel sha256 mismatch')
    side=[]
    with zipfile.ZipFile(wheel) as z:
        for name in z.namelist():
            if name.endswith('.so'):
                fname=f'numpy-side-{len(side)}.wasm'; binary=z.read(name)
                if not binary.startswith(b'\x00asm'):raise ValueError('invalid side module')
                (dest/fname).write_bytes(binary)
                side.append((name.split('/')[-1],fname))
    if len(side)!=13 or len({k for k,_ in side})!=len(side):raise ValueError('Unexpected NumPy module list')
    asm=''.join(f'import side{i} from "./{fname}";\n' for i,(_,fname) in enumerate(side))+'const l1StaticNumpy=new Map(['+','.join(f'[{json.dumps(k)},side{i}]' for i,(k,_) in enumerate(side))+']);\n'+asm
    asm=one(asm,'var loadWebAssemblyModule=(binary,flags,libName,localScope,handle)=>{var metadata=', 'var loadWebAssemblyModule=(binary,flags,libName,localScope,handle)=>{binary=l1StaticNumpy.get(libName.split("/").pop())??binary;var metadata=')
    signatures=(Path(__file__).resolve().parent.parent/'fixtures/pyodide314-numpy-linkers.hex').read_text().splitlines()
    if not 1<=len(signatures)<=64 or any(not re.fullmatch(r'[0-9a-f]{16,2048}',h) or not h.startswith('0061736d01000000') for h in signatures):
        raise ValueError('Invalid static linker fixture')
    pre=[]
    for i,h in enumerate(signatures):
        f=f'cpython-linker-{i}.wasm'; (dest/f).write_bytes(bytes.fromhex(h)); pre.append((h,f))
    asm=''.join(f'import linker{i} from "./{fname}";\n' for i,(_,fname) in enumerate(pre))+'const l1LinkerTable=new Map(['+','.join(f'[{json.dumps(h)},linker{i}]' for i,(h,_) in enumerate(pre))+']);\n'+'function l1LinkerModule(bytes){const key=Array.from(bytes,x=>x.toString(16).padStart(2,"0")).join(""); const m=l1LinkerTable.get(key);if(!m)throw new Error("Unbundled linker signature");return m;}\n'+asm
    asm=one(asm,'var module=new WebAssembly.Module(bytes);var instance=new WebAssembly.Instance(module,{e:{f:func}});','var module=l1LinkerModule(bytes);var instance=new WebAssembly.Instance(module,{e:{f:func}});')
    asm=one(asm,'function getWasmTrampolineModule(){return new WebAssembly.Module(hexStringToUTF8Array(', 'function getWasmTrampolineModule(){return l1LinkerModule(hexStringToUTF8Array(')
    (dest/'numpy-wheel.mjs').write_text('export default '+json.dumps(base64.b64encode(raw).decode())+';\n')
(dest/'cpython-asm.mjs').write_text('const location = new URL("https://l1.unjuno.chatgpt.site/"); const fetch=()=>Promise.reject(new Error("offline CPython probe"));\n'+prune_node(asm))
lock=json.loads(pinned('pyodide-lock.json'))
(dest/'cpython-lock.mjs').write_text('export default '+json.dumps(lock,separators=(',',':'))+';\n')
(dest/'cpython-probe.mjs').write_text('''import {loadPyodide} from './cpython-loader.mjs';
import createPyodideModule from './cpython-asm.mjs';
import lockFileContents from './cpython-lock.mjs';
// This fixed diagnostic runs no user-supplied program and has no host bindings.
let started;
export async function runFixedPython(){
  const phases=[];
  try{
    if(typeof WebAssembly.Suspending!=='function'||typeof WebAssembly.promising!=='function'){
      return {runtime:'site_worker',status:'blocked',stage:'wasm_jspi'};
    }
    phases.push('wasm_jspi');
    started ??= loadPyodide({indexURL:'https://l1.unjuno.chatgpt.site/',
      packageBaseUrl:'https://l1.unjuno.chatgpt.site/',lockFileContents,
      createPyodideModule,jsglobals:Object.create(null),enableRunUntilComplete:false,packages:[]});
    const py=await started;
    phases.push('python_started');
    const output=py.runPython("import sys; (sys.implementation.name + ' ' + sys.version.split()[0] + ' ' + str(sum(range(10))))");
    return {runtime:'site_worker',status:'passed',output,phases};
  }catch(e){
    const diagnostic=String(e?.message??e).slice(0,180);
    return {runtime:'site_worker',status:'blocked',stage:phases.at(-1)??'bootstrap',diagnostic};
  }
}
''')

if wheel:
    with (dest/'cpython-probe.mjs').open('a') as f:
        f.write("""
let numpyFixture;
export async function runFixedNumpy(){
 const runtime=await runFixedPython();
 if(runtime.status!=='passed')return runtime;
 numpyFixture ??= (async()=>{
  try{
   const py=await started;
   const {default:wheel}=await import('./numpy-wheel.mjs');
   py.unpackArchive(Uint8Array.from(atob(wheel),c=>c.charCodeAt(0)), 'zip', {extractDir:'/opt/l1-numpy'});
   const output=py.runPython("import sys; sys.path.insert(0, '/opt/l1-numpy'); import numpy as np; (np.__version__ + ' ' + str(int(np.dot([1,2,3],[1,2,3]))))");
   return {runtime:'site_worker',status:'passed',output,phases:['python_started','numpy_loaded']};
  }catch(e){return {runtime:'site_worker',status:'blocked',stage:'numpy_import_or_execution',diagnostic:String(e?.message??e).slice(0,240)};}
 })();
 return numpyFixture;
}
""")

if wheel:
    runner=(Path(__file__).resolve().parent.parent/'executor/site_python_job.py').read_text()
    with (dest/'cpython-probe.mjs').open('a') as f:
        f.write('\nconst siteJobProgram='+json.dumps(runner)+';\n')
        f.write("""
let jobEntrypoint;
export async function runUserSitePython(job){
 const ready=await runFixedNumpy();
 if(ready.status!=='passed')return {runtime:'site_worker',language:'site-python',stdout:'',stderr:'site_numpy_initialization_failed',exit_code:1};
 try{
  const py=await started;
  if(!jobEntrypoint){py.runPython(siteJobProgram);jobEntrypoint=py.globals.get('l1_job_run');}
  return JSON.parse(jobEntrypoint(JSON.stringify({code:job.code,inputs:job.inputs??{}})));
 }catch(e){return {runtime:'site_worker',language:'site-python',stdout:'',stderr:'site_python_execution_failed',exit_code:1};}
}
""")
