import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {closeSync,existsSync,fsyncSync,openSync,readFileSync,writeFileSync} from 'node:fs';
import {basename,dirname,resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

// Offline LX loader, same sandbox and fuel as the donor; no Sites operation.
const [, , runtime, donor, job, source, journal, mode] = process.argv;
assert.ok(runtime && donor && job && source && journal && ["--inspect","--fresh-guest"].includes(mode));
const h=(b)=>createHash('sha256').update(b).digest('hex');
const pin=(p,sha)=>{const b=readFileSync(p);assert.equal(h(b),sha,basename(p));return b};
const receipt=(n,v)=>{
  const path=resolve(journal,n),fd=openSync(path,'wx',0o600);
  try {writeFileSync(fd,JSON.stringify(v)+'\n');fsyncSync(fd)}
  finally {closeSync(fd)}
  const d=openSync(dirname(path),'r');try {fsyncSync(d)} finally {closeSync(d)}
};
const loader='4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5';
pin(resolve(runtime,'site-wasi-runtime.mjs'),loader);
const shims={
  'shim/dist/debug.js':'a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328',
  'shim/dist/fd.js':'9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c',
  'shim/dist/fs_mem.js':'85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324',
  'shim/dist/fs_opfs.js':'4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869',
  'shim/dist/index.js':'7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605',
  'shim/dist/strace.js':'ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be',
  'shim/dist/wasi.js':'168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa',
  'shim/dist/wasi_defs.js':'0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194',
  'shim/package.json':'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c'
};
for(const [n,d] of Object.entries(shims)) pin(resolve(runtime,n),d);
const old=new WebAssembly.Module(pin(donor,'fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096'));
const preflight=pin(resolve(job,'bipartite-overlay-preflight.json'),'973d2cef72c72d81642e02b63f43c5da70401743ccb3183e7f30980918d503c7');
const link=JSON.parse(preflight.toString('utf8'));
const expectedZip='015998040bc0fa04e259d960812dc31cb192aeaf7fdc8a71985e36038220dabf';
assert.equal(link.status,'bipartite_archive_prepared');
assert.ok(!link.built_or_linked&&!link.guest_executed);
assert.equal(link.memory_max_mib,96);
assert.equal(link.imports,42);
assert.equal(link.fuel_cap,650000000);
assert.equal(link.zip_sha256,expectedZip);
assert.equal(link.wasm_sha256,'4e94f643108ba34ce178f537d92e162ce48127c73aeeed778060d236cffd33d8');
assert.equal(link.previous_zip_sha256,'dc00b9312f15f08785939a96e93e828e9ef24b7b1779159e980c07b8e11377d4');
assert.deepEqual(link.source_git_blobs,{'qutip/partial_transpose.py':'01fd5dfb68394ed2809f41ad490deeaf63f298e4','qutip/entropy.py':'ba301e6f044a489e0bac1252eb4b0443faf07a2e'});
const mod=new WebAssembly.Module(pin(resolve(job,'python315-metered.wasm'),link.wasm_sha256));
const lib=pin(resolve(job,'python315.zip'),expectedZip);
const dec=new TextDecoder('utf-8',{fatal:true});
const modes={open:'dynamics',closed:'dynamics',bell:'bipartite',correlated:'bipartite'};
const adapters={dynamics:pin(resolve(source,'user_model.py'),'f8c144aadd3a7762338e25020fd8f00b79225a3409adc9c7bf0a0fab9352ee9c'),
 bipartite:pin(resolve(source,'bipartite.py'),'04c5e0ba91a0cec5b85d544c7f173e1c01fba02058a9261b279f4aa2b14139fb')};
const profile=pin(resolve(source,'profile.py'),'5a0e407d95324681c57eaf8ae808368aff288dd6a076bade507650130b45136d');
const inputs={open:'429e26fd14227d852bfbb4a17e01330425706b06694037a95c6d5b8506575d68',closed:'7ff5495415fb9c3db2586d0a51924c70d38e10a3297997f945bc4496ac070280',
 bell:'0a7c8e74967b0b8ba2e3c0ea2917229988ba9465ab421fa82549037cc9f179e3',correlated:'faa79b003c6289a54e538a7761aee3c265b012a276c4ed66c53f10d4758a1a45'};
const files=Object.entries(inputs).map(([k,s])=>({name:k==='open'?'model.json':'model-'+k+'.json',content:dec.decode(pin(resolve(source,'model-'+k+'.json'),s))}));
const code=Buffer.from(dec.decode(profile)+'\n_adapters={}\n'+Object.entries(adapters).map(([k,v])=>'_adapters['+JSON.stringify(k)+']={}\nexec('+JSON.stringify(dec.decode(v))+',_adapters['+JSON.stringify(k)+'])').join('\n')+'\n'+files.map((f,i)=>i===0?'dispatch(_adapters)':'dispatch(_adapters,'+JSON.stringify('/work/'+f.name)+')').join('\n')+'\n');
assert.ok(code.length<=16*1024,code.length);
assert.deepEqual(WebAssembly.Module.imports(mod),WebAssembly.Module.imports(old));
assert.deepEqual(WebAssembly.Module.exports(mod),WebAssembly.Module.exports(old));
const {createWasiRunner}=await import(pathToFileURL(resolve(runtime,'site-wasi-runtime.mjs')).href);
const run=createWasiRunner(mod,lib,new Uint8Array(0),Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]));
const id={inputs,modes,code_bytes:code.length,code_sha256:h(code),profile_sha256:h(profile),wasm_sha256:link.wasm_sha256,zip_sha256:expectedZip,fuel_cap:650000000,memory_max_mib:96};
if(mode==='--inspect') console.log(JSON.stringify({...id,guest_executed:false}));
else {
 assert.ok(['guest-attempt.json','guest-terminal.json',...Object.keys(inputs).map(k=>'result-'+k+'.json')].every(n=>!existsSync(resolve(journal,n))));
 receipt('guest-attempt.json',{...id,status:'started',stop_observed:false});
 const t=performance.now(); let out,error=null,verified=false; const exports={};
 try {
  out=run(dec.decode(code),{fuel:id.fuel_cap,workspaceFiles:files});
  assert.equal(out.exit_code,0,(out.stderr||out.stdout).slice(-1600));
  const lines=out.stdout.trimEnd().split('\n');
  assert.equal(lines.length,4);
  for(const [i,k] of Object.keys(inputs).entries()){
   const result=JSON.parse(lines[i]);
   assert.equal(result.model_sha256,inputs[k]);
   assert.equal(result.format,modes[k]==='dynamics'?'lx-qutip-result-v1':'lx-qutip-bipartite-result-v1');
   const file='result-'+k+'.json',line=lines[i]+'\n';
   const fd=openSync(resolve(journal,file),'wx',0o600);
   try{writeFileSync(fd,line);fsyncSync(fd)}finally{closeSync(fd)}
   exports[k]={file,sha256:h(line),bytes:Buffer.byteLength(line)};
  }
  assert.ok(out.fuel_used>0&&out.fuel_used<=id.fuel_cap);
  verified=true;
 }catch(e){error=String(e).slice(0,1800)}
 const end={...id,status:verified?'unified_guest_pass':'blocked',stop_observed:true,guest_calls:1,elapsed_ms:Math.round(performance.now()-t),exit_code:out?.exit_code??null,termination:out?.termination??null,fuel_used:out?.fuel_used??null,stdout_bytes:Buffer.byteLength(out?.stdout??''),stdout_sha256:h(out?.stdout??''),exports,error};
 receipt('guest-terminal.json',end);console.log(JSON.stringify(end));if(!verified)process.exitCode=1;
}
