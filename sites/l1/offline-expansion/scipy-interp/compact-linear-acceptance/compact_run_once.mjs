// One distinct bounded numerical acceptance on the 32 MiB-fit artifact.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync, existsSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const [, , rt, by, zs, w] = process.argv;
assert.ok(rt && by && zs && w,'usage: run_once.mjs ARCHIVED_WASI COMPACT_DIST SHARED_STDLIB_DIR WORK');
const runtime=resolve(rt), compact=resolve(by), stage=resolve(w);
const sum=x=>createHash('sha256').update(x).digest('hex');
const pin=(path,expected)=>{
  const data=readFileSync(path);
  assert.equal(sum(data),expected,path);
  return data;
};
const loader=resolve(runtime,'site-wasi-runtime.mjs');
const policy='4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5';
pin(loader,policy);
const shim={
  'shim/dist/debug.js':'a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328',
  'shim/dist/fd.js':'9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c',
  'shim/dist/fs_mem.js':'85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324',
  'shim/dist/fs_opfs.js':'4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869',
  'shim/dist/index.js':'7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605',
  'shim/dist/strace.js':'ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be',
  'shim/dist/wasi.js':'168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa',
  'shim/dist/wasi_defs.js':'0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194',
  'shim/package.json':'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c'
};
for(const [f,sha] of Object.entries(shim)) pin(resolve(runtime,f),sha);

const staticSHA='1d98f0715a18b86b3836b425cb9285f429ba2b5651a9cd2e4cd17cadf33cfc9b';
const gate=JSON.parse(pin(resolve(compact,'compact-static.json'),staticSHA));
assert.deepEqual(gate.memory_pages,[640,1536]);
assert.equal(gate.autostart,false);
assert.equal(gate.data_count,false);
assert.deepEqual(gate.validator_blocks_missing_DataCount,{'data.drop':true,'memory.init':true});
assert.equal(gate.all_non_data_sections_exact,true);
assert.equal(gate.original_numerical_receipt.fresh_compact_guest_starts,0);
const compactSHA='d78784c3d9e733141adbd942b012e9ec2073c3191089df4ffe20947b271a8a4a';
assert.equal(gate.after.sha256,compactSHA);
const binary=pin(resolve(compact,'candidate.compact.wasm'),compactSHA);
assert.equal(binary.length,33461406);
assert.equal(binary.length,gate.after.bytes);
assert.ok(binary.length<33554432 && gate.artifact_limit_bytes===33554432);
const zipSHA='5b5769f8f255cb6ee2cf6ac0c07be4dea0220958cbf6ced6bb93acab5dc3e295';
const lib=pin(resolve(zs,'candidate-stdlib.zip'),zipSHA);
const srcSHA='de47546d92ef31467eed6dedc746165cefb7ccb6f5014531b5e5422ddcbb267f';
const src=pin(resolve(stage,'fixture_axis1.py'),srcSHA);
const expectedSHA='de613806cde54654267cdb15b405cb43646ffa6a63abb5d83b021740742b5749';
const expected=pin(resolve(stage,'expected.json'),expectedSHA);
pin(resolve(stage,'oracle_fraction.py'),'8069d9d5ef96da623575917979c3a2b9de497ce34801427525450181b9def16b');
assert.ok(src.length<=16384 && !src.includes(0));
assert.notEqual(srcSHA,'9cc2d650383cbd7c649461195fd8a66c0f008460d7b926e258e115b34a627bad');
const attempt=resolve(stage,'guest-attempt.json'), receipt=resolve(stage,'guest-terminal.json');
assert.ok(!existsSync(attempt)&&!existsSync(receipt),'attempt exists, hold rather than replay');
const mod=new WebAssembly.Module(binary);
const imports=WebAssembly.Module.imports(mod);
assert.equal(imports.length,43);
assert.ok(imports.every(x=>x.module==='wasi_snapshot_preview1'&&x.kind==='function'));
assert.equal(imports.filter(x=>x.name==='fd_renumber').length,1);
assert.deepEqual(WebAssembly.Module.exports(mod).map(x=>[x.name,x.kind]),
                 [['memory','memory'],['_start','function'],['__l1_remaining','global']]);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const noPlot=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const run=createWasiRunner(mod,lib,new Uint8Array(0),noPlot);
const fuel=650000000;
const identity={scope:'offline archived LX WASI compact SciPy 1.18.1 interp1d multilinear series axis1',
                candidate_sha256:compactSHA,candidate_bytes:binary.length,artifact_limit:33554432,
                source_sha256:srcSHA,zip_sha256:zipSHA,static_sha256:staticSHA,loader_sha256:policy,
                expected_sha256:expectedSHA,memory_max_mib:96,fuel_cap:fuel,fd_renumber_denied_errno:76,
                previous_inputs_replayed:0,plotting_tested:false};
writeFileSync(attempt,JSON.stringify({...identity,state:'invocation_pending_or_started'})+'\n',{flag:'wx',mode:0o600});
const t=performance.now();
const out=run(src.toString('utf8'),{fuel});
const verified=out.exit_code===0 && out.termination===null && out.stderr==='' &&
               Buffer.from(out.stdout).equals(expected) &&
               Number.isInteger(out.fuel_used) && out.fuel_used>0 && out.fuel_used<=fuel;
const result={...identity,verified,guest_calls:1,stop_observed:true,elapsed_ms:Math.round(performance.now()-t),
              stdout_bytes:Buffer.byteLength(out.stdout),stdout_sha256:sum(out.stdout),
              stderr_bytes:Buffer.byteLength(out.stderr),...out};
writeFileSync(receipt,JSON.stringify(result)+'\n',{flag:'wx',mode:0o600});
console.log(JSON.stringify(result));
if(!verified)process.exitCode=1;

