import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,statSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {performance} from 'node:perf_hooks';
const [runtimeArg,wasmArg,zipArg,receiptArg]=process.argv.slice(2);
assert(runtimeArg&&wasmArg&&zipArg&&receiptArg&&process.argv.length===6,
 'usage: node verify.mjs ARCHIVED_RUNTIME CANDIDATE_WASM CANDIDATE_PYTHON_ZIP RECEIPT_PREFIX');
const runtime=resolve(runtimeArg);
const hash=x=>createHash('sha256').update(x).digest('hex');
const loader=resolve(runtime,'site-wasi-runtime.mjs');
assert.equal(hash(readFileSync(loader)),'a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83');
const shim = {
  'shim/dist/debug.js': 'a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328',
  'shim/dist/fd.js': '9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c',
  'shim/dist/fs_mem.js': '85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324',
  'shim/dist/fs_opfs.js': '4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869',
  'shim/dist/index.js': '7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605',
  'shim/dist/strace.js': 'ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be',
  'shim/dist/wasi.js': '168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa',
  'shim/dist/wasi_defs.js': '0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194',
  'shim/package.json': '4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c',
};
for (const [name, want] of Object.entries(shim))
  assert.equal(hash(readFileSync(resolve(runtime, name))), want, name);

assert.equal(statSync(wasmArg).size,60_851_028);
assert.equal(statSync(zipArg).size,18_577_324);
const wasm=readFileSync(wasmArg), stdlib=readFileSync(zipArg);
const source=readFileSync(new URL('./smoke.py',import.meta.url),'utf8');
assert.equal(hash(wasm),'d175dfc58a1d8bd594d89c0ca06baa54c30502fef005547234953f115b98d003');
assert.equal(hash(stdlib),'b4cb0875ee81b9d10a10eadd995f8ac07b613f2fa79b7a65f2882d80eb57f7ba');
assert.equal(hash(source),'80b2ad6ff9b5351ce18fba13a0d5351e93c8402faac928d3a45eb6bf344c8f77');
assert(Buffer.byteLength(source)<16*1024);
globalThis.fetch=()=>{throw Error('archived offline verification');};
const noPlot=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const compiled=new WebAssembly.Module(wasm);
assert.equal(WebAssembly.Module.imports(compiled).length,43);
const run=createWasiRunner(compiled,stdlib,new Uint8Array(0),noPlot);
const fuel=650_000_000;
const proof={scope:'bounded_local_wasi_only_146',
 new_apis:['scipy.stats.sem','scipy.stats.t.interval','scipy.optimize.milp'],
 prior_baseline_regressions_retested:false,ambient_filesystem_open:false,network_access:false,
 wasm_sha256:hash(wasm),stdlib_sha256:hash(stdlib),source_sha256:hash(source),loader_sha256:hash(readFileSync(loader)),
 memory_cap_bytes:100_663_296,stdout_cap_bytes:4000,stderr_cap_bytes:2000,fuel_cap:fuel,
 node_version:process.version,start_utc:new Date().toISOString()};
writeFileSync(resolve(receiptArg+'.started.json'),JSON.stringify(proof)+'\n',{flag:'wx'});
const began=performance.now();
let result, wrapperError;
try {result=run(source,{fuel});} catch(e) {wrapperError={name:e.name,message:e.message};}
const cases=[];
if(result)for(const line of result.stdout.split('\n').filter(Boolean)){
 try{cases.push(JSON.parse(line));}catch{cases.push({status:'truncated_or_non_json',text:line});}
}
const receipt={...proof,
 finished_utc:new Date().toISOString(),wall_ms:Math.round(performance.now()-began),
 ...(result?{...result,stdout_bytes:Buffer.byteLength(result.stdout),stderr_bytes:Buffer.byteLength(result.stderr),
  stdout_sha256:hash(result.stdout),stderr_sha256:hash(result.stderr),cases}:{wrapper_error:wrapperError}),
 result_status:result?.exit_code===0&&result?.termination===null&&result?.stderr===''&&cases.length===2&&
  cases.every(c=>c.status==='pass')?'pass':'blocked'};
writeFileSync(resolve(receiptArg+'.terminal.json'),JSON.stringify(receipt,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(receipt));
if(receipt.result_status!=='pass')process.exitCode=1;
