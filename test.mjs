import assert from 'node:assert/strict';
import worker,{calculate} from './worker.mjs';
const Req=(path,body)=>new Request('https://test.example'+path,body===undefined?{}:{method:'POST',body});
assert.equal((await worker.fetch(Req('/'))).status,200);
assert.equal((await worker.fetch(Req('/api/benchmark'))).status,405);
assert.equal((await worker.fetch(Req('/api/benchmark','{"iterations":900000000}'))).status,400);
assert.equal((await worker.fetch(Req('/api/benchmark','x'.repeat(2048)))).status,413);
assert.equal((await worker.fetch(Req('/api/benchmark','{'))).status,400);
const a=await (await worker.fetch(Req('/api/benchmark','{"iterations":1000000}'))).json();
assert.equal(a.iterations,1000000);
assert.equal(a.checksum,calculate(1000000));
assert.equal(a.physicalCpuCore,null);
assert.equal(typeof a.site,'string');
let x=0x9e3779b9n;
for(let i=0;i<32;i++) {
  x = (x ^ BigInt(i)*0x85ebca6bn) & 0xffffffffn;
  x = (x ^ (x>>16n))*0x7feb352dn & 0xffffffffn;
  x = (x ^ (x>>15n))*0x846ca68bn & 0xffffffffn;
  x = x ^ (x>>16n);
}
assert.equal(calculate(32),x.toString(16).padStart(8,'0'));
const t=await (await worker.fetch(Req('/mcp',JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/list'})))).json();
assert.equal(t.result.tools[0].name,'benchmark_worker');
const b=await (await worker.fetch(Req('/mcp',JSON.stringify({jsonrpc:'2.0',id:2,method:'tools/call',params:{name:'benchmark_worker',_meta:{test:'a'.repeat(4096)},arguments:{iterations:1000000}}})))).json();
assert.equal(b.result.structuredContent.checksum,a.checksum);
assert.equal((await worker.fetch(Req('/random'))).status,404);
console.log('11 checks passed');
