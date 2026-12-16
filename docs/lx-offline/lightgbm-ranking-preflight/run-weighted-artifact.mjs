import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync,openSync,fsyncSync,closeSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {pathToFileURL} from 'node:url';
const [phase,directory,wasm,stdlib,loader,launch,out]=process.argv.slice(2);
function durable(path,value){
 const fd=openSync(path,'wx',0o600);
 try{writeFileSync(fd,JSON.stringify(value)+'\n');fsyncSync(fd);}finally{closeSync(fd);}
 const parent=openSync(dirname(path),'r');try{fsyncSync(parent);}finally{closeSync(parent);}
}
const sha=x=>createHash('sha256').update(x).digest('hex');
const pin=(p,h)=>{const x=readFileSync(p);assert.equal(sha(x),h,p);return x};
const wasmSha='fa52bd3de11ec783ebf6eee4acc6e35ec591de1e726954588640a19de72796d2';
const pins={"weighted_regression_oracle.py": "14c44a4dd5fbab2e8956efbabbdc58a0549ccd60f55aacee11464ce8d76f649b", "weighted_artifact_fixture.py": "de749fb9cea08db0af6260fe872cbbd977230b0b0d52de6ba37bf297a0199cab", "run-weighted-artifact-fit.py": "437637a0582635af79b0667ff3435514649e8d6c096695429419fc5445647c5d", "run-weighted-artifact-reload.py": "9eff03d004ae935e6e8602e77d50af5cd88ef1dea7e96be6f280567e79bf3e17"};
const loaderPins=['a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83',
'a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328',
'9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c',
'85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324',
'4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869',
'7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605',
'ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be',
'168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa',
'0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194'];
for(const [i,s] of ['site-wasi-runtime.mjs','debug.js','fd.js','fs_mem.js','fs_opfs.js','index.js','strace.js','wasi.js','wasi_defs.js'].entries()) pin(resolve(loader,i?'shim/dist/'+s:s),loaderPins[i]);
assert.ok(['admit-fit','admit-reload','artifact-fit','artifact-reload'].includes(phase));
const reload=phase.endsWith('reload');
const entry=reload?'run-weighted-artifact-reload.py':'run-weighted-artifact-fit.py';
const mode=reload?'artifact-reload':'artifact-fit';
const bytes=pin(wasm,wasmSha);
assert.ok(WebAssembly.validate(bytes));
const m=new WebAssembly.Module(bytes);
const imports=WebAssembly.Module.imports(m), ex=WebAssembly.Module.exports(m);
assert.equal(imports.length,42);
assert.ok(imports.every(v=>v.module==='wasi_snapshot_preview1'&&v.kind==='function'));
assert.deepEqual(ex.map(x=>x.name+':'+x.kind).sort(),['_start:function','__l1_remaining:global','memory:memory'].sort());
const {createWasiRunner}=await import(pathToFileURL(resolve(loader,'site-wasi-runtime.mjs')));
const run=createWasiRunner(m,pin(stdlib,'6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276'),
pin(resolve(directory,'plot.bin'),'4aec2b3be1c0e39e1a045617e04c4cbef204163a2cc73512fe8f3bf7d1079fb8'),
JSON.parse(pin(resolve(directory,'plotpaths.json'),'47ad73eff3ca76e7f736aa3eae79867f39066be5cd1ace40eae76b354d5d679a')));
const fixture=pin(resolve(directory,entry),pins[entry]).toString();
assert.ok(fixture.length<=16384);
const workspaceFiles=Object.keys(pins).filter(n=>!n.startsWith('run-')).map(name=>{
 const data=pin(resolve(directory,name),pins[name]);
 assert.ok(data.length>0&&data.length<=8192);return {name,content:data.toString('ascii')};
});
const model='80e8b8a332b63838d00c69a5c5377d738538e8cb3039fda0e8dc8391c85d6a19';
if(reload){
 const data=pin(resolve(directory,'weighted-model.txt'),model);
 assert.ok(data.length>0&&data.length<=4096);
 workspaceFiles.push({name:'weighted-model.txt',content:data.toString('ascii')});
}
const descriptor={wasm:wasmSha,oracle:pins['weighted_regression_oracle.py'],contract:pins['weighted_artifact_fixture.py'],entry:pins[entry],original_terminal:'6de42ca1862ded37ac54361b5077ab01ca3c3eec48343b8d0f8718ae9b049174',model,fuel:reload?80000000:100000000,memory:100663296};
if(phase.startsWith('admit-')){
 assert.equal(launch,undefined);
 console.log(JSON.stringify({phase,instances:0,imports:imports.length,...descriptor}));
}else{
 assert.equal(process.env.LX_LGBM_WEIGHTED_ARTIFACT_GO,'yes');
 const raw=readFileSync(launch);assert.equal(sha(raw),process.env.LX_RANK_START_PIN);
 const go=JSON.parse(raw);
 assert.match(go.start,/^[0-9a-f]{40}$/); assert.equal(go.phase,mode);assert.equal(go.state,'starting');
 assert.equal(go.loader,loaderPins[0]);
 assert.ok(Number.isSafeInteger(go.expires)&&go.expires>=Math.floor(Date.now()/1000)&&go.expires<=Math.floor(Date.now()/1000)+600);
 for(const [k,v] of Object.entries(descriptor))assert.equal(go[k],v);
 durable(out+'.started.json',go);
 const result=run(fixture,{fuel:descriptor.fuel,workspaceFiles});
 durable(out+'.terminal.json',result);
 assert.equal(result.exit_code,0);assert.equal(result.termination,null);assert.equal(result.stderr,'');
}
