import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {registerHooks} from 'node:module';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const root=pathToFileURL(resolve(process.argv[2])+'/').href;
registerHooks({load(url,context,nextLoad){
 if(url.startsWith(root)&&url.endsWith('.wasm'))return {format:'module',shortCircuit:true,source:`
 import fs from 'node:fs';
 export default new WebAssembly.Module(fs.readFileSync(new URL(${JSON.stringify(url)})));`};
 return nextLoad(url,context);
}});
Object.defineProperty(globalThis,'navigator',{value:{userAgent:'Cloudflare-Workers'},configurable:true});
const {runFixedPython,runFixedNumpy,runUserSitePython}=await import(new URL('cpython-probe.mjs',root));
const data=new Map();
for(const [tag,key] of [
 ['cpython-stdlib','2bd3394a145bfbbe5bbc9d9d6ab9136abbb986c6fef6c142b3a2962227aa5c28'],
 ['numpy-wheel','a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf']
]){
 data.set('research-runner/legacy-archive/v1/'+key,readFileSync(resolve(process.argv[3],tag+'.bin')));
}
const make=(b)=>({size:b.byteLength,body:new Response(b).body});
const bucket={async get(key){const x=data.get(key);return x?make(x):null;}};
const miss=await runFixedPython({async get(){return null}});
assert.equal(miss.diagnostic,'legacy_stdlib_missing');
const result=await runFixedPython(bucket);
assert.match(result.output??'',/^cpython 3\.14\.[0-9]+ 45$/, JSON.stringify(result));
const corrupt=await runFixedNumpy({async get(key){const x=Buffer.from(data.get(key));x[31]^=1;return make(x);}});
assert.equal(corrupt.diagnostic,'legacy_numpy_wheel_hash_mismatch');
const np=await runFixedNumpy(bucket);
assert.match(np.output??'',/ 14$/,JSON.stringify(np));
const job=await runUserSitePython({code:"print(np.dot(values,values))",inputs:{values:[1,2,3]}},bucket);
assert.equal(job.exit_code,0,JSON.stringify(job));
assert.match(job.stdout,/^14(?:\.0)?\n$/);
console.log(JSON.stringify({miss:miss.diagnostic,python:result.output,badWheel:corrupt.diagnostic,numpy:np.output,legacyJob:job.stdout}));

// The compatibility harness does not preserve the emulated Worker timers.
process.exit(0);
