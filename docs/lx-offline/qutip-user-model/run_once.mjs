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
const link=JSON.parse(readFileSync(resolve(job,'mesolve-overlay-preflight.json')));
assert.ok(!link.built_or_linked&&!link.guest_executed);
assert.equal(link.status,'mesolve_archive_prepared');
assert.equal(link.memory_max_mib,96);
assert.equal(link.imports,42);
assert.equal(link.fuel_cap,650000000);
assert.equal(link.previous_legacy_terminal,'3aca5270d14898976768c606cbfeccc8f1a9f9bd8ed413069ae5178d508bf27e');
assert.equal(link.previous_driven_terminal,'5396e5b7f15139972131a2c37ce39448fb59c8f85e46786e75b7cc44c815e163');
assert.equal(link.source_git_blob,'ad24b095e6f7139b026a4d7c7df8bb42d7dc5a14');
const mod=new WebAssembly.Module(pin(resolve(job,'python315-metered.wasm'),'4e94f643108ba34ce178f537d92e162ce48127c73aeeed778060d236cffd33d8'));
const lib=pin(resolve(job,'python315.zip'),link.zip_sha256);
assert.equal(link.zip_sha256,'dc00b9312f15f08785939a96e93e828e9ef24b7b1779159e980c07b8e11377d4');
const dec=new TextDecoder('utf-8',{fatal:true});
const adapter=pin(resolve(source,'user_model.py'),'f8c144aadd3a7762338e25020fd8f00b79225a3409adc9c7bf0a0fab9352ee9c');
const inputs={open:'429e26fd14227d852bfbb4a17e01330425706b06694037a95c6d5b8506575d68',
              closed:'7ff5495415fb9c3db2586d0a51924c70d38e10a3297997f945bc4496ac070280'};
const workspaceFiles=Object.entries(inputs).map(([suffix,sha])=>{
  const name='model-'+suffix+'.json',bytes=pin(resolve(source,name),sha);
  return {name,content:dec.decode(bytes)};
});
const code=Buffer.concat([adapter,Buffer.from("\nentry('/work/model-open.json')\nentry('/work/model-closed.json')\n")]);
const exportFile=(n,line)=>{
  const path=resolve(journal,n),fd=openSync(path,'wx',0o600);
  try {writeFileSync(fd,line);fsyncSync(fd)}
  finally {closeSync(fd)}
  const d=openSync(dirname(path),'r');try {fsyncSync(d)} finally {closeSync(d)}
};


assert.deepEqual(WebAssembly.Module.imports(mod),WebAssembly.Module.imports(old));
assert.deepEqual(WebAssembly.Module.exports(mod),WebAssembly.Module.exports(old));
const {createWasiRunner}=await import(pathToFileURL(resolve(runtime,'site-wasi-runtime.mjs')).href);
const noPlot=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const run=createWasiRunner(mod,lib,new Uint8Array(0),noPlot);
const id={wasm_sha256:link.wasm_sha256,zip_sha256:link.zip_sha256,loader_sha256:loader,
          adapter_sha256:h(adapter),code_sha256:h(code),inputs,fuel_cap:650000000};
assert.ok(code.length<=16*1024);
if(mode==='--inspect'){
  console.log(JSON.stringify({...id,status:'admitted_only',guest_executed:false,
    input_mount:'existing read-only workspace files',memory_max_mib:96, output_limit:4000}));
}else{
  assert.ok(['guest-attempt.json','guest-terminal.json','result-open.json','result-closed.json']
    .every(n=>!existsSync(resolve(journal,n))),'never replay started or terminal work');
  receipt('guest-attempt.json',{...id,status:'started',stop_observed:false});
  const start=performance.now();
  let out,error=null,verified=false;
  const exports={};
  try {
    out=run(dec.decode(code),{fuel:id.fuel_cap,workspaceFiles});
    assert.equal(out.exit_code,0,out.stderr||out.termination);
    assert.equal(out.termination,null);
    const lines=out.stdout.split('\n');
    assert.equal(lines.length,3,'incomplete or truncated result lines');
    assert.equal(lines[2],'');
    assert.ok(out.fuel_used>0&&out.fuel_used<=id.fuel_cap);
    const targets={
      open:{solver:'mesolve',n:2,names:['ground','excited','coherence_x','coherence_y']},
      closed:{solver:'sesolve',n:3,names:['first','second','third','signed_overlap']}
    };
    const results={};
    // Gate the entire pair before either export is written.
    for(const [i,name] of Object.keys(inputs).entries()) {
      const line=lines[i],g=JSON.parse(line),w=targets[name];
      assert.equal(g.format,'lx-qutip-result-v1');
      assert.equal(g.library,'QuTiP 5.2.0');
      assert.equal(g.backend,'scipy zvode adams');
      assert.equal(g.model_sha256,inputs[name]);
      assert.equal(g.solver,w.solver);
      assert.equal(g.dimension,w.n);
      assert.equal(g.times.length,5);
      assert.deepEqual(Object.keys(g.observables),w.names);
      assert.deepEqual(g.density.map(([i])=>i),[0,2,4]);
      assert.ok(Object.values(g.observables).every(x=>Array.isArray(x)&&x.length===5&&x.every(Number.isFinite)));
      assert.ok(g.density.every(([,m])=>m.length===w.n&&m.every(r=>r.length===w.n&&
        r.every(c=>c.length===2&&c.every(Number.isFinite)))));
      const {trace_error:t,hermiticity_error:e,min_eigenvalue:v}=g.checks;
      assert.ok([t,e,v].every(Number.isFinite)&&t>=0&&t<=2e-8&&e>=0&&e<=2e-8&&v>=-2e-8);
      results[name]=line+'\n';
    }
    for(const [name,line] of Object.entries(results)) {
      const file='result-'+name+'.json';
      exportFile(file,line);
      exports[name]={file,bytes:Buffer.byteLength(line),sha256:h(line)};
    }
    verified=true;
  } catch(e) {error=String(e).slice(0,900)}
  const final={...id,status:verified?'data_model_wasi_pass':'blocked',stop_observed:true,
      guest_calls:1,elapsed_ms:Math.round(performance.now()-start),memory_max_mib:96,
      exit_code:out?.exit_code??null,termination:out?.termination??null,fuel_used:out?.fuel_used??null,
      stdout_bytes:Buffer.byteLength(out?.stdout??''),stdout_sha256:h(out?.stdout??''),
      stderr:out?.stderr??'',exports,error};
  receipt('guest-terminal.json',final);
  console.log(JSON.stringify(final));
  if(!verified) process.exitCode=1;
}

