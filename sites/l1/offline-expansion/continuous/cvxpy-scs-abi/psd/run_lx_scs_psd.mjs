// Offline LX WASI guest; --run is required to instantiate. One new journal only.
// node run_lx_scs_psd.mjs WASM STDLIB_ZIP PROJECT_ZIP LOADER_DIR PLOT_DIR NEW_JOURNAL [--run]
import {createHash} from 'node:crypto';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const pins = {
  wasm:'4a76f5e9862181693f481de292160c77eb2994512e7f75c970895f854cdd2ff8',
  stdlib:'3289ffc0378051d94210b8e4cdcc06ab7a3224b13088ac838d9c5fd54b5af29d',
  project:'ff3a57a55902af92e16b5a746c502f34812b79569f98f3b06facddc509807764',
  code:'13b0a1bee48f5e8cf567f675dcb4e2c25af7ad3d0a400ab92e095378120b7bea',
  fonts:'4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776',
  table:'16323419eb3ed4ea0850370bcfcc28f357ec7119effbb23b22701430c6584cf8',
  imports:'fc079c149639d7091ea84f471049a33fef6e27acbe407dce793c278ce447def3'
};
const shims = {
  "site-wasi-runtime.mjs": "4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5",
  "shim/dist/debug.js": "a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328",
  "shim/dist/fd.js": "9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c",
  "shim/dist/fs_mem.js": "85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324",
  "shim/dist/fs_opfs.js": "4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869",
  "shim/dist/index.js": "7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605",
  "shim/dist/strace.js": "ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be",
  "shim/dist/wasi.js": "168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa",
  "shim/dist/wasi_defs.js": "0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194",
  "shim/package.json": "4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c"
};
const hash=b=>createHash('sha256').update(b).digest('hex');
const pinned=(path,sha)=>{
  const b=readFileSync(path); assert.equal(hash(b),sha); return b;
};
const [w,z,p,l,a,j,flag,...extra]=process.argv.slice(2);
assert.ok(w&&z&&p&&l&&a&&j&&(!flag||flag==='--run')&&!extra.length);
for(const [f,h] of Object.entries(shims)) pinned(resolve(l,f),h);
const binary=pinned(w,pins.wasm), lib=pinned(z,pins.stdlib), project=pinned(p,pins.project);
const fonts=pinned(resolve(a,'fonts.raw'),pins.fonts);
const table=JSON.parse(readFileSync(resolve(a,'runtime-archive.json'))).paths;
assert.equal(hash(JSON.stringify(table)),pins.table);
const py=fileURLToPath(new URL('./cvxpy_scs_psd.py',import.meta.url));
const code=readFileSync(py,'utf8');
assert.equal(hash(code),pins.code);
assert.ok(binary.length<32*1024*1024 && lib.length<32*1024*1024 &&
          project.length<=256*1024 && Buffer.byteLength(code)<=16*1024);
let ptr=8, memory;
const leb=()=>{
  let n=0;
  for(let shift=0;shift<35;shift+=7) {
    assert.ok(ptr<binary.length);const x=binary[ptr++];n+=2**shift*(x&127);
    if(x<128){assert.ok(n<=0xffffffff);return n;}
  }
  throw Error('bad section length');
};
while(ptr<binary.length) {
  const id=binary[ptr++], length=leb();
  assert.ok(ptr+length<=binary.length && id!==8);
  if(id===5) memory=binary.subarray(ptr,ptr+length);
  ptr+=length;
}
assert.deepEqual(memory,Buffer.from([1,1,0x80,5,0x80,12]));
const stamp={scope:'Offline LX shim; fixed real 2x2 CVXPY/SCS SDP; not Sites',pins,loader:shims['site-wasi-runtime.mjs'],
             node:process.version,linear_memory_mib:96,fuel_cap:650000000,stdout_cap:4000,stderr_cap:2000,
             module_bytes:binary.length,project_bytes:project.length};
if(!flag) {console.log(JSON.stringify(stamp));process.exit(0);}
mkdirSync(j,{mode:0o700});
const save=(name,obj)=>writeFileSync(resolve(j,name),JSON.stringify(obj,null,2)+'\n',{flag:'wx',mode:0o600});
save('lx-attempt.json',stamp);
const started=performance.now();
let result;
try {
  const compiled=new WebAssembly.Module(binary), imports=WebAssembly.Module.imports(compiled);
  assert.ok(imports.length===42 && imports.every(x=>x.module==='wasi_snapshot_preview1'&&x.kind==='function'));
  assert.equal(hash(imports.map(x=>x.name).sort().join(' ')),pins.imports);
  assert.deepEqual(WebAssembly.Module.exports(compiled).map(x=>[x.name,x.kind]),
                   [['memory','memory'],['_start','function'],['__l1_remaining','global']]);
  const {createWasiRunner}=await import(pathToFileURL(resolve(l,'site-wasi-runtime.mjs')).href);
  const run=createWasiRunner(compiled,lib,fonts,table);
  result=run(code,{fuel:stamp.fuel_cap,projectFiles:[{name:'project.zip',data:project}]});
} catch(error) {
  const detail=String(error.message??error).replaceAll(/\S*\/workspace\/\S*/g,'<private path>').slice(0,1600);
  const failed={...stamp,pass:false,phase:'runtime setup',calls:null,error:detail,
                elapsed_ms:performance.now()-started};
  save('lx-result.json',failed);
  console.log(JSON.stringify(failed));
  process.exit(1);
}
const receipt={...stamp,...result,elapsed_ms:performance.now()-started,stdout_sha256:hash(result.stdout),
               stdout_bytes:Buffer.byteLength(result.stdout),stderr_bytes:Buffer.byteLength(result.stderr),
               calls:1,pass:false};
try {
  assert.ok(result.exit_code===0&&result.termination===null);
  assert.ok(Number.isInteger(result.fuel_used)&&result.fuel_used>0&&result.fuel_used<=stamp.fuel_cap);
  const r=JSON.parse(result.stdout.trimEnd().split('\n').at(-1));
  assert.ok(r.solver==='SCS'&&r.backend==='sparse-direct-amd-qdldl'&&r.status==='optimal'&&
            Number.isInteger(r.iterations)&&r.iterations>0&&r.iterations<=2000);
  assert.deepEqual(r.cones,{exp:0,soc:[],psd:[2],p3d:[],zero:1,nonneg:0});
  const x=r.primal,d=r.psd_dual,l=r.eq_dual,t=r.value;
  assert.ok([x,d].every(m=>Array.isArray(m)&&m.length===2&&m.every(row=>Array.isArray(row)&&row.length===2)));
  assert.ok([...x.flat(),...d.flat(),l,t,r.max_error].every(Number.isFinite));
  const eig=m=>(m[0][0]+m[1][1]-Math.hypot(m[0][0]-m[1][1],2*m[0][1]))/2;
  const dot=x[0][0]*d[0][0]+x[0][1]*d[1][0]+x[1][0]*d[0][1]+x[1][1]*d[1][1];
  const errs=[...x.flat().map(z=>z-1),d[0][0]-1,d[1][1]-1,d[0][1]+1,d[1][0]+1,l+2,t-2,
              t-x[0][0]-x[1][1],Math.max(0,-eig(x),-eig(d)),dot,r.max_error];
  receipt.max_error=Math.max(...errs.map(Math.abs));
  assert.ok(receipt.max_error<=1e-6);
  receipt.report=r;
  receipt.pass=true;
} catch {receipt.reason='guest or independent certificate failed';}
save('lx-result.json',receipt);
console.log(JSON.stringify(receipt));
if(!receipt.pass) process.exitCode=1;
