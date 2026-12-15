import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtempSync, rmSync, writeFileSync, symlinkSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import test from 'node:test';
import {inspectProfile, verifyArtifact, verifyOfflineProfile} from './verify-profile.mjs';

const sha=b=>createHash('sha256').update(b).digest('hex');
const known=[
 ['sklearn-kmeans-4point-fit-predict','K'], ['scipy-highs-legacy-lp','S'],
 ['scipy-duccfft-fixed-suite','S'], ['scipy-highs-status-suite','S'],
 ['scipy-ckdtree-3d-topk','T'], ['scipy-combined-lp-fft-ckdtree','T'],
 ['scipy-interp1d-linear','I'],
];

test('only exact known fixed workload IDs resolve to the checked pairs',()=>{
 for(const [id,pair] of known){
  const r=inspectProfile(id);
  assert.equal(r.profile.id,pair);
  assert.equal(r.workload.id,id);
  assert.match(r.workload.receipt_sha256,/^[0-9a-f]{64}$/);
  assert.match(r.workload.source_sha256,/^[0-9a-f]{64}$/);
  assert.equal(r.scope,'offline_known_fixture_only');
  assert.ok(Object.isFrozen(r.profile));
 }
});
test('common engine does not make S and T archives exchangeable',()=>{
 const s=inspectProfile(known[1][0]).profile.artifacts;
 const t=inspectProfile(known[5][0]).profile.artifacts;
 assert.equal(s.wasm.sha256,t.wasm.sha256);
 assert.notEqual(s.python_zip.sha256,t.python_zip.sha256);
 assert.notEqual(s.python_zip.bytes,t.python_zip.bytes);
 assert.equal(inspectProfile(known[5][0]).workload.one_guest_combined,true);
 assert.equal(inspectProfile(known[2][0]).workload.one_guest_combined,false);
});
test('known failures, names, subsets, prototype and coercions do not select a profile',()=>{
 for(const id of ['sklearn-kmeans-original-v59','milp','scipy.stats','highspy','numpy',
  'scipy-interp1d-cubic','scipy-ckdtree-legacy-2d','__proto__','constructor','',
  ' scipy-highs-legacy-lp','SCIPY-HIGHS-LEGACY-LP',0,null,{},['scipy-highs-legacy-lp']])
  assert.throws(()=>inspectProfile(id),{code:'unsupported_workload'});
});
test('an unknown route rejects before touching untrusted artifacts',()=>{
 const x=new Proxy({}, {ownKeys(){throw Error('artifact read')}});
 assert.throws(()=>verifyOfflineProfile('untrusted',x),{code:'unsupported_workload'});
});
test('incomplete or extended artifact sets are refused before opening any file',()=>{
 const x={wasm:'/not-present',python_zip:'/not-present',runner:'/not-present',shim_directory:'/not-present',source:'/not-present'};
 assert.throws(()=>verifyOfflineProfile(known[0][0],{wasm:x.wasm}),{code:'invalid_artifact_set'});
 assert.throws(()=>verifyOfflineProfile(known[0][0],{...x,override:'bad'}),{code:'invalid_artifact_set'});
 const getterSet={...x};Object.defineProperty(getterSet,'wasm',{get(){throw Error('getter read')}});
 assert.throws(()=>verifyOfflineProfile(known[0][0],getterSet),{code:'invalid_artifact_set'});
});
test('artifact hash verification reads the actual bytes, rejects same-length mutation, wrong size, and links',()=>{
 const root=mkdtempSync(join(tmpdir(),'lx-profile-test-'));
 try{
  const canonical=Buffer.from('A'.repeat(32)), fake=Buffer.from('B'.repeat(32));
  const real=join(root,'real'), other=join(root,'other'), link=join(root,'link');
  writeFileSync(real,canonical);
  writeFileSync(other,fake);
  symlinkSync(real,link);
  const pin={bytes:32,sha256:sha(canonical)};
  assert.deepEqual(verifyArtifact('test_blob',real,pin),{bytes:32,sha256:pin.sha256});
  assert.throws(()=>verifyArtifact('test_blob',other,pin),{code:'artifact_hash_mismatch'});
  assert.throws(()=>verifyArtifact('test_blob',other,{...pin,bytes:31}),{code:'artifact_size_mismatch'});
  assert.throws(()=>verifyArtifact('test_blob',link,pin),{code:'artifact_unreadable'});
  assert.throws(()=>verifyArtifact('test_blob',root,pin),{code:'artifact_not_regular'});
 }finally{rmSync(root,{recursive:true,force:true});}
});
test('the CLI rejects unknown workloads without touching or evaluating provided paths',()=>{
 const proc=spawnSync(process.execPath,['verify-profile.mjs','verify','not-exact','DO_NOT_READ','DO_NOT_READ','DO_NOT_READ','DO_NOT_READ','DO_NOT_READ'],{cwd:new URL('.',import.meta.url),encoding:'utf8'});
 assert.equal(proc.status,2);
 assert.equal(proc.stdout,'');
 const e=JSON.parse(proc.stderr);
 assert.equal(e.error,'unsupported_workload');
 assert.equal(e.guest_execution,false);
 assert.ok(!proc.stderr.includes('DO_NOT_READ'));
});
