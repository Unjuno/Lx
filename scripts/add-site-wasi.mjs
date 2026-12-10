import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
const dest='dist/server/wasi', src='fixtures/site-wasi';
fs.mkdirSync(dest,{recursive:true});
fs.cpSync(src+'/shim',dest+'/shim',{recursive:true});
fs.cpSync(src+'/notices',dest+'/notices',{recursive:true});
for(const file of fs.readdirSync(dest))if(/^stdlib-[0-9]+\.mjs$/.test(file)||file==='python314-metered.wasm'||file==='stdlib.bin')fs.unlinkSync(dest+'/'+file);
for(const x of ['site-wasi-runtime.mjs','CPYTHON-LICENSE','SYMPY-LICENSE','pinned-archive.mjs'])fs.copyFileSync(src+'/'+x,dest+'/'+x);
fs.writeFileSync(dest+'/python315-metered.wasm',gunzipSync(fs.readFileSync(src+'/python315-metered.wasm.gz')));
const spec=JSON.parse(fs.readFileSync(src+'/runtime-archive.json','utf8'));
fs.writeFileSync(dest+'/runner.mjs',`import mod from "./python315-metered.wasm";
import {createWasiRunner} from "./site-wasi-runtime.mjs";
import {loadPinnedRuntimeZIP} from "./pinned-archive.mjs";
export const archiveSpec=Object.freeze(${JSON.stringify(spec)});
let cached;
export async function runWasi(code,options,bucket){
 if(!bucket)throw Error('runtime_archive_unavailable');
 cached??=loadPinnedRuntimeZIP(bucket,archiveSpec).then(zip=>createWasiRunner(mod,zip)).catch(()=>{cached=undefined;throw Error('runtime_archive_unavailable');});
 return (await cached)(code,options);
}
`);
console.log(JSON.stringify({library_format:"pinned_private_r2",...spec}));
