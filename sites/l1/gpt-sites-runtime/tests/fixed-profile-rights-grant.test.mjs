import test from 'node:test';
import assert from 'node:assert/strict';
import {deriveRightsGrant as grant} from '../server-addons/server/wasi/fixed-profile/rights-grant.mjs';
const MAX=(1n<<64n)-1n;
const base={supported:7n,parentInheriting:7n,allowedBase:7n,allowedInheriting:7n,requestedBase:0n,requestedInheriting:0n};
const g=over=>grant({...base,...over});
test('rights strict zero and exact grants, immutable result',()=>{
 assert.deepEqual(g({}),{ok:true,base:0n,inherit:0n,discardedBase:0n,discardedInheriting:0n,reason:null});
 const r=g({requestedBase:5n,requestedInheriting:2n});
 assert.deepEqual(r,{ok:true,base:5n,inherit:2n,discardedBase:0n,discardedInheriting:0n,reason:null});assert.equal(Object.isFrozen(r),true);
});
test('rights strict rejects overspecified independently in each channel',()=>{
 assert.deepEqual(g({parentInheriting:1n,requestedBase:3n,requestedInheriting:1n}),{ok:false,base:0n,inherit:0n,discardedBase:2n,discardedInheriting:0n,reason:'overspecified'});
 assert.equal(g({allowedInheriting:1n,requestedInheriting:4n}).ok,false);
 assert.equal(g({requestedBase:8n}).ok,false);
});
test('rights rejects malformed types, negative and out of uint64 masks',()=>{
 for(const k of Object.keys(base))for(const v of [-1n,MAX+1n,1,NaN,'1',null,undefined])assert.throws(()=>g({[k]:v}),RangeError);
 assert.throws(()=>g({mode:'typo'}),RangeError);
});
test('rights trusted parent and caps must be within supported rights',()=>{
 for(const k of ['parentInheriting','allowedBase','allowedInheriting'])assert.throws(()=>g({[k]:8n}),RangeError);
 assert.deepEqual(g({supported:0n,parentInheriting:0n,allowedBase:0n,allowedInheriting:0n}),{ok:true,base:0n,inherit:0n,discardedBase:0n,discardedInheriting:0n,reason:null});
});
test('rights attenuation preserves high uint64 and normalized signed wasm input',()=>{
 const hi=1n<<63n;
 const r=g({supported:hi|3n,parentInheriting:hi|1n,allowedBase:hi|3n,allowedInheriting:1n,requestedBase:BigInt.asUintN(64,-1n),requestedInheriting:hi|1n,mode:'attenuate'});
 assert.deepEqual(r,{ok:true,base:hi|1n,inherit:1n,discardedBase:MAX^(hi|1n),discardedInheriting:hi,reason:null});
});
test('rights exhaustive 32768 small-mask vectors match independent bit-oracle',()=>{
 const setbits=(req,parent,cap)=>{let v=0n;for(let i=0n;i<3n;i++){const b=1n<<i;if((req&b)!==0n&&(parent&b)!==0n&&(cap&b)!==0n)v|=b}return v};
 let checked=0;
 for(let p=0n;p<8n;p++)for(let a=0n;a<8n;a++)for(let i=0n;i<8n;i++)for(let b=0n;b<8n;b++)for(let h=0n;h<8n;h++){
  const params={parentInheriting:p,allowedBase:a,allowedInheriting:i,requestedBase:b,requestedInheriting:h};
  const eb=setbits(b,p,a),ei=setbits(h,p,i),r=g({...params,mode:'attenuate'}),q=g(params);
  assert.equal(r.ok,true);assert.equal(r.base,eb);assert.equal(r.inherit,ei);assert.equal(r.discardedBase,b^eb);assert.equal(r.discardedInheriting,h^ei);
  assert.equal(q.ok,b===eb&&h===ei);assert.equal(q.base,q.ok?eb:0n);assert.equal(q.inherit,q.ok?ei:0n);checked++;
 }
 assert.equal(checked,32768);
});
