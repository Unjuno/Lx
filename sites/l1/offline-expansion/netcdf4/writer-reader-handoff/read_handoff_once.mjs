// Genuine fixed NetCDF4 writer output -> prior real Pyfive reader pair; one local downstream run.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {existsSync, lstatSync, readFileSync, readdirSync, writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const [, , archive, folder] = process.argv;
assert.ok(archive&&folder);
const root=resolve(archive),out=resolve(folder);
const at=f=>resolve(out,f);
const sha=b=>createHash('sha256').update(b).digest('hex');
const pin=(p,h)=>{
  assert.ok(lstatSync(p).isFile(),'must be regular file '+p);
  const bytes=readFileSync(p); assert.equal(sha(bytes),h,p); return bytes;
};
const writerSHA='6a85047495da2aff70902b4b8e9ea93ee073a5ff6dbdc331f61117406b50f424';
const writerReceipt='836f5f0639a041d58d7b9a69f0b25d17b868ec36fe0e95df7a8f76d373fa5e36';
const writer=JSON.parse(pin(at('writer-archived-wasi.json'),writerReceipt));
const writerWasm='03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652';
const writerZip='b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1';
assert.equal(writer.runtime_sha256,writerWasm);
assert.equal(writer.stdlib_sha256,writerZip);
assert.equal(writer.exit_code,0);
assert.equal(writer.guest_starts,1);
assert.deepEqual(writer.legacy,{filename:'legacy-array.nc',bytes:8819,sha256:writerSHA});
const payload=pin(at('legacy-array.nc'),writerSHA);
assert.equal(payload.length,8819);
const reference=JSON.parse(pin(at('writer-independent-reference.json'),'6bc89e43f60fa2ec69bcecdc34fb59b06780b65103bee08666114a2761629c69'));
assert.equal(reference.sha256,writerSHA);
assert.equal(reference.bytes,8819);
const archivedSHA='26bfe4a46102a266ebb29800950bfaf8ad31cacacc3702a0a9dc0c4eb281786e';
const historic=JSON.parse(pin(at('old-reader-wasi-acceptance.json'),archivedSHA));
const readerWasm='ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f';
const readerZip='ddc2d57a498082cea15ac3ae46e1954889d18bc367d0cf18024e011cb28bd3ba';
assert.equal(historic.wasm_sha256,readerWasm);
assert.equal(historic.stdlib_sha256,readerZip);
assert.equal(historic.exit_code,0);
assert.ok(historic.input_fixture_hashes.every(([,h])=>h!==writerSHA),'historical reader already saw this exact input');
const wasm=pin(resolve(root,'l1-numpy-metered.wasm'),readerWasm);
const zip=pin(at('test-netcdf-stdlib.zip'),readerZip);
const oldSrcSha='872843b07c9079f14c9c3624f05c096a4aca47388ede8bf71900f2b9c830bbbf';
const original=pin(at('wasi_netcdf4_grid.py'),oldSrcSha);
const overlay=pin(at('one_writer_overlay.py'),'abb1f0662cbd458c23fbb56503c25ee46bc3d6fd9136eb6fdbcab71f27d90ee1');
assert.equal(historic.source_sha256,oldSrcSha);
const code=Buffer.concat([original,overlay]);
assert.ok(code.length<16384 && !code.includes(0));
const policy='e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3';
const shim=resolve(root,'shim-candidate','runtime.mjs');
pin(shim,policy);
pin(resolve(root,'shim-candidate/shim/package.json'),'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c');
const shims=resolve(root,'shim-candidate/shim/dist');
const entries=readdirSync(shims,{withFileTypes:true});
assert.ok(entries.length===9 && entries.every(e=>e.isFile()));
const inventory=entries.map(e=>e.name).sort().map(n=>[n,sha(readFileSync(resolve(shims,n)))]);
assert.equal(sha(JSON.stringify(inventory)),'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
const base64=payload.toString('base64');
const files=[{name:'writer-0.b64',content:base64.slice(0,7000)},{name:'writer-1.b64',content:base64.slice(7000)}];
assert.deepEqual(files.map(x=>x.content.length),[7000,4760]);
assert.deepEqual(Buffer.from(files.map(x=>x.content).join(''),'base64'),payload);
const expect={
  dims:reference.dimensions,shape:reference.shape,data:[0,4,8].map(i=>reference.values.slice(i,i+4)),
  sum:reference.sum,zlib:reference.deflate,shuffle:reference.shuffle,level:reference.deflate_level,
  chunk:{compressed_bytes:reference.compressed_chunk_bytes,filter_mask:reference.filter_mask,expanded_bytes:48},
  format:'NETCDF4/HDF5',variable:reference.variable,dtype:reference.dtype,input_bytes:reference.bytes,
  input_sha256:reference.sha256,compressed_chunk_offset:8760,
  compressed_chunk_sha256:reference.compressed_chunk_sha256,
  original_gate_rejected:true,mutated_bytes_rejected:true
};
function stable(x){
  if(Array.isArray(x))return '['+x.map(stable).join(',')+']';
  if(typeof x==='object'&&x!==null)return '{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+stable(x[k])).join(',')+'}';
  return JSON.stringify(x);
}
const expected=stable(expect)+'\n';
const attempt=at('reader-attempt.json'),terminal=at('reader-terminal.json');
assert.ok(!existsSync(attempt)&&!existsSync(terminal),'already attempted; do not rerun');
const mod=new WebAssembly.Module(wasm);
assert.ok(WebAssembly.Module.exports(mod).some(x=>x.name==='__l1_remaining'&&x.kind==='global'));
globalThis.fetch=()=>{throw Error('offline canary: networking denied');};
const {createWasiRunner}=await import(pathToFileURL(shim).href);
const run=createWasiRunner(mod,zip);
const fuel=650000000;
const identity={
 scope:'archived LX NetCDF4 writer -> distinct Pyfive v0.4.0 reader offline handoff',
 writer:{wasm_sha256:writerWasm,zip_sha256:writerZip,pinned_receipt_sha256:writerReceipt,
         previously_recorded_fuel:writer.fuel_used,fresh_guest_calls:0},
 reader:{wasm_sha256:readerWasm,zip_sha256:readerZip,pinned_prior_receipt_sha256:archivedSHA,
         pyfive_commit:'f693c130712371094f5bf92ec62bc9363f2c074c',previous_source_sha256:oldSrcSha,
         qualified_source_sha256:sha(code),archived_policy_sha256:policy,fuel_cap:fuel,memory_max_mib:96},
 transfer:{file_sha256:writerSHA,file_bytes:payload.length,encoding:'lossless base64 framing; input remains genuine NetCDF4',
           read_only_chunk_lengths:files.map(x=>x.content.length),max_archived_items:6,
           per_text_item_bytes:8192,total_workspace_text_bytes:49152,hosted:false},
 expected_stdout_sha256:sha(expected)
};
writeFileSync(attempt,JSON.stringify({...identity,state:'reader_pending_or_started'})+'\n',{flag:'wx',mode:0o600});
const started=performance.now();
const result=run(code.toString('utf8'),{fuel,workspaceFiles:files});
const verified=result.exit_code===0 && result.termination===null && result.stderr==='' &&
               result.stdout===expected && result.fuel_used>0 && result.fuel_used<=fuel;
const receipt={...identity,verified,reader_guest_calls:1,stop_observed:true,elapsed_ms:Math.round(performance.now()-started),
               stdout_bytes:Buffer.byteLength(result.stdout),stdout_sha256:sha(result.stdout),stderr_bytes:Buffer.byteLength(result.stderr),
               compression_metadata:verified?JSON.parse(result.stdout):null,...result};
writeFileSync(terminal,JSON.stringify(receipt)+'\n',{flag:'wx',mode:0o600});
console.log(JSON.stringify(receipt));
if(!verified) process.exitCode=1;

