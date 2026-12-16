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
 'ranking_ensemble_fixture.py':'26c31aaad981d4970fc9ec2867d65a7b78f654427f676a24085cdb8de64c1aa9',
 'ranking_ensemble_oracle.py':'2c7688014ff5bbda830e3ce424b58ae223d1f534d392824c18db52e0ceb59537',
 'run-ranking-ensemble-reload.py':'0f8d49001d953da9c4c22b4c6e77cee7143cd3e3d0c912d72cd1922de4cc87d0'};
const models={'ensemble-1.txt':'4e844cd19fabf882242a41da68ef791ec999cb1cccbcce591c66464c47a90c26',
'ensemble-4.txt':'63056bbd6473e29abf0322c8f44ce9893b81d0340b0235abd01b78b91c73806b'};
const fitTerminal='1f55bc8c85e9c31562a1c3a3bd36acbc4eb6a5d2565b7ce0bb37bd91a6ea0e3a';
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
assert.ok(['admit','ensemble-reload'].includes(phase));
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
const fixture=pin(resolve(directory,'run-ranking-ensemble-reload.py'),pins['run-ranking-ensemble-reload.py']).toString();
assert.ok(fixture.length<=16384);
const workspaceFiles=Object.keys({...pins,...models}).filter(n=>n!=='run-ranking-ensemble-reload.py').map(name=>{
 const data=pin(resolve(directory,name),pins[name]??models[name]);
 assert.ok(data.length>0&&data.length<=8192);return {name,content:data.toString('ascii')};
});
const descriptor={wasm:wasmSha,ensemble_fixture:pins['ranking_ensemble_fixture.py'],ensemble_entry:pins['run-ranking-ensemble-reload.py'],fit_terminal:fitTerminal,model_1:models['ensemble-1.txt'],model_4:models['ensemble-4.txt'],fuel:100000000,memory:100663296};
if(phase==='admit'){
 assert.equal(launch,undefined);
 console.log(JSON.stringify({phase,instances:0,imports:imports.length,...descriptor}));
}else{
 assert.equal(process.env.LX_RANK_ENSEMBLE_RELOAD_GO,'yes');
 const raw=readFileSync(launch);assert.equal(sha(raw),process.env.LX_RANK_START_PIN);
 const go=JSON.parse(raw);
 assert.match(go.start,/^[0-9a-f]{40}$/); assert.equal(go.phase,'ensemble-reload');assert.equal(go.state,'starting');
 assert.equal(go.loader,loaderPins[0]);
 assert.ok(Number.isSafeInteger(go.expires)&&go.expires>=Math.floor(Date.now()/1000)&&go.expires<=Math.floor(Date.now()/1000)+600);
 for(const [k,v] of Object.entries(descriptor))assert.equal(go[k],v);
 durable(out+'.started.json',go);
 const result=run(fixture,{fuel:descriptor.fuel,workspaceFiles});
 durable(out+'.terminal.json',result);
 assert.equal(result.exit_code,0);assert.equal(result.termination,null);assert.equal(result.stderr,'');
}
