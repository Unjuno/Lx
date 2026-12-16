import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
const [w,z,f,l,j,mode,profile='archived-v33']=process.argv.slice(2);
assert.ok(process.argv.length<=9&&w&&z&&f&&l&&j&&['verify','run'].includes(mode));
const profiles={
 'archived-v33':['bb878c60818deec9fc1fccbba1879b1a72ace341633ad28131740086095d2066',27280433],
 'public-v38':['fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096',27543386],
};
assert.ok(Object.hasOwn(profiles,profile),'unknown runtime profile');
const [wasmPin,wasmSize]=profiles[profile];
assert.equal(process.version,'v24.24.0');
const hash=b=>createHash('sha256').update(b).digest('hex');
const pin=(p,h)=>{assert.ok(fs.lstatSync(p).isFile());const b=fs.readFileSync(p);assert.equal(hash(b),h,p);return b};
const wasm=pin(w,wasmPin);
const zip=pin(z,'f5117df147ff477e1b796249a3c28352ae3dd2e055eaf75b4b667a8063f803e9');
const src=pin(f,'224bc47ab4bb7ef8fd1c3a2ddbe49a8b0ed197bebd55f535e84dcdce10f9c776');
pin(l,'4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5');
const sd=path.resolve(path.dirname(l),'shim/dist');
assert.equal(hash(JSON.stringify(fs.readdirSync(sd).sort().map(n=>[n,hash(fs.readFileSync(path.resolve(sd,n)))]))),'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
pin(path.resolve(sd,'../package.json'),'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c');
assert.equal(wasm.length,wasmSize);assert.equal(zip.length,14993179);
assert.ok(src.length<16384&&!src.includes(0));
function leb(b,i){let n=0;for(let k=0;k<5;k++){assert.ok(i<b.length);const c=b[i++];n+=(c&127)*2**(7*k);if(c<128){assert.ok(n<=0xffffffff);return[n,i]}}throw Error('bad uleb')}
const sections=new Map();
for(let i=8;i<wasm.length;){const id=wasm[i++],[n,p]=leb(wasm,i);assert.ok(p+n<=wasm.length&&(!id||!sections.has(id)));if(id)sections.set(id,wasm.subarray(p,p+n));i=p+n;}
assert.ok(!sections.has(8));assert.deepEqual(sections.get(5),Buffer.from([1,1,0x80,5,0x80,12]));
const module=new WebAssembly.Module(wasm), imports=WebAssembly.Module.imports(module);
assert.equal(hash(JSON.stringify(imports)),'5735fa86cd8745d1aedb7734c03d4b46e1e07e1ec89c7acc65b84977ba63d7ed');
assert.equal(imports.length,42);
assert.deepEqual(WebAssembly.Module.exports(module).map(x=>[x.name,x.kind]),[['memory','memory'],['_start','function'],['__l1_remaining','global']]);
assert.throws(()=>fs.lstatSync(j),{code:'ENOENT'});
globalThis.fetch=()=>{throw Error('offline')};
let instances=0;
WebAssembly.Instance=new Proxy(WebAssembly.Instance,{construct(t,a){assert.equal(mode,'run');assert.equal(++instances,1);return Reflect.construct(t,a)}});
const {createWasiRunner}=await import(pathToFileURL(l).href);
const run=createWasiRunner(module,zip,new Uint8Array(0),Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]));
assert.equal(instances,0);
const original=pin(new URL('guest-terminal.json',import.meta.url),'8dfa5f18a752d9d7567eabac9f6c9be66526b2f1cb43ada6e40d8d9b92a02fd4');
const originalCases=JSON.parse(JSON.parse(original).stdout).cases;
const fuel=650000000, id={profile,wasm:hash(wasm),zip:hash(zip),fixture:hash(src),
 runner:hash(fs.readFileSync(new URL(import.meta.url))),reference_receipt:hash(original),
 fuel_cap:fuel,memory_max_mib:96,stdout_cap:4000,stderr_cap:2000};
if(mode==='verify'){console.log(JSON.stringify({...id,admitted:true,instances}));process.exit(0);}
const sync=d=>{const fd=fs.openSync(d,'r');try{fs.fsyncSync(fd)}finally{fs.closeSync(fd)}};
fs.mkdirSync(j,{mode:0o700});sync(path.dirname(j));
const save=(name,x)=>{const fd=fs.openSync(path.join(j,name),'wx',0o600);try{fs.writeFileSync(fd,JSON.stringify(x)+'\n');fs.fsyncSync(fd)}finally{fs.closeSync(fd)}sync(j)};
save('started.json',{...id,state:'pending_or_started',utc:new Date().toISOString()});
const start=performance.now();let out,oracle={},verified=false,error;
try{
 out=run(src.toString('utf8'),{fuel});
 assert.equal(instances,1);assert.equal(out.exit_code,0);assert.equal(out.termination,null);assert.equal(out.stderr,'');
 assert.ok(Buffer.byteLength(out.stdout)<4000&&Number.isInteger(out.fuel_used)&&out.fuel_used>0&&out.fuel_used<=fuel);
 const report=JSON.parse(out.stdout), refs={finite_stride:[5/34,2e-12],infinite_tail:[1/64,2e-10],log_gaussian:[-800+Math.log(Math.PI)/2,2e-10],singular_endpoint:[Math.PI/2,2e-10]};
 assert.equal(report.scipy,'1.18.1');assert.deepEqual(Object.keys(report.cases).sort(),Object.keys(refs).sort());
 for(const [key,[ref,tol]] of Object.entries(refs)){
  const r=report.cases[key], delta=Math.abs(r.value-ref);
  assert.ok(r.success===true&&r.status===0&&Number.isFinite(r.value)&&Number.isInteger(r.nfev)&&r.nfev>0&&delta<=tol,key);
  assert.ok(key==='log_gaussian'?r.estimate==='-inf'||Number.isFinite(r.estimate)&&r.estimate<r.value:Number.isFinite(r.estimate)&&r.estimate>=0,key);
  const archivedDelta=Math.abs(r.value-originalCases[key].value);
  if(profile==='public-v38') assert.ok(archivedDelta<=tol,'historical result mismatch: '+key);
  oracle[key]={ref,tol,delta,archivedDelta};
 } verified=true;
}catch(e){error=String(e).slice(0,500)}
const result={...id,state:'terminal',utc:new Date().toISOString(),verified,instances,elapsed_ms:performance.now()-start,oracle,error,...out};
save('terminal.json',result);console.log(JSON.stringify(result));if(!verified)process.exitCode=1;
