/** Small, add-only offline LX profiles. No production jobs or network. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {spawnSync} from 'node:child_process';
import {createHash,randomBytes} from 'node:crypto';

const self=fileURLToPath(import.meta.url);
const sha=b=>createHash('sha256').update(b).digest('hex');
const pins={
 'ode.wasm':[27543386,'fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096'],
 'ode.zip':[15114028,'ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db'],
 'loader.mjs':[6570,'4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5'],
 'shim/package.json':[1373,'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c']};
const shimSha='699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9';
const adapter='docs/lx-offline/legacy-numpy-scipy-pandas/archive_smoke.mjs';
const adapterPin='e7e2401b392d552f9ad501b2315a1e8dd03a73a17bcaf0e2fb2b7f999ee6c624';
const receiptHelper='sites/l1/support/archive-readback/archive-readback.mjs';
const receiptPin='ec17b4d20e1012f830acd7e56fd19c967e4d9bf722cdb568a68ce465bd953c56';
const fuel=650_000_000, files={'project.zip':256*1024,'guest.py':15*1024,'verify.py':16*1024};
function regular(p,cap) {
 assert.equal(fs.realpathSync(p),p,'no substituted paths');
 const fd=fs.openSync(p,fs.constants.O_RDONLY|fs.constants.O_NOFOLLOW|fs.constants.O_NONBLOCK);
 try {
  const st=fs.fstatSync(fd);
  assert(st.isFile()&&st.size>0&&st.size<=cap,path.basename(p)+' not a bounded normal file');
  const b=Buffer.alloc(st.size);
  for(let i=0;i<b.length;){
   const n=fs.readSync(fd,b,i,b.length-i,i); assert(n>0,'short input'); i+=n;
  }
  const after=fs.fstatSync(fd);
  assert.equal(after.size,st.size);assert.equal(after.mtimeMs,st.mtimeMs);
  return b;
 } finally {fs.closeSync(fd)}
}
function exact(p,bytes,checksum) {
 const raw=regular(p,bytes);
 assert(raw.length===bytes && sha(raw)===checksum,path.basename(p)+' fixed input differs');
 return raw;
}
async function archiveReader(anchor) {
 assert.equal(sha(regular(path.join(anchor,adapter),32_768)),adapterPin);
 assert.equal(sha(regular(path.join(anchor,receiptHelper),65_536)),receiptPin);
 return (await import(pathToFileURL(path.join(anchor,adapter)).href)).readDiskArchive;
}
function save(dir,name,record) {
 const f=fs.openSync(path.join(dir,name),'wx',0o600);
 try{fs.writeFileSync(f,JSON.stringify(record)+'\n');fs.fsyncSync(f)}finally{fs.closeSync(f)}
 const d=fs.openSync(dir,'r');
 try{fs.fsyncSync(d)}finally{fs.closeSync(d)}
}
function child(bin,args,stdin) {
 const r=spawnSync(bin,args,{input:stdin,encoding:'utf8',timeout:8_000,maxBuffer:18_000});
 if(r.error)throw r.error;assert.equal(r.status,0,r.stderr.slice(0,400));
 return JSON.parse(r.stdout);
}
function caseInputs(dir) {
 const m=JSON.parse(regular(path.join(dir,'case.json'),8_192));
 assert.equal(m.schema,'lx.pure-port.v1');assert(/^[-a-z0-9]{1,48}$/.test(m.case));
 assert.deepEqual(Object.keys(m.files).sort(),Object.keys(files).sort());
 const data={};
 for(const [n,c] of Object.entries(files)){
  const [size,digest]=m.files[n];
  assert(Number.isSafeInteger(size)&&size>0&&size<=c&&/^[0-9a-f]{64}$/.test(digest));
  data[n]=exact(path.join(dir,n),size,digest);
 }
 assert.equal(data['project.zip'].readUInt32LE(0),0x04034b50);
 return {m,data};
}
async function run(anchor,media,dir,proof) {
 assert.equal(process.versions.node.split('.')[0],'24');
 assert(process.execArgv.includes('--wasm-max-mem-pages=1536'));
 const {m,data}=caseInputs(dir);
 await archiveReader(anchor);
 const [wasm,zip,loader]=Object.entries(pins).map(([n,[size,digest]])=>exact(path.join(media,n),size,digest));
 assert(loader.length===6570);
 const sd=path.join(media,'shim','dist');
 const inventory=fs.readdirSync(sd).sort().map(n=>[n,sha(regular(path.join(sd,n),65_536))]);
 assert.equal(inventory.length,9);assert.equal(sha(JSON.stringify(inventory)),shimSha);
 const mod=new WebAssembly.Module(wasm);
 const imports=WebAssembly.Module.imports(mod);
 assert(imports.length>0&&imports.every(i=>i.module==='wasi_snapshot_preview1'&&i.kind==='function'));
 assert.deepEqual(WebAssembly.Module.exports(mod).map(x=>x.kind+':'+x.name).sort(),[
  'function:_start','global:__l1_remaining','memory:memory']);
 globalThis.fetch=()=>{throw Error('offline fixed guest')};
 let starts=0;
 WebAssembly.Instance=new Proxy(WebAssembly.Instance,{construct(c,a){
  assert.equal(starts++,0,'refusing repeat guest');return Reflect.construct(c,a);
 }});
 const {createWasiRunner}=await import(pathToFileURL(path.join(media,'loader.mjs')).href);
 const noPlots=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,n)=>['unused'+n,[0,0]])]);
 const guest=createWasiRunner(mod,zip,new Uint8Array(0),noPlots);
 assert.equal(starts,0);
 const ids={job_id:randomBytes(16).toString('hex'),expected_attempt_id:randomBytes(16).toString('hex'),
  expected_runtime_build:sha(JSON.stringify([pins,shimSha,m.case,m.files]))};
 fs.mkdirSync(proof,{mode:0o700});save(proof,'started.json',{...ids,scope:'exact-v43-public-base-offline',case:m.case,snapshot:m.files});
 const prefix="import sys\nassert sys.platform=='wasi'\nsys.path.insert(0,'/work/project.zip')\n";
 const t=guest(prefix+data['guest.py'].toString('utf8'),{fuel,projectFiles:[{name:'project.zip',data:data['project.zip']}]});
 assert.equal(starts,1);assert.equal(t.termination,null);
 assert.equal(t.exit_code,0,String(t.stderr).slice(0,800));assert.equal(t.stderr,'');
 const raw=Buffer.from(t.stdout);
 assert(raw.length>0&&raw.length<4000&&t.stdout.endsWith('\n')&&!t.stdout.slice(0,-1).includes('\n'));
 assert(Number.isInteger(t.fuel_used)&&0<t.fuel_used&&t.fuel_used<=fuel);
 const result={case:m.case,stdout:t.stdout,stdout_sha256:sha(raw),exit_code:0,termination:null,
  fuel_used:t.fuel_used,project_sha256:m.files['project.zip'][1],guest_sha256:m.files['guest.py'][1]};
 save(proof,'archive.json',{job_id:ids.job_id,attempt_id:ids.expected_attempt_id,
  runtime_build:ids.expected_runtime_build,state:'succeeded',execution_stop_observed:true,result});
 const reads=[];
 for(const n of [1,2]){
  const x=child(process.execPath,[self,'--read',anchor,proof,ids.job_id,ids.expected_attempt_id,ids.expected_runtime_build]);
  const q=x.receipt;
  assert.equal(q.evidence_schema,'lx.archived-result/v1');assert.equal(q.read_source,'retained_archive');
  assert.equal(q.job_id,ids.job_id);assert.equal(q.attempt_id,ids.expected_attempt_id);
  assert.equal(q.runtime_build,ids.expected_runtime_build);assert.equal(q.state,'succeeded');
  assert.equal(q.execution_stop_observed,true);assert.deepEqual(q.result,result);
  assert.equal(sha(q.result.stdout),result.stdout_sha256);
  assert(Number.isInteger(x.pid)&&x.pid!==process.pid&&!reads.some(y=>y.pid===x.pid));
  save(proof,'read-'+n+'.json',x);reads.push(x);
 }
 assert.deepEqual(reads[0].receipt,reads[1].receipt);
 assert.equal(sha(regular(path.join(dir,'verify.py'),files['verify.py'])),m.files['verify.py'][1]);
 const independent=child('python3',['-SIB',path.join(dir,'verify.py')],Buffer.from(reads[1].receipt.result.stdout));
 const outcome={schema:'lx.pure-port.offline-result/v1',case:m.case,source_runtime:'public-exact-v43-ode',
  material:m.material,state:'verified',...ids,guest_starts:starts,archive_reads:reads.length,
  read_pids:reads.map(n=>n.pid),stdout_bytes:raw.length,stdout_sha256:result.stdout_sha256,
  fuel_used:t.fuel_used,independent,old_linux_38_additions:0,formal_sites_calls:0};
 save(proof,'terminal.json',outcome);console.log(JSON.stringify(outcome));
}
const [mode,...args]=process.argv.slice(2);
if(mode==='run'){
 assert.equal(args.length,4,'run SOURCE_ANCHOR EXACT_V43_MEDIA FROZEN_CASE NEW_PROOF');
 await run(...args.map(x=>path.resolve(x)));
}else{
 assert.equal(mode,'--read');assert.equal(args.length,5);
 const [anchor,dir,job_id,expected_attempt_id,expected_runtime_build]=args;
 const read=await archiveReader(path.resolve(anchor));
 console.log(JSON.stringify({pid:process.pid,receipt:await read(path.resolve(dir),
   {job_id,expected_attempt_id,expected_runtime_build})}));
}
