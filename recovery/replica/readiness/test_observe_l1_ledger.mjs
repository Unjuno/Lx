import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {observeL1Ledger} from "./observe_l1_ledger.mjs";

const enc = new TextEncoder();
const scope = Object.freeze({site:"L1",owner:"synthetic-owner",project:"synthetic-project",
  deployment:"synthetic-deployment-1",binding:"PROBE_LOG",storage:"synthetic-physical-1",build:"a".repeat(64)});
const base = Object.freeze({active:null,past:[],requests:[]});
const stamp = Object.freeze({version:"opaque-r2-version",etag:"opaque-r2-etag"});
const redact = {state:"observed",reason:"ok",drain_verified:false};
const held = reason => ({state:"hold",reason,drain_verified:false});
const rec = (i=1,key="fixture-request-"+i) => ({id:i.toString(16).padStart(32,"0"),
  request_id:key,fingerprint:"b".repeat(64),submitted_at:10});
const completed = (i,more={})=>({...rec(i),state:"succeeded",finished_at:11,...more});
const settled = (...sessions)=>({...base,past:sessions,requests:sessions.map(j=>rec(+j.id))});
const b64 = s=>enc.encode(s);
function data(value) {
  return value instanceof Uint8Array ? value : b64(typeof value === "string" ? value : JSON.stringify(value));
}
function stream(parts,fault=false) {
  let i=0;
  return new ReadableStream({pull(c) {
    if (i<parts.length)c.enqueue(parts[i++]);
    else if (fault)c.error(Error("private-read-error"));
    else c.close();
  }});
}
function fixture(value=base) {
  const payload=data(value), sha256=createHash("sha256").update(payload).digest("hex");
  const expected=Object.freeze({scope,ledger:Object.freeze({...stamp,sha256,bytes:payload.length})});
  const opens=[];
  let touched=0;
  const bind=(shape={},wrapper=value=>value) => Object.freeze(new Proxy({
    async get(k) {
      opens.push(k);
      return wrapper({...stamp,size:payload.length,
        body:stream([payload.subarray(0,3),payload.subarray(3)].filter(a=>a.length)),...shape});
    }
  },{get(target,k){
    if (k==="get")return target.get;
    touched++;throw Error("unexpected adapter member");
  }}));
  return {payload,expected,opens,bind,touched:()=>touched};
}

async function verify(value, expectedResult) {
  const f=fixture(value);
  const observed=await observeL1Ledger(scope,f.expected,f.bind());
  assert.deepEqual(observed,expectedResult);
  assert.deepEqual(f.opens,["research-runner/v1/state.json"]);
  assert.equal(f.touched(),0);
  return observed;
}

test("one exact get and sanitized proof; no drain or reopen assertion",async()=>{
  await verify(base,redact);
  await verify(settled(completed(1,{result:{stdout:"PRIVATE-payload-明朝",nested:{other:46}}}),
    completed(2,{state:"failed",error:"PRIVATE-failure"})),redact);
  await verify({...base,requests:[rec()]},redact);
});

test("wrong Site/owner/project/deployment/alias/physical storage/build refused before get",async()=>{
  const f=fixture();
  for(const k of Object.keys(scope)){
    const mismatch={...scope,[k]:k==="build"?"c".repeat(64):"foreign"};
    assert.deepEqual(await observeL1Ledger(mismatch,f.expected,f.bind()),held("target"),k);
    assert.deepEqual(await observeL1Ledger(scope,{...f.expected,scope:mismatch},f.bind()),held("target"),k);
  }
  for(const target of [{site:"L1",verified:true},{...scope,storage:undefined},{...scope,build:"A".repeat(64)},null])
    assert.deepEqual(await observeL1Ledger(target,f.expected,f.bind()),held("target"));
  for(const pin of [{bytes:0},{bytes:2_097_153},{bytes:0.5},{version:null},{etag:" "},{sha256:"?"},{key:"foreign"}])
    assert.deepEqual(await observeL1Ledger(scope,{scope,ledger:{...f.expected.ledger,...pin}},f.bind()),held("target"));
  assert.deepEqual(f.opens,[]);
});

test("null, missing body, throw and partial stream are not empty ledgers",async()=>{
  const f=fixture();
  for(const b of [f.bind({},()=>null),f.bind({body:null}),f.bind({body:undefined}),
    f.bind({body:{}}), f.bind({},()=>{throw Error("private-access-denied");}),
    f.bind({body:stream([f.payload.subarray(0,3)],true)})]){
    const n=f.opens.length;
    assert.deepEqual(await observeL1Ledger(scope,f.expected,b),held("unavailable"));
    assert.equal(f.opens.length,n+1);
  }
});

test("wrong object version, ETag, size, SHA and full byte stream are held",async()=>{
  for (const field of [
    {version:"new-version"},{etag:"other-tag"},{size:Number.MAX_SAFE_INTEGER},
    {body:stream([b64("xxxx")])},{body:stream([new Uint8Array()])}]) {
    const f=fixture();
    assert.deepEqual(await observeL1Ledger(scope,f.expected,f.bind(field)),held("integrity"));
  }
  const f=fixture(), x=f.payload.slice();
  x[3]^=1;
  for (const parts of [[x],[f.payload,b64(".")],[f.payload.subarray(1)],[f.payload.subarray(1),b64("+")]])
    assert.deepEqual(await observeL1Ledger(scope,f.expected,f.bind({body:stream(parts)})),held("integrity"));
});


test("invalid or ambiguous JSON and absent properties refuse without normalization",async()=>{
  const json=JSON.stringify(base);
  for(const malformed of [Uint8Array.of(0xc0,0xaf), "\ufeff"+json,"{"," "+json,json+"\n",
    '{"active":{},"active":null,"past":[],"requests":[]}', "[]","null",
    {past:[],requests:[]},{active:null,past:[]},{active:null,requests:[]},
    {...base,requests:null},{...base,past:{}},{...base,version:2}])
    await verify(malformed,held("schema"));
});

test("malformed, oversized, duplicate or inconsistent receipts cannot imply idle",async()=>{
  for(const ledger of [
    {...base,requests:Array.from({length:2049},(_,i)=>rec(i))},
    {...base,past:Array.from({length:25},(_,i)=>completed(i+1))},
    {...base,requests:[rec(),rec()]},{...base,requests:[rec(1),rec(2,rec(1).request_id)]},
    {...base,requests:[{...rec(),id:"?"}]},{...base,requests:[{...rec(),submitted_at:-1}]},
    {...base,requests:[{...rec(),fingerprint:"unknown"}]},
    {...base,past:[completed(1)]},{...base,requests:[rec(3)],past:[completed(3,{finished_at:9})]},
    {...base,requests:[rec()],past:[completed(1,{request_id:"other"})]},
    {...base,requests:[rec()],past:[completed(1,{state:"unrecognized"})]},
    {...base,requests:[rec()],past:[completed(1),completed(1)]},
    {...base,requests:[rec()],past:[completed(1,{state:"stopped_outcome_unknown"})]},
    {...base,active:{}},{...base,active:false},
    {...base,requests:[rec()],active:{...rec(),state:"future"}}
  ]) await verify(ledger,held("schema"));
});

test("queued/running/expired/unknown stops are all held without disclosing the case",async()=>{
  for (const state of ["queued","running","recovery_required","stopped_outcome_unknown"])
    for (const lease_until of [undefined,0,Date.now()+100_000]) {
      const active={...rec(),state,lease_until,code:"PRIVATE-source",secret:"PRIVATE-lease"};
      await verify({...base,active,requests:[rec()]},held("unresolved"));
    }
});
