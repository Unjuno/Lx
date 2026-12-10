import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
const dest='dist/server/wasi', src='fixtures/site-wasi';
fs.mkdirSync(dest,{recursive:true});
fs.cpSync(src+'/shim',dest+'/shim',{recursive:true});
fs.cpSync(src+"/notices",dest+"/notices",{recursive:true});
for(const file of fs.readdirSync(dest))if(/^stdlib-[0-9]+\.mjs$/.test(file)||file==="python314-metered.wasm")fs.unlinkSync(dest+"/"+file);
for (const x of ['site-wasi-runtime.mjs','python315-metered.wasm','CPYTHON-LICENSE','SYMPY-LICENSE']) fs.copyFileSync(src+'/'+x,dest+'/'+x);
const packed=fs.readFileSync(src+'/research-integrated.zip.gz');
const uncompressed=gunzipSync(packed);
fs.writeFileSync(dest+'/stdlib.bin',packed);
const srcText='import packedBytes from "./stdlib.bin";\n'+
 'import mod from "./python315-metered.wasm";\nimport {createWasiRunner} from "./site-wasi-runtime.mjs";\n'+
 'let cached;\nasync function initialize(){\n'+
 'const packed=new Uint8Array(packedBytes);\n'+
 'if(packed.byteLength!=='+packed.length+')throw Error("site_wasi_packed_length");\n'+
 'const zip=new Uint8Array('+uncompressed.length+');let offset=0;\n'+
 'const reader=new Response(packed).body.pipeThrough(new DecompressionStream("gzip")).getReader();\n'+
 'try { for(;;){const {done,value}=await reader.read();if(done)break;if(offset+value.length>zip.length){await reader.cancel();throw Error("site_wasi_zip_overflow");}zip.set(value,offset);offset+=value.length;} } finally{reader.releaseLock();}\n'+
 'if(offset!==zip.length)throw Error("site_wasi_zip_length");\n'+
 'return createWasiRunner(mod,zip);}\n'+
 'export async function runWasi(code,options){cached??=initialize().catch(error=>{cached=undefined;throw error;});return (await cached)(code,options);}\n';
fs.writeFileSync(dest+'/runner.mjs',srcText);
console.log(JSON.stringify({wasi_zip_bytes:uncompressed.length,gzip_bytes:packed.length,library_format:"binary_data_module"}));
