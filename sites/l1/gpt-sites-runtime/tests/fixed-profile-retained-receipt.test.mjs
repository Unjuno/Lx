import test from 'node:test';
import assert from 'node:assert/strict';
import {parseBoundedReceiptJson,verifyRetainedReceiptBody} from '../server-addons/server/wasi/fixed-profile/retained-receipt.mjs';
const enc=new TextEncoder(),sha=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join(''),hashJson=async x=>sha(enc.encode(JSON.stringify(x)));
const row=async b=>({bytes:b.length,sha256:await sha(b),hex:Array.from(b,x=>x.toString(16).padStart(2,'0')).join('')});
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const validKeys=(x,k)=>x!==null&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).length===k.length&&k.every(n=>Object.hasOwn(x,n));
const obj=(x,k)=>Object.fromEntries(k.map(n=>[n,x[n]]));
async function fixture(kind){
 const l77=kind==='l77',tkeys=['rc','oneStart','linearMemory','calls','pathOpenCount',l77?'tmpNames':'writableMounts','importsCount','deniedCount'],mkeys=l77?['compressed','shape','sum']:['determinant','precision_bits','rational_sum'];
 const terminal=obj({rc:0,oneStart:true,linearMemory:41943040,calls:3,pathOpenCount:1,tmpNames:['data.nc'],writableMounts:0,importsCount:43,deniedCount:0},tkeys);
 // Artificial bytes/metrics; deliberate nonhistorical values. These are never actual scientific results.
 const metric=l77?{compressed:true,shape:[1,2],sum:3}:{determinant:5,precision_bits:128,rational_sum:'2/3'};
 const art={stdout:await row(enc.encode('synthetic-'+kind)),stderr:await row(new Uint8Array(0))};if(l77)art.data_nc=await row(new Uint8Array([1,2,3]));
 const identity={schema:'lx.browser-'+kind+'.result/v1',result_id:'a'.repeat(64),pack_id:'b'.repeat(64),fixture_sha256:'c'.repeat(64),wasm_sha256:'d'.repeat(64),data_sha256:'e'.repeat(64),request_id:'synthetic-'+kind+'-request-01',evidence_scope:'synthetic protocol fixture only'};
 const payload={request_id:identity.request_id,artifacts:art,terminal,metric,client_outcome:'completed',failure_kind:null};
 const receipt={schema:identity.schema,result_id:identity.result_id,pack_id:identity.pack_id,fixture_sha256:identity.fixture_sha256,wasm_sha256:identity.wasm_sha256,data_sha256:identity.data_sha256,request_id:identity.request_id,started_at:1000,retained_at:2000,outcome:l77?'semantic_hold':'passed',payload_sha256:await hashJson(payload),artifacts:art,terminal,metric,client_outcome:'completed',failure_kind:null,evidence_scope:identity.evidence_scope};
 const saved={receipt,receipt_sha256:await hashJson(receipt)},expected={...identity,receipt_sha256:saved.receipt_sha256};
 const policy={artifactCaps:l77?[['stdout',1024],['stderr',1024],['data_nc',12288]]:[['stdout',8192],['stderr',8192]],aggregateCap:l77?14336:8192,responseCap:65536,allowedOutcomes:l77?['passed','failed','semantic_hold']:['passed','failed'],validateTerminal:(t,co,f)=>validKeys(t,tkeys)&&eq(t,terminal)&&co==='completed'&&f===null,validateMetric:m=>validKeys(m,mkeys)&&eq(m,metric),canonicalTerminal:t=>obj(t,tkeys),canonicalMetric:m=>obj(m,mkeys),deriveOutcome:(z,b)=>z.client_outcome==='completed'&&b.stderr.length===0&&(l77?b.data_nc.length===3:true)?(l77?'semantic_hold':'passed'):'failed'};
 return {saved,expected,policy,body:JSON.stringify(saved)};
}
async function resigned(f,change){
 const x=structuredClone(f.saved);change(x);x.receipt_sha256=await hashJson(x.receipt);return {body:JSON.stringify(x),expected:{...f.expected,receipt_sha256:x.receipt_sha256}};
}
test('synthetic existing L70 wire verifies exact expected receipt/context and no science claim',async()=>{
 const f=await fixture('l70'),r=await verifyRetainedReceiptBody(enc.encode(f.body),f.expected,f.policy);assert.equal(r.outcome,'passed');assert.equal(r.transportVerified,true);assert.equal(r.sameExpectedReceipt,true);assert.equal(r.scienceAccepted,false);assert.equal(r.formalSiteAccepted,false);assert.equal(Object.getPrototypeOf(r.receipt),null);assert.equal(new TextDecoder().decode(r.bytes.stdout),'synthetic-l70');
});
test('synthetic existing L77 semantic_hold and initial self-hash-only read remain distinct',async()=>{
 const f=await fixture('l77'),r=await verifyRetainedReceiptBody(f.body,f.expected,f.policy);assert.equal(r.outcome,'semantic_hold');assert.deepEqual([...r.bytes.data_nc],[1,2,3]);assert.equal(r.sameExpectedReceipt,true);
 const i=await verifyRetainedReceiptBody(f.body,{...f.expected,receipt_sha256:null,request_id:null},f.policy);assert.equal(i.transportVerified,true);assert.equal(i.sameExpectedReceipt,false);assert.equal(i.formalSiteAccepted,false);
 const j=await verifyRetainedReceiptBody(f.body,{...f.expected,request_id:null},f.policy);assert.equal(j.sameExpectedReceipt,false);
 const z=structuredClone(f.saved);z.receipt.outcome='failed';z.receipt.client_outcome='failed';z.receipt.failure_kind='synthetic_failure';z.receipt.terminal=null;z.receipt.metric=null;z.receipt.artifacts.data_nc=await row(new Uint8Array(0));
 z.receipt.payload_sha256=await hashJson({request_id:z.receipt.request_id,artifacts:z.receipt.artifacts,terminal:null,metric:null,client_outcome:'failed',failure_kind:'synthetic_failure'});
 z.receipt_sha256=await hashJson(z.receipt);
 const p={...f.policy,validateTerminal:(t,co,f)=>t===null&&co==='failed'&&f==='synthetic_failure',validateMetric:m=>m===null,canonicalTerminal:t=>t,canonicalMetric:m=>m,deriveOutcome:(q,b)=>q.client_outcome==='failed'&&b.data_nc.length===0?'failed':'semantic_hold'};
 const k=await verifyRetainedReceiptBody(JSON.stringify(z),{...f.expected,receipt_sha256:z.receipt_sha256},p);assert.equal(k.outcome,'failed');assert.equal(k.scienceAccepted,false);assert.equal(k.bytes.data_nc.length,0);
});
test('strict parser rejects duplicate decoded key and escaped alias; no prototype magic',()=>{
 assert.throws(()=>parseBoundedReceiptJson('{"request_id":"x","request_id":"y"}'),/duplicate/);
 assert.throws(()=>parseBoundedReceiptJson('{"request_id":"x","\\u0072equest_id":"y"}'),/duplicate/);
 assert.throws(()=>parseBoundedReceiptJson('{"nested":{"a":1,"\\u0061":2}}'),/duplicate/);
 const x=parseBoundedReceiptJson('{"__proto__":{"polluted":true},"constructor":1,"ok":"\\ud83d\\ude00"}');assert.equal(Object.getPrototypeOf(x),null);assert.equal(x.__proto__.polluted,true);assert.equal({}.polluted,undefined);assert.equal(x.ok,'😀');
});
test('parser malformed UTF8/lone surrogate, unsafe numeric, depth/nodes and cap fail closed',()=>{
 for(const raw of [new Uint8Array([0xc3,0x28]),new Uint8Array([0xef,0xbb,0xbf,0x7b,0x7d]),'"\\ud800"','"\\udc00"',String.fromCharCode(34,0xd800,34),'1e999','9007199254740992','-0','{"a":1,}','[1,]','true false'])assert.throws(()=>parseBoundedReceiptJson(raw));
 assert.throws(()=>parseBoundedReceiptJson('[[[[]]]]',{maxDepth:2}),/budget/);assert.throws(()=>parseBoundedReceiptJson('[1,2,3]',{maxNodes:2}),/budget/);assert.throws(()=>parseBoundedReceiptJson('"あ"',{maxBytes:4}),/cap/);
});
test('exact expected identity, request or receipt hash mismatch never accepted',async()=>{
 const f=await fixture('l70');
 for(const field of ['result_id','pack_id','fixture_sha256','wasm_sha256','data_sha256','receipt_sha256'])await assert.rejects(verifyRetainedReceiptBody(f.body,{...f.expected,[field]:'f'.repeat(64)},f.policy));
 await assert.rejects(verifyRetainedReceiptBody(f.body,{...f.expected,request_id:'synthetic-other-request'},f.policy),/request/);
 await assert.rejects(verifyRetainedReceiptBody(f.body,{...f.expected,evidence_scope:'different'},f.policy),/context/);
 const inherited=Object.create(f.expected);await assert.rejects(verifyRetainedReceiptBody(f.body,inherited,f.policy),/expected context/);
});
test('receipt hash uses actual insertion order, payload hash exact separate',async()=>{
 const f=await fixture('l70'),x=structuredClone(f.saved);x.receipt=Object.fromEntries(Object.entries(x.receipt).reverse());assert.notEqual(await hashJson(x.receipt),x.receipt_sha256);
 await assert.rejects(verifyRetainedReceiptBody(JSON.stringify(x),f.expected,f.policy),/receipt hash/);
 const m=await resigned(f,x=>{x.receipt.payload_sha256='0'.repeat(64)});await assert.rejects(verifyRetainedReceiptBody(m.body,m.expected,f.policy),/payload hash/);
});
test('unexpected receipt field, missing artifact, noncanonical hex, wrong length/hash rejected',async()=>{
 const f=await fixture('l77');
 for(const [change,pattern] of [[x=>{x.receipt.extra=true},/roster/],[x=>{delete x.receipt.artifacts.data_nc},/roster/],[x=>{x.receipt.artifacts.stdout.hex=x.receipt.artifacts.stdout.hex.toUpperCase()},/artifact row/],[x=>{x.receipt.artifacts.stdout.bytes++},/artifact row/],[x=>{x.receipt.artifacts.stdout.sha256='f'.repeat(64)},/artifact integrity/]]){
  const m=await resigned(f,change);await assert.rejects(verifyRetainedReceiptBody(m.body,m.expected,f.policy),pattern)
 }
});
test('artifact and aggregate byte caps checked, negative/unsafe sizes rejected',async()=>{
 const f=await fixture('l70');await assert.rejects(verifyRetainedReceiptBody(f.body,f.expected,{...f.policy,aggregateCap:1}),/aggregate/);
 await assert.rejects(verifyRetainedReceiptBody(f.body,f.expected,{...f.policy,artifactCaps:[['stdout',1],['stderr',8192]]}),/artifact row/);
 for(const n of [-1,1.5,Number.MAX_SAFE_INTEGER]){const m=await resigned(f,x=>{x.receipt.artifacts.stdout.bytes=n});await assert.rejects(verifyRetainedReceiptBody(m.body,m.expected,f.policy),/artifact row/)}
});
test('profile callbacks strict true, canonical terminal ordering and outcome independent',async()=>{
 const f=await fixture('l70');
 for(const p of [{...f.policy,validateTerminal:()=>1},{...f.policy,validateMetric:()=>false}])await assert.rejects(verifyRetainedReceiptBody(f.body,f.expected,p),/profile terminal/);
 await assert.rejects(verifyRetainedReceiptBody(f.body,f.expected,{...f.policy,canonicalTerminal:t=>Object.fromEntries(Object.entries(t).reverse())}),/payload hash/);
 await assert.rejects(verifyRetainedReceiptBody(f.body,f.expected,{...f.policy,deriveOutcome:()=> 'failed'}),/outcome/);
});
test('trusted callback cannot mutate verified receipt; binary scratch mutation isolated',async()=>{
 const f=await fixture('l70');
 await assert.rejects(verifyRetainedReceiptBody(f.body,f.expected,{...f.policy,validateTerminal:t=>{t.rc=99;return true}}),TypeError);
 const v=await verifyRetainedReceiptBody(f.body,f.expected,{...f.policy,deriveOutcome:(z,b)=>{b.stdout[0]=0;return 'passed'}});assert.equal(new TextDecoder().decode(v.bytes.stdout),'synthetic-l70');
});
test('raw body duplicate envelope/receipt fields not hidden by ordinary JSON parse',async()=>{
 const f=await fixture('l70');const escaped=f.body.replace('"receipt_sha256":','"receipt_sha256":"bad","\\u0072eceipt_sha256":');
 await assert.rejects(verifyRetainedReceiptBody(escaped,f.expected,f.policy),/duplicate/);
 const dup=f.body.replace('"request_id":','"request_id":"synthetic-shadow-request","\\u0072equest_id":');await assert.rejects(verifyRetainedReceiptBody(dup,f.expected,f.policy),/duplicate/);
});
