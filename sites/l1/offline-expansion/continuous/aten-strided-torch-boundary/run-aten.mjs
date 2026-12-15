import assert from 'node:assert/strict';
import {readFileSync as read,readdirSync,mkdirSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
const [mode,loader,zpath,assets,journal]=process.argv.slice(2);
assert.ok(mode==='verify'||mode==='run');
const a=fileURLToPath(new URL('.',import.meta.url));
const h=x=>createHash('sha256').update(x).digest('hex');
function pin(p,s){const b=read(p);assert.equal(h(b),s,p);return b;}
const w=pin(resolve(a,'link-meter-1/meter/tree.metered.wasm'),'7bd32c305239fc48af6cd9a0eda2358a84e86377255b34f0dc49f51d926923a8');
const oracle=JSON.parse(pin(resolve(a,'oracle.json'),'ebb989640109ba9353b9e8799aded7041da69cbcd1baeca4603d9115c8c7cdf7'));
pin(resolve(loader,'site-wasi-runtime.mjs'),'4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5');
pin(resolve(loader,'shim/package.json'),'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c');
const inventory=readdirSync(resolve(loader,'shim/dist')).sort().map(n=>[n,h(read(resolve(loader,'shim/dist',n)))]);
assert.equal(h(JSON.stringify(inventory)),'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
const z=pin(zpath,'1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362');
const f=pin(resolve(assets,'fonts.raw'),'4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776'),table=JSON.parse(read(resolve(assets,'runtime-archive.json'))).paths;
assert.equal(h(JSON.stringify(table)),'16323419eb3ed4ea0850370bcfcc28f357ec7119effbb23b22701430c6584cf8');
let p=8, mem=null;
function leb(){let v=0;for(let k=0;k<35;k+=7){assert.ok(p<w.length);const b=w[p++];v+=(b&127)*2**k;if(b<128)return v;}throw Error('leb');}
while(p<w.length){const id=w[p++],length=leb(),end=p+length;assert.ok(end<=w.length&&id!==8);
 if(id===5){assert.equal(leb(),1);assert.equal(leb(),1);mem=[leb(),leb()];assert.equal(p,end);}
 p=end;}
assert.ok(mem&&mem[1]===256&&mem[0]>0);
const mod=new WebAssembly.Module(w);
assert.deepEqual(WebAssembly.Module.imports(mod).map(x=>[x.module,x.kind,x.name]),['clock_time_get','fd_close','fd_fdstat_get','fd_seek','fd_write','proc_exit'].map(n=>['wasi_snapshot_preview1','function',n]));
assert.deepEqual(WebAssembly.Module.exports(mod).map(x=>x.name),['memory','_start','__l1_remaining']);
globalThis.fetch=()=>{throw Error('offline');};
let n=0;const Inst=WebAssembly.Instance;
WebAssembly.Instance=new Proxy(Inst,{construct(target,args){++n;if(mode==='verify')throw Error('no instance allowed');assert.equal(n,1);return Reflect.construct(target,args);}});
const {createWasiRunner}=await import(pathToFileURL(resolve(loader,'site-wasi-runtime.mjs')));
const invoke=createWasiRunner(mod,z,f,table);
const stamp={scope:'standalone genuine ATen strided multiplication slice, not torch.Tensor',node:process.version,module_sha256:h(w),oracle_sha256:h(read(resolve(a,'oracle.json'))),runner_sha256:h(read(fileURLToPath(import.meta.url))),memory_pages:mem,fuel_cap:2000000};
if(mode==='verify'){assert.equal(n,0);console.log(JSON.stringify({...stamp,admitted:true,instances:0,guest_calls:0}));process.exit(0);}
mkdirSync(journal,{mode:0o700});
const save=(name,v)=>writeFileSync(resolve(journal,name),JSON.stringify(v,null,2)+'\n',{flag:'wx',mode:0o600});
save('attempt.json',{...stamp,state:'pending_or_started'});
let r;const t=performance.now();
try{const g=invoke(' ',{fuel:stamp.fuel_cap});r={...stamp,...g,elapsed_ms:performance.now()-t,instances:n,stop_observed:true,pass:false};
 assert.ok(n===1&&g.exit_code===0&&g.termination===null&&!g.stderr&&g.fuel_used>0&&g.fuel_used<=stamp.fuel_cap);
 const bits=JSON.parse(g.stdout);assert.deepEqual(bits,oracle.bits);
 r.padding_indices=oracle.pad_indices;r.stdout_sha256=h(g.stdout);r.pass=true;
}catch(e){r=r??{...stamp,instances:n,stop_observed:true,pass:false};r.reason=String(e).slice(0,500);}
save('terminal.json',r);console.log(JSON.stringify(r));if(!r.pass)process.exitCode=1;
