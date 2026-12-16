import fs from 'node:fs';
import {spawnSync} from 'node:child_process';
import {gunzipSync} from 'node:zlib';
import path from 'node:path';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
const [w,z,f,o,l,j,mode]=process.argv.slice(2);
assert.ok(w&&z&&f&&o&&l&&j&&['verify','run'].includes(mode));
assert.equal(process.version,'v24.24.0');
const hash=b=>createHash('sha256').update(b).digest('hex');
const pin=(p,h)=>{assert.ok(fs.lstatSync(p).isFile());const b=fs.readFileSync(p);assert.equal(hash(b),h,p);return b};
const wasm=pin(w,'fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096');
const zip=gunzipSync(fs.readFileSync(z),{maxOutputLength:32*2**20});
assert.equal(hash(zip),'ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db');
const sourceBlob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const src=fs.readFileSync(f), checkSource=fs.readFileSync(o);
assert.equal(sourceBlob(src),'eb57ba349c8fba8a13ccbc74ed78dcd3d3802bcd');assert.equal(sourceBlob(checkSource),'6e0192c5e08b485583981e38ccd3832334913d2e');
pin(l,'4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5');
const sd=path.resolve(path.dirname(l),'shim/dist');
assert.equal(hash(JSON.stringify(fs.readdirSync(sd).sort().map(n=>[n,hash(fs.readFileSync(path.resolve(sd,n)))]))),'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
pin(path.resolve(sd,'../package.json'),'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c');
assert.equal(wasm.length,27543386);assert.equal(zip.length,15114028);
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
const fuel=650000000, id={wasm:hash(wasm),zip:hash(zip),fixture:hash(src),oracle_script:hash(checkSource),runner:hash(fs.readFileSync(new URL(import.meta.url))),loader:hash(fs.readFileSync(l)),fuel_cap:fuel,memory_max_mib:96,stdout_cap:4000,stderr_cap:2000};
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
 const check=spawnSync('python3',['-BI',o],{input:out.stdout,encoding:'utf8',timeout:5000,maxBuffer:16384});
 assert.equal(check.status,0,check.stderr);
 oracle=JSON.parse(check.stdout);assert.equal(oracle.component_checks,20);assert.equal(oracle.norm_checks,5);
 verified=true;
}catch(e){error=String(e).slice(0,500)}
const result={...id,state:'terminal',utc:new Date().toISOString(),verified,instances,elapsed_ms:performance.now()-start,oracle,error,...out};
save('terminal.json',result);console.log(JSON.stringify(result));if(!verified)process.exitCode=1;
