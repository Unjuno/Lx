import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync,openSync,fsyncSync,closeSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {pathToFileURL} from 'node:url';
const [phase,directory,wasm,stdlib,loader,profile,launch,out]=process.argv.slice(2);
function durable(path,value){
 const fd=openSync(path,'wx',0o600);
 try{writeFileSync(fd,JSON.stringify(value)+'\n');fsyncSync(fd);}finally{closeSync(fd);}
 const parent=openSync(dirname(path),'r');try{fsyncSync(parent);}finally{closeSync(parent);}
}
const sha=x=>createHash('sha256').update(x).digest('hex');
const pin=(p,h)=>{const x=readFileSync(p);assert.equal(sha(x),h,p);return x};
const wasmSha='afd877923dbd25e5a692e343a8088d6b662ff853652169f36718caea262f1ddb';
const pins={'run-ranking-user-data.py':'a50e0b152b9e58bd47ae776a5068e279abef27b5cf99926e5014ea9844c8ffc6',
'ranking_table.py':'9ed420dbec3d19136db23553bb225746ca73449f5cdf0f28eb8ab57b26b4ed2a'};
const profiles={pairs:'ff90f86dca30a33ea59a8834ff5e89caeee137813b60bb9927402aaaa0fcd1fe',merged:'79d3aac4cbe342086e6455f4ddb094b70b704f801184741ca09d027080184379'};
assert.ok(Object.hasOwn(profiles,profile));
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
assert.ok(['admit','fit','reload'].includes(phase));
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
const fixture=pin(resolve(directory,'run-ranking-user-data.py'),pins['run-ranking-user-data.py']).toString();
const userTable=pin(resolve(directory,profile+'-table.json'),profiles[profile]);
assert.ok(userTable.length<=8192);
const adapter=pin(resolve(directory,'ranking_table.py'),pins['ranking_table.py']);
assert.ok(adapter.length<=8192 && fixture.length<=16*1024);
const workspaceFiles=[{name:'ranking_table.py',content:adapter.toString()},{name:'ranking-table.json',content:userTable.toString()}];
if(phase==='admit'){assert.equal(launch,undefined);console.log(JSON.stringify({phase,sha256:wasmSha,profile,table_sha256:profiles[profile],imports:imports.length,instances:0,fit_fuel:130000000,reload_fuel:100000000}));}
else {
 assert.equal(process.env.LX_RANK_DATA_GUEST_GO,'yes');
 const src=readFileSync(launch);assert.equal(sha(src),process.env.LX_RANK_START_PIN);
 const go=JSON.parse(src),fuel=phase==='fit'?130000000:100000000;
 assert.match(go.start,/^[0-9a-f]{40}$/);assert.equal(go.state,'starting');assert.ok(Number.isSafeInteger(go.expires)&&go.expires>=Math.floor(Date.now()/1000)&&go.expires<=Math.floor(Date.now()/1000)+600);
 assert.equal(go.phase,phase);assert.equal(go.profile,profile);assert.equal(go.table,profiles[profile]);assert.equal(go.wasm,wasmSha);assert.equal(go.fuel,fuel);
 assert.equal(go.memory,100663296);assert.equal(go.loader,loaderPins[0]);
 const modelPins=go.models??{};
 if(phase==='reload'){
  assert.deepEqual(Object.keys(modelPins).sort(),['rank-model.json','rank-model.txt']);
  for(const name of ['rank-model.txt','rank-model.json']){
   const content=pin(resolve(directory,name),modelPins[name]).toString('ascii');
   assert.ok(content.length>0&&content.length<=8192);
   workspaceFiles.push({name,content});
  }
 }else assert.deepEqual(modelPins,{});
 durable(out+'.started.json',go);
 const result=run('PHASE='+JSON.stringify(phase)+'\n'+fixture,{fuel,workspaceFiles});
 durable(out+'.terminal.json',result);
 assert.equal(result.exit_code,0);assert.equal(result.termination,null);assert.equal(result.stderr,'');
}
