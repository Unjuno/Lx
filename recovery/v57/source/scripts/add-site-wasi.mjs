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
fs.writeFileSync(dest+'/archive-spec.mjs','export const archiveSpec=Object.freeze('+JSON.stringify(spec)+');\n');
fs.writeFileSync(dest+'/runner.mjs',`import mod from "./python315-metered.wasm";
import {createWasiRunner} from "./site-wasi-runtime.mjs";
import {loadPinnedRuntimeZIP} from "./pinned-archive.mjs";
import {archiveSpec} from "./archive-spec.mjs";
export {archiveSpec};
let cached;
async function load(bucket){
 let zip, fonts;
 try { zip=await loadPinnedRuntimeZIP(bucket,archiveSpec.python); }
 catch(e){if(e?.message==='runtime_part_missing'||e?.message==='runtime_part_size_mismatch')throw e;throw Error('runtime_archive_unavailable');}
 try { fonts=await loadPinnedRuntimeZIP(bucket,archiveSpec.fonts); }
 catch { throw Error('runtime_plot_assets_unavailable'); }
 return createWasiRunner(mod,zip,fonts,archiveSpec.paths);
}
export async function runWasi(code,options,bucket){
 if(!bucket)throw Error('runtime_archive_unavailable');
 cached??=load(bucket).catch(e=>{cached=undefined;throw e;});
 return (await cached)(code,options);
}
`);
console.log(JSON.stringify({library_format:"pinned_private_r2_segmented",python:spec.python.compressed_bytes,fonts:spec.fonts.compressed_bytes}));
