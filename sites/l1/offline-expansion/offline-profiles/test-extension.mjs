import assert from 'node:assert/strict';
import test from 'node:test';
import * as gate from './verify-profile.mjs';
const compact='scipy-interp1d-compact-axis1';
const consumer='scipy-sparse-consume-interp-handoff';
const handoff='compact-interp-axis1-to-sparse-trapezoid';
const dataHash='de613806cde54654267cdb15b405cb43646ffa6a63abb5d83b021740742b5749';

test('compact enrollment uses a new source and engine, not aliases or a modified legacy route',()=>{
 const original=gate.inspectProfile('scipy-interp1d-linear');
 const c=gate.inspectProfile(compact);
 assert.equal(original.profile.id,'I');
 assert.equal(original.profile.artifacts.wasm.sha256,'f24ffd11ca110521150101e81823a6305943456e2765ff49b4d1262e7aa468c7');
 assert.equal(c.profile.id,'C');
 assert.equal(c.profile.artifacts.wasm.sha256,'d78784c3d9e733141adbd942b012e9ec2073c3191089df4ffe20947b271a8a4a');
 assert.equal(c.profile.artifacts.wasm.bytes,33461406);
 assert.ok(c.profile.artifacts.wasm.bytes<33554432);
 assert.equal(c.profile.artifacts.python_zip.sha256,original.profile.artifacts.python_zip.sha256);
 assert.notEqual(c.workload.source_sha256,original.workload.source_sha256);
});
test('data handoff resolves to distinct producer and consumer, not a single guest or hosted claim',()=>{
 const r=gate.inspectHandoff(handoff);
 assert.equal(r.producer.workload.id,compact);
 assert.equal(r.consumer.workload.id,consumer);
 assert.equal(r.consumer.profile.id,'H');
 assert.notEqual(r.consumer.profile.artifacts.wasm.sha256,r.producer.profile.artifacts.wasm.sha256);
 assert.deepEqual(r.handoff.dataset,{bytes:225,sha256:dataHash});
 assert.equal(r.handoff.mount.path,'/work/dataset.bin');
 assert.equal(r.handoff.mount.read_only,true);
 assert.equal(r.handoff.producer_replayed,false);
 assert.equal(r.handoff.hosted_transfer,false);
 assert.equal(r.guest_execution,false);
 assert.throws(()=>gate.inspectProfile(handoff),{code:'unsupported_workload'});
 assert.throws(()=>gate.inspectHandoff(compact),{code:'unsupported_handoff'});
 assert.throws(()=>gate.inspectHandoff('__proto__'),{code:'unsupported_handoff'});
});
test('consumer requires dataset path; unrelated routes refuse it and the handoff API rejects partial sets',()=>{
 const x={wasm:'/never-open',python_zip:'/never-open',runner:'/never-open',shim_directory:'/never-open',source:'/never-open'};
 assert.throws(()=>gate.verifyOfflineProfile(consumer,x),{code:'invalid_artifact_set'});
 assert.throws(()=>gate.verifyOfflineProfile(compact,{...x,dataset:'/never-open'}),{code:'invalid_artifact_set'});
 assert.throws(()=>gate.verifySavedHandoff(handoff,{dataset:'/never-open'}),{code:'invalid_artifact_set'});
 const throwingProxy=new Proxy({}, {ownKeys(){throw Error('artifact read')}});
 assert.throws(()=>gate.verifySavedHandoff('unknown',throwingProxy),{code:'unsupported_handoff'});
});
