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
const wasmSha='afd877923dbd25e5a692e343a8088d6b662ff853652169f36718caea262f1ddb';
const pins={
 'ranking_table.py':'9ed420dbec3d19136db23553bb225746ca73449f5cdf0f28eb8ab57b26b4ed2a',
 'ranking_inference.py':'40132ff9006ebad99cc8b23f465d88682a05863acc13dbf3969ad14c7406a1f6',
 'run-ranking-inference.py':'da2fda857b3724f5cddeece1965cd55bd8f9a8a687201c8929be35f1e93721f9',
 'unlabeled.json':'f683c58b001636f2d9ae204d79eb21071da39c7a0efaf1bd80268891d53243da',
 'rank-model.txt':'84514214135089d3c2083b2e5b03670c482795ecced1bff8441ccfa17f0d4031',
 'rank-model.json':'760df254b8d3f174719aca1a77c66c61cb610fb84999cde517e4dfbb15cd575a'};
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
assert.ok(['admit','infer'].includes(phase));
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
const fixture=pin(resolve(directory,'run-ranking-inference.py'),pins['run-ranking-inference.py']).toString();
assert.ok(fixture.length<=16384);
const workspaceFiles=Object.keys(pins).filter(n=>n!=='run-ranking-inference.py').map(name=>{
 const data=pin(resolve(directory,name),pins[name]);
 assert.ok(data.length>0&&data.length<=8192);
 const content=data.toString('utf8');assert.ok(Buffer.from(content,'utf8').equals(data));
 return {name,content};
});
const manifest=JSON.parse(workspaceFiles.find(x=>x.name==='rank-model.json').content);
assert.equal(manifest.model_sha256,pins['rank-model.txt']);
assert.notEqual(manifest.source_table_sha256,pins['unlabeled.json']);
const descriptor={wasm:wasmSha,input:pins['unlabeled.json'],model:pins['rank-model.txt'],manifest:pins['rank-model.json'],fuel:100000000,memory:100663296};
if(phase==='admit'){
 assert.equal(launch,undefined);
 console.log(JSON.stringify({phase,instances:0,imports:imports.length,training_allowed:false,...descriptor}));
}else{
 assert.equal(process.env.LX_RANK_INFERENCE_GO,'yes');
 const raw=readFileSync(launch);assert.equal(sha(raw),process.env.LX_RANK_START_PIN);
 const go=JSON.parse(raw);
 assert.match(go.start,/^[0-9a-f]{40}$/);
 assert.equal(go.phase,'infer');assert.equal(go.state,'starting');
 assert.equal(go.loader,loaderPins[0]);
 assert.ok(Number.isSafeInteger(go.expires)&&go.expires>=Math.floor(Date.now()/1000)&&go.expires<=Math.floor(Date.now()/1000)+600);
 for(const [k,v] of Object.entries(descriptor)) assert.equal(go[k],v);
 durable(out+'.started.json',go);
 const result=run('VERIFIED_MANIFEST_SHA='+JSON.stringify(descriptor.manifest)+'\n'+fixture,{fuel:descriptor.fuel,workspaceFiles});
 durable(out+'.terminal.json',result);
 assert.equal(result.exit_code,0);assert.equal(result.termination,null);assert.equal(result.stderr,'');
}
