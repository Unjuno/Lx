import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {fileURLToPath,pathToFileURL} from 'node:url';

const [runtime,zipPath,inputPath,journal,mode='verify']=process.argv.slice(2);
assert.ok(process.argv.length<=7 && runtime && zipPath && inputPath && journal && ['verify','run'].includes(mode));
assert.equal(process.version,'v24.24.0');
const hash=b=>createHash('sha256').update(b).digest('hex');
function read(file,cap){
    const st=fs.lstatSync(file);
    assert.ok(st.isFile() && st.size>0 && st.size<=cap,String(file));
    return fs.readFileSync(file);
}
function pin(file,digest,length){
    const bytes=read(file,length);
    assert.equal(bytes.length,length,String(file));
    assert.equal(hash(bytes),digest,String(file));
    return bytes;
}
const wasm=pin(path.join(runtime,'ode.wasm'),'fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096',27543386);
const zip=pin(zipPath,'f5117df147ff477e1b796249a3c28352ae3dd2e055eaf75b4b667a8063f803e9',14993179);
const loader=path.join(runtime,'loader.mjs');
const loaderBytes=pin(loader,'4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5',6570);
const shim=path.join(runtime,'shim/dist');
assert.equal(hash(JSON.stringify(fs.readdirSync(shim).sort().map(name=>[name,hash(read(path.join(shim,name),65536))]))),
    '699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
pin(path.join(runtime,'shim/package.json'),'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c',1373);
const source=read(new URL('workload.py',import.meta.url),16384);
const oraclePath=fileURLToPath(new URL('verify_workload.py',import.meta.url));
const oracle=read(oraclePath,16384);
const input=read(inputPath,8192);
const inputText=input.toString('utf8');
assert.ok(Buffer.from(inputText).equals(input),'input is not UTF-8');
const inputCheck=spawnSync('python3',['-IB',oraclePath,inputPath,'--input-only'],{encoding:'utf8',timeout:5000,maxBuffer:4096});
assert.equal(inputCheck.status,0,inputCheck.stderr ?? String(inputCheck.error));
const caseIds=JSON.parse(inputCheck.stdout).case_ids;
assert.equal(hash(read(inputPath,8192)),hash(input),'input changed during validation');

// These are format checks on a byte-pinned module. Do not instantiate in preflight.
function leb(b,i){let n=0;for(let k=0;k<5;k++){assert.ok(i<b.length);const c=b[i++];n+=(c&127)*2**(7*k);if(c<128){assert.ok(n<=0xffffffff);return[n,i]}}throw Error('bad uleb')}
const sections=new Map();
for(let i=8;i<wasm.length;){const id=wasm[i++],[n,p]=leb(wasm,i);assert.ok(p+n<=wasm.length&&(!id||!sections.has(id)));if(id)sections.set(id,wasm.subarray(p,p+n));i=p+n;}
assert.ok(!sections.has(8));
assert.deepEqual(sections.get(5),Buffer.from([1,1,0x80,5,0x80,12]));
const module=new WebAssembly.Module(wasm);
const imports=WebAssembly.Module.imports(module);
assert.equal(hash(JSON.stringify(imports)),'5735fa86cd8745d1aedb7734c03d4b46e1e07e1ec89c7acc65b84977ba63d7ed');
assert.deepEqual(WebAssembly.Module.exports(module).map(x=>[x.name,x.kind]),[['memory','memory'],['_start','function'],['__l1_remaining','global']]);
assert.throws(()=>fs.lstatSync(journal),{code:'ENOENT'});
globalThis.fetch=()=>{throw Error('offline');};
let instances=0;
WebAssembly.Instance=new Proxy(WebAssembly.Instance,{construct(t,a){assert.equal(mode,'run');assert.equal(++instances,1);return Reflect.construct(t,a);}});
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const run=createWasiRunner(module,zip,new Uint8Array(0),Object.fromEntries([['matplotlibrc',[0,0]],
    ...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]));
assert.equal(instances,0);
const id={profile:'public-v38-parameterized-integration',wasm:hash(wasm),zip:hash(zip),loader:hash(loaderBytes),
    source:hash(source),oracle:hash(oracle),input:hash(input),case_ids:caseIds,fuel_cap:650000000,
    memory_max_mib:96,stdout_cap:4000,stderr_cap:2000};
if(mode==='verify'){
    console.log(JSON.stringify({...id,state:'preflight',admitted:true,instances}));
    process.exit(0);
}
function sync(dir){
    const fd=fs.openSync(dir,'r');
    try{fs.fsyncSync(fd);}finally{fs.closeSync(fd);}
}
fs.mkdirSync(journal,{mode:0o700});
sync(path.dirname(journal));
function save(name,record){
    const fd=fs.openSync(path.join(journal,name),'wx',0o600);
    try{fs.writeFileSync(fd,JSON.stringify(record)+'\n');fs.fsyncSync(fd);}finally{fs.closeSync(fd);}
    sync(journal);
}
save('started.json',{...id,state:'pending_or_started',utc:new Date().toISOString()});
const stamp=performance.now();
let out,oracleResult,err,failures=[],verified=false,guestElapsed;
try{
    out=run(source.toString('utf8'),{fuel:id.fuel_cap,workspaceFiles:[{name:'workload.json',content:inputText}]});
    guestElapsed=performance.now()-stamp;
    assert.equal(instances,1);
    if(out.exit_code===2 && out.termination===null && Buffer.byteLength(out.stdout)<=id.stdout_cap){
        const failed=JSON.parse(out.stdout);
        assert.equal(failed.outcome,'failed');
        failures=failed.cases.filter(row=>row.state==='failed');
        assert.ok(failures.length>0);
        throw Error('solver did not certify: '+failures.map(x=>x.id+':'+x.reason).join(', '));
    }
    assert.equal(out.exit_code,0);
    assert.equal(out.termination,null);
    assert.equal(out.stderr,'');
    assert.ok(Buffer.byteLength(out.stdout)<=id.stdout_cap && Number.isInteger(out.fuel_used) && out.fuel_used>0 && out.fuel_used<=id.fuel_cap);
    assert.equal(hash(read(inputPath,8192)),hash(input),'input changed before numerical check');
    assert.equal(hash(read(oraclePath,16384)),hash(oracle),'oracle changed before numerical check');
    const q=spawnSync('python3',['-IB',oraclePath,inputPath],{input:out.stdout,encoding:'utf8',timeout:15000,maxBuffer:16384});
    assert.equal(q.status,0,q.stderr ?? String(q.error));
    oracleResult=JSON.parse(q.stdout);
    assert.deepEqual(oracleResult.cases.map(c=>c.id),caseIds);
    verified=true;
}catch(e){err=String(e).slice(0,500);}
const record={...id,state:'terminal',utc:new Date().toISOString(),instances,verified,guest_elapsed_ms:guestElapsed,
    total_elapsed_ms:performance.now()-stamp,error:err,failures,oracle_result:oracleResult,...out};
save('terminal.json',record);
console.log(JSON.stringify(record));
if(!verified)process.exitCode=1;
