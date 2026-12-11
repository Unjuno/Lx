import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
const root=path.resolve(process.argv[2]??'dist/server');
const get=(name)=>fs.readFileSync(path.join(root,name),'utf8');
const put=(name,body)=>fs.writeFileSync(path.join(root,name),body);
const exact=(s,old,revised)=>{assert.equal(s.split(old).length,2,'Unexpected legacy source');return s.replace(old,revised)};
let loader=get('cpython-loader.mjs'), probe=get('cpython-probe.mjs'), entry=get('index.js');
for (const [file,bytes,hash] of [
 ['cpython-stdlib.bin',2545550,'2bd3394a145bfbbe5bbc9d9d6ab9136abbb986c6fef6c142b3a2962227aa5c28'],
 ['numpy-wheel.bin',2960568,'a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf'],
]) {
 const data=fs.readFileSync(path.join(root,file));
 assert.equal(data.byteLength,bytes);
 assert.equal(createHash('sha256').update(data).digest('hex'),hash);
}
loader=exact(loader,'import l1Stdlib from "./cpython-stdlib.bin";\n','');
loader=exact(loader,'function he(e){let t=Promise.resolve(new Uint8Array(l1Stdlib));','function he(e){let t=Promise.resolve(e);e=undefined;');
loader=exact(loader,'n.FS.writeFile(`/lib/python${i}${s}.zip`,r)','n.FS.writeFile(`/lib/python${i}${s}.zip`,r),t=undefined');
loader=exact(loader,'function Ne(e){let t;return e.stdLibURL!=null?t=e.stdLibURL:t=e.indexURL+"python_stdlib.zip",','function Ne(e){const t=e.l1StdlibBytes;if(!(t instanceof Uint8Array))throw Error("legacy_stdlib_unavailable");delete e.l1StdlibBytes;return ');
probe="import {fetchLegacyAsset} from './legacy-pins.mjs';\n"+probe;
probe=exact(probe,'let started;\nexport async function runFixedPython(){',`let started;
function startPinned(bucket){
 return started??=(async()=>{
  const l1StdlibBytes=await fetchLegacyAsset(bucket,'stdlib');
  return await loadPyodide({indexURL:'https://l1.unjuno.chatgpt.site/',packageBaseUrl:'https://l1.unjuno.chatgpt.site/',
   lockFileContents,createPyodideModule,jsglobals:Object.create(null),enableRunUntilComplete:false,packages:[],l1StdlibBytes});
 })().catch(e=>{started=undefined;throw e;});
}
export async function runFixedPython(bucket){`);
probe=exact(probe,`    started ??= loadPyodide({indexURL:'https://l1.unjuno.chatgpt.site/',
      packageBaseUrl:'https://l1.unjuno.chatgpt.site/',lockFileContents,
      createPyodideModule,jsglobals:Object.create(null),enableRunUntilComplete:false,packages:[]});
    const py=await started;`,'    const py=await startPinned(bucket);');
const numpyStart=probe.indexOf('let numpyFixture;');
const numpyEnd=probe.indexOf('const siteJobProgram=');
assert(numpyStart>=0&&numpyEnd>numpyStart);
probe=probe.slice(0,numpyStart)+`let numpyFixture;
export async function runFixedNumpy(bucket){
 const runtime=await runFixedPython(bucket);
 if(runtime.status!=='passed')return runtime;
 const pending=numpyFixture??=(async()=>{
   const wheel=await fetchLegacyAsset(bucket,'numpy_wheel');
   const py=await started;
   try{
    py.unpackArchive(wheel,'zip',{extractDir:'/opt/l1-numpy'});
    const output=py.runPython("import sys; sys.path.insert(0, '/opt/l1-numpy'); import numpy as np; (np.__version__ + ' ' + str(int(np.dot([1,2,3],[1,2,3]))))");
    return {runtime:'site_worker',status:'passed',output,phases:['python_started','numpy_loaded']};
   }catch(e){
    started=undefined;
    if(jobEntrypoint){jobEntrypoint.destroy?.();jobEntrypoint=undefined;}
    throw e;
   }
 })();
 try{return await pending;}catch(e){
  if(numpyFixture===pending)numpyFixture=undefined;
  return {runtime:'site_worker',status:'blocked',stage:'numpy_import_or_execution',diagnostic:String(e?.message??e).slice(0,180)};
 }
}

`+probe.slice(numpyEnd);
probe=exact(probe,'async function runUserSitePython(job){\n const ready=await runFixedNumpy();','async function runUserSitePython(job,bucket){\n const ready=await runFixedNumpy(bucket);');
probe=exact(probe,"stderr:'site_numpy_initialization_failed'","stderr:/^legacy_(stdlib|numpy_wheel)_(missing|unavailable|size_mismatch|hash_mismatch)$/.test(ready.diagnostic??'')?ready.diagnostic:'site_numpy_initialization_failed'");
entry=exact(entry,'mod.runFixedNumpy?.()','mod.runFixedNumpy?.(env.PROBE_LOG)');
entry=exact(entry,'mod.runFixedPython()','mod.runFixedPython(env.PROBE_LOG)');
entry=exact(entry,'m.runUserSitePython(program)','m.runUserSitePython(program,env.PROBE_LOG)');
assert(!loader.includes('cpython-stdlib.bin')&&!probe.includes('numpy-wheel.bin'));
put('cpython-loader.mjs',loader);put('cpython-probe.mjs',probe);put('index.js',entry);
fs.copyFileSync(new URL('./legacy-pins.mjs',import.meta.url),path.join(root,'legacy-pins.mjs'));
fs.rmSync(path.join(root,'cpython-stdlib.bin'));fs.rmSync(path.join(root,'numpy-wheel.bin'));
console.log('Legacy stdlib and NumPy data uses two exact pinned private objects.');
