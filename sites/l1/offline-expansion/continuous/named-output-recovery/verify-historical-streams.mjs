// Actual historical pinned archive streams, with no WASI module import/guest or Sites.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {createReadStream,readFileSync,lstatSync,existsSync} from 'node:fs';
import {Readable} from 'node:stream';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
globalThis.fetch=()=>{throw Error('network unavailable in the offline streaming preflight');};
const [root,sourceGzip,tail,fonts]=process.argv.slice(2).map(x=>resolve(x));
const sha=b=>createHash('sha256').update(b).digest('hex');
const physical=f=>assert.ok(lstatSync(f).isFile(),'non-symlink local file required: '+f);
physical(join(root,'dist/server/index.js'));
assert.equal(sha(readFileSync(join(root,'dist/server/index.js'))),'b6803a9ed5bffa2cd0e8b507f900bceb4bb444ab665d8ac5891735baeea2ffd8');
const load=x=>import(pathToFileURL(join(root,x)).href);
const {archiveSpec:archive}=await load('dist/server/wasi/archive-spec.mjs');
const {loadPinnedRuntimeZIP}=await load('dist/server/wasi/pinned-archive.mjs');
const {l1RunnerCapabilities}=await load('runner-diagnostics.mjs');
const {researchTools}=await load('research-runner.mjs');
const cap=l1RunnerCapabilities(archive);
assert.equal(cap.default.network,false);
assert.equal(cap.default.host_shell,false);
assert.equal(cap.automatic_external_execution,false);
assert.equal(cap.named_outputs.read_tool,'runner_output_read');
assert.equal(cap.named_outputs.read_range_bytes,8192);
assert.equal(cap.named_outputs.max_total_bytes,1048576);
assert.equal(researchTools.find(x=>x.name==='runner_output_read').annotations.readOnlyHint,true);
assert.equal(researchTools.find(x=>x.name==='runner_request_receipt').annotations.readOnlyHint,true);
assert.ok(researchTools.every(x=>!/^runner_(next|claim|finish)_python$/.test(x.name)));
const [h,t]=archive.python.suffix_overlay.parts;
assert.deepEqual(h,{bytes:16777216,sha256:'51a745caef1682c7ee89823011d74068f722387369170a498a6a4d29a8dad68c'});
assert.deepEqual(t,{bytes:15943199,sha256:'c2acc384990c4fe46486acd2a58cbadfcf05c1c78456d851f16f287a4f8ad77e'});
assert.equal(archive.python.zip_sha256,'7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3');
assert.equal(archive.fonts.compressed_sha256,'6a1ea438ca01ac19595bcd6452daa034eb68d487dc27143c3b275f6dcf9c14f8');
const pinned=[{...h,file:sourceGzip,end:h.bytes-1},{...t,file:tail}];
assert.equal(lstatSync(sourceGzip).size,32720865);
assert.equal(lstatSync(tail).size,t.bytes);
class DigestStream extends WritableStream{
 constructor(name){assert.equal(name,'SHA-256');const h=createHash('sha256');let done,fail;
 const digest=new Promise((r,j)=>{done=r;fail=j;});
 super({write(chunk){h.update(chunk);},close(){done(h.digest());},abort(e){fail(e);}});
 this.digest=digest;}
}
async function measure(path,end){
 physical(path);const hash=createHash('sha256');let n=0;
 for await(const chunk of createReadStream(path,{...(end!==undefined?{end}:{}),highWaterMark:65536})){n+=chunk.length; hash.update(chunk);}
 return {sha:hash.digest('hex'),bytes:n};
}
assert.deepEqual(await measure(sourceGzip),{bytes:32720865,sha:'4b752497c8f6c7a2cb74791a9907d722a6f1a3c9cb6f38c996893653cd04405e'});
for(const part of pinned)assert.deepEqual(await measure(part.file,part.end),{bytes:part.bytes,sha:part.sha256});
const FONT=archive.fonts.compressed_sha256, exactFontsPresent=existsSync(fonts);
if(exactFontsPresent){
 assert.deepEqual(await measure(fonts),{bytes:archive.fonts.compressed_bytes,sha:FONT});
 pinned.push({file:fonts,bytes:archive.fonts.compressed_bytes,sha256:FONT});
}
const records=new Map(pinned.map(x=>[x.sha256,x]));
const prefix='research-runner/runtime-archive/v1/';
const opened=[];
const bucket=(omit=null,wrongLength=null)=>({async get(key){
 assert.ok(key.startsWith(prefix),'unexpected storage namespace');
 const id=key.slice(prefix.length);opened.push(id);
 if(id===omit||!records.has(id))return null;
 const asset=records.get(id);return {size:asset.bytes+(id===wrongLength?-1:0),
   body:Readable.toWeb(createReadStream(asset.file,{...(asset.end!==undefined?{end:asset.end}:{}),highWaterMark:65536}))};
}});
const zip=await loadPinnedRuntimeZIP(bucket(),archive.python,DigestStream);
assert.equal(zip.length,33388683);assert.equal(sha(zip),archive.python.zip_sha256);
await assert.rejects(loadPinnedRuntimeZIP(bucket(t.sha256),archive.python,DigestStream),/runtime_part_missing/);
await assert.rejects(loadPinnedRuntimeZIP(bucket(FONT),archive.fonts,DigestStream),/runtime_part_missing/);
let fontResult;
if(exactFontsPresent){
 const decoded=await loadPinnedRuntimeZIP(bucket(),archive.fonts,DigestStream);
 assert.equal(decoded.length,9647776);assert.equal(sha(decoded),archive.fonts.zip_sha256);
 await assert.rejects(loadPinnedRuntimeZIP(bucket(null,FONT),archive.fonts,DigestStream),/runtime_part_size_mismatch/);
 let cursor=0;
 for(const [start,size] of Object.values(archive.paths)){assert.equal(start,cursor);cursor+=size;}
 assert.equal(cursor,decoded.length);
 fontResult={status:'exact_asset_stream_pass',bytes:decoded.length,decoded_sha256:sha(decoded),paths:Object.keys(archive.paths).length};
}else{
 await assert.rejects(loadPinnedRuntimeZIP(bucket(),archive.fonts,DigestStream),/runtime_part_missing/);
 fontResult={status:'missing_exact_asset',missing_sha256:FONT,worker_error:'runtime_plot_assets_unavailable'};
 const runner=readFileSync(join(root,'dist/server/wasi/runner.mjs'),'utf8');
 assert.ok(runner.includes("throw Error('runtime_plot_assets_unavailable')"));
}
console.log(JSON.stringify({scope:'historical_final_named_streamed_asset_preflight_offline',build:'321c07b20d863b7ec01777e2d6ff5f96a50f9dbea2e9ade90b1ea113d333aa9f',
 status:exactFontsPresent?'PASS_STATIC_AND_STREAMS_NO_GUEST':'EXPECTED_FAIL_CLOSED_MISSING_EXACT_FONTS',
 named_output_capability:cap.named_outputs,python:{bytes:zip.length,sha256:sha(zip)},fonts:fontResult,
 negative_controls:{missing_python_tail:'runtime_part_missing',missing_font:'runtime_part_missing',incorrect_font_length:exactFontsPresent?'runtime_part_size_mismatch':'not_run_missing_asset'},
 guest_starts:0,live_site_verified:false}));
