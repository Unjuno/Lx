import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const file=new URL('../dist/server/index.js',import.meta.url);
let source=await readFile(file,'utf8');
const fixed=[...await readFile(new URL('./l1-fixed.wasm',file))];
source=source.replace('import l1FixedModule from "./l1-fixed.wasm";','const l1FixedModule=new WebAssembly.Module(Uint8Array.from('+JSON.stringify(fixed)+'));')
 .replace('from "./vendor/stablelib/sha256.mjs";','from '+JSON.stringify(new URL('./vendor/stablelib/sha256.mjs',file).href)+';');
const w=(await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'))).default;
let puts=0;
const bucket={get:async()=>({json:async()=>({active:null,requests:[],past:[{id:'1'.repeat(32),state:'succeeded',
 finished_at:Date.now()-100,stop_observed:true,result:{stdout:'PRIVATE_WIRE_CANARY',exit_code:0,stdout_truncated:false,stderr_truncated:false}}]})}),put:async()=>{puts++;throw Error('must not write')}};
const at=(path,env={PROBE_LOG:bucket},method='GET')=>w.fetch(new Request('https://test.invalid'+path,{method}),env);
const html=await at('/'),t=await html.text(),csp=html.headers.get('content-security-policy');
assert.equal(html.status,200);assert(t.includes('L1 ジョブ運用'));assert(!t.includes('測定中…'));
for(const a of ['style','script']){
 const body=t.match(new RegExp('<'+a+'>([\\s\\S]*?)</'+a+'>'))[1];const h=createHash('sha256').update(body).digest('base64');
 assert(csp.includes("'sha256-"+h+"'"));
}
const stat=await at('/api/lx/ops/v1/status');const v=await stat.json();assert.equal(v.recent.length,1);
assert.equal(v.recent[0].capture,'complete');assert.equal(v.slot,'idle');assert(!JSON.stringify(v).includes('PRIVATE_WIRE_CANARY'));
const save=await at('/api/lx/ops/v1/export');assert(save.headers.get('content-disposition').includes('attachment'));
const x=await save.json();assert.equal(x.jobs.length,1);assert(!('id' in x.jobs[0]));
assert.equal((await at('/api/lx/ops/v1/status',{})).status,503);
assert.equal((await at('/api/lx/ops/v1/status',{PROBE_LOG:bucket},'POST')).status,405);assert.equal(puts,0);
console.log('compiled dashboard, CSP content hashes, sanitized wire output and read-only behavior passed');
