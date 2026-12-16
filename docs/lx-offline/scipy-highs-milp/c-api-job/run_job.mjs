import { createHash } from "node:crypto";
import { closeSync, existsSync, fsyncSync, mkdirSync, openSync, readFileSync, readSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";
import { isMainThread, parentPort, Worker, workerData } from "node:worker_threads";

import { boundedStdin, MAX_WIRE } from "./stdin.mjs";
const WASM="fa1cddafa25f2c610c376f142ad50513520e096dbc80972b6a4ec51720f49d28", SIZE=7705461;
const LP="bf813cecb6ff986bbde09c1dca383d654c22f13178fb79ba8bf34691519cf706";
const MILP="d43e958d413371ae0db8fd07f352dc1f41481d8209f273049a7b08cd03fc8f67";
const FRAMES={
  [LP]:"e40d653fff1e96cb0a0faafd502ec6c42cb78386c41723577d26b06840cc7d81",
  [MILP]:"b4693aecc3bbd50444c5d7d7ccd39bb26954a00714011978508955690c94d747",
};
const FUEL=650000000, DEADLINE=20000, MAX_MEMORY=96*1024*1024;
const NAMES="clock_time_get fd_close fd_fdstat_get fd_fdstat_set_flags fd_prestat_dir_name fd_prestat_get fd_read fd_seek fd_write proc_exit sched_yield".split(" ").sort();
const PROOF_FILES={
  "c-api-job/model.py":"c61e676b42aa9ed4ff8320e56d8ac02a6cd8114caafbf95f3605dcd0844ad735",
  "c-api-job/stdin.mjs":"59eff6c9fcedb5c415be24013ee1e1b319e0bb2628dee17b40a57351d9378150",
  "lx-job/job.py":"1c2636987a155bcaf0c09758b3f4a23d0ead27c55ed9b95acc979b8586e77353",
  "lx-job/verify_result.py":"8e31d5269d70c17c7bf3c5a503fb1b93cf412f84010ac315eae060864b7f8344",
  "lx-job/freight-lp.json":"bf813cecb6ff986bbde09c1dca383d654c22f13178fb79ba8bf34691519cf706",
  "lx-job/freight-milp.json":"d43e958d413371ae0db8fd07f352dc1f41481d8209f273049a7b08cd03fc8f67",
  "lx-job/freight-lp.certificate.json":"254e51da7f3485d16e4cf5b829e88b97848dab357c5ac1796826b952a54f4476",
  "lx-job/freight-milp.certificate.json":"c8c244ad88516da8ad1cb439f6c3364e0a912d15e7f621ba27b29f3a16ec87bc",
};
const SCRIPT=fileURLToPath(import.meta.url);
const ROOT=resolve(dirname(SCRIPT),"..");
const hash=(x)=>createHash("sha256").update(x).digest("hex");
const assert=(ok,msg)=>{if(!ok)throw Error(msg);};

function admit(path) {
  const buf=readFileSync(path);
  assert(buf.length===SIZE&&hash(buf)===WASM,"artifact pin mismatch");
  let i=8, memory=0;
  assert(buf.readUInt32LE(0)===0x6d736100&&buf.readUInt32LE(4)===1,"wasm header");
  function uleb(end) {
    let v=0, k=0;
    while(i<end&&k<=28) {
      const b=buf[i++]; v+=(b&127)*2**k;
      if(b<128) { assert(v<=0xffffffff,"uleb width"); return v; }
      k+=7;
    }
    throw Error("bad uleb");
  }
  while(i<buf.length) {
    const id=buf[i++], n=uleb(buf.length), end=i+n;
    assert(end<=buf.length&&id!==8,"start section or invalid bounds");
    if(id===5) {
      ++memory;
      assert(uleb(end)===1&&uleb(end)===1&&uleb(end)===20&&uleb(end)===1536&&i===end,
        "must have one private 20/1536-page memory");
    }
    i=end;
  }
  assert(memory===1,"expected one memory section");
  const mod=new WebAssembly.Module(buf);
  const imports=WebAssembly.Module.imports(mod);
  assert(imports.every(x=>x.module==="wasi_snapshot_preview1"&&x.kind==="function")&&
    JSON.stringify(imports.map(x=>x.name).sort())===JSON.stringify(NAMES),"unexpected imports");
  const exports=WebAssembly.Module.exports(mod).map(x=>x.name+":"+x.kind).sort();
  assert(JSON.stringify(exports)===JSON.stringify(["__l1_remaining:global","_start:function","memory:memory"]),
    "unexpected exports");
  return mod;
}

class ProcExit extends Error { constructor(code){super("proc_exit");this.code=code>>>0;} }
function host(getBuffer,frame) {
  const BADF=8, FAULT=21, INVAL=28, SPIPE=70, NOTCAPABLE=76;
  const streams={1:[],2:[]}, totals={1:0,2:0};
  const limits={1:4000,2:2000};
  const started=process.hrtime.bigint();
  const realtime=BigInt(Date.now())*1000000n;
  const view=()=>new DataView(getBuffer());
  const ok=(ptr,n)=>Number.isInteger(ptr)&&ptr>=0&&n>=0&&ptr<=getBuffer().byteLength-n;
  const std=(fd)=>fd===0||fd===1||fd===2;
  const imports={
    clock_time_get(id,_precision,out) {
      if (id!==0&&id!==1) return INVAL;
      if(!ok(out,8)) return FAULT;
      const now=process.hrtime.bigint();
      view().setBigUint64(out,id===0?realtime+now-started:now,true);
      return 0;
    },
    fd_close(fd) { return std(fd)?0:BADF; },
    fd_fdstat_get(fd,out) {
      if(!std(fd))return BADF;
      if(!ok(out,24))return FAULT;
      new Uint8Array(getBuffer(),out,24).fill(0);
      const d=view(); d.setUint8(out,2);
      d.setBigUint64(out+8,fd===0?2n:64n,true);
      return 0;
    },
    fd_fdstat_set_flags(fd,flags) { return !std(fd)?BADF:flags===0?0:NOTCAPABLE; },
    fd_prestat_dir_name() { return BADF; },
    fd_prestat_get() { return BADF; },
    fd_read: boundedStdin(frame,getBuffer),
    fd_seek(fd) { return std(fd)?SPIPE:BADF; },
    fd_write(fd,iov,count,out) {
      if(fd!==1&&fd!==2)return BADF;
      if(!Number.isInteger(count)||count<0||count>1024||!ok(iov,count*8)||!ok(out,4))return FAULT;
      let n=0;
      const d=view(), ranges=[];
      for(let i=0;i<count;++i) {
        const ptr=d.getUint32(iov+i*8,true), len=d.getUint32(iov+i*8+4,true);
        if(!ok(ptr,len))return FAULT;
        n+=len;
        if(n>limits[fd]-totals[fd])throw Error("output cap");
        ranges.push([ptr,len]);
      }
      for(const [ptr,len] of ranges) streams[fd].push(Buffer.from(new Uint8Array(getBuffer(),ptr,len)));
      totals[fd]+=n; d.setUint32(out,n,true);return 0;
    },
    proc_exit(code){ throw new ProcExit(code); },
    sched_yield(){ return 0; },
  };
  return {imports,output:()=>[Buffer.concat(streams[1]),Buffer.concat(streams[2])]};
}

function hostTest() {
  const mem=new ArrayBuffer(8192), d=new DataView(mem);
  const h=host(()=>mem,new Uint8Array(84)), g=h.imports;
  assert(JSON.stringify(Object.keys(g).sort())===JSON.stringify(NAMES),"wrong host capability set");
  assert(g.fd_prestat_get(3,0)===8&&g.fd_prestat_dir_name(3,0,1)===8,"preopens not denied");
  assert(g.fd_read(0,0,0,4)===0&&d.getUint32(4,true)===0,"stdin not EOF");
  assert(g.fd_write(3,0,0,4)===8&&g.fd_write(1,8191,1,4)===21,"fd/ptr guard");
  d.setUint32(0,100,true); d.setUint32(4,4001,true);
  let failed=false; try{g.fd_write(1,0,1,8);}catch(e){failed=e.message==="output cap";}
  assert(failed&&h.output()[0].length===0,"cap must reject atomically");
  d.setUint32(4,2,true);new Uint8Array(mem,100,2).set([111,107]);
  assert(g.fd_write(1,0,1,8)===0&&h.output()[0].toString()==="ok","bounded fd write");
}

function readBounded(path,max) {
  const fd=openSync(path,"r"), buf=Buffer.alloc(max+1);
  let n=0;
  try {
    while(n<=max) {const k=readSync(fd,buf,n,max+1-n,null); if(!k)break; n+=k;}
  } finally {closeSync(fd);}
  assert(n>0&&n<=max,"file outside read budget");
  return buf.subarray(0,n);
}
function python(args,input) {
  const r=spawnSync("python3",["-BI",...args],{input,timeout:5000,maxBuffer:524288,
    env:{PATH:process.env.PATH,LC_ALL:"C"}});
  assert(r.status===0&&!r.error&&r.stderr.length===0,"host model/certificate refusal");
  return r.stdout;
}
function pack(raw,certificate) {
  for(const [f,sha] of Object.entries(PROOF_FILES)) assert(hash(readFileSync(resolve(ROOT,f)))===sha,"data dependency pin "+f);
  const f=resolve(ROOT,"c-api-job/model.py");
  return JSON.parse(python(["-c",`
import base64, hashlib, importlib.util, json, sys
from decimal import Decimal
spec=importlib.util.spec_from_file_location("bounded_highs",sys.argv[1])
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
raw,proof=map(base64.b64decode,json.load(sys.stdin))
frame=m.pack(raw)
bound=None; has_proof=bool(proof)
if proof:
 p=json.loads(proof,parse_float=Decimal,parse_constant=m.cert.bad_constant,object_pairs_hook=m.cert.unique)
 bound=m.cert.check_proof(m.cert.load_model(raw),p,hashlib.sha256(raw).hexdigest())
print(json.dumps({"frame":base64.b64encode(frame).decode(),"lower":str(bound) if bound is not None else None,"has_proof":has_proof}))
`,f],JSON.stringify([raw.toString("base64"),certificate?.toString("base64")??""])).toString());
}
function verifyOutput(dir,certificate) {
  const cmd=[resolve(ROOT,"c-api-job/model.py"),resolve(dir,"model.json"),"--stdout",resolve(dir,"stdout.jsonl")];
  if(certificate)cmd.push("--certificate",resolve(dir,"certificate.json"));
  return JSON.parse(python(cmd).toString());
}

function flushWrite(file,buf) {
  const fd=openSync(file,"wx");
  try { writeFileSync(fd,buf);fsyncSync(fd); } finally {closeSync(fd);}
}
function durable(dir,f,body){
  flushWrite(resolve(dir,f),JSON.stringify(body)+"\n");
  const fd=openSync(dir,"r");
  try{fsyncSync(fd);}finally{closeSync(fd);}
}

if(!isMainThread) {
  const mod=admit(workerData.wasm);
  let instance;
  const frame=Buffer.from(workerData.frame);
  assert(hash(frame)===workerData.frameHash&&frame.length<=MAX_WIRE,"worker frame pin mismatch");
  const h=host(()=>instance.exports.memory.buffer,frame);
  let exit=null, error=null, remaining=null, linearBytes=null, instances=0;
  try {
    instance=new WebAssembly.Instance(mod,{wasi_snapshot_preview1:h.imports});
    instances=1;
    instance.exports.__l1_remaining.value=FUEL;
    try { instance.exports._start();exit=0; }
    catch(e) { if(e instanceof ProcExit) exit=e.code; else throw e; }
  } catch(e) { error=String(e); }
  if(instance) {
    remaining=instance.exports.__l1_remaining.value;
    linearBytes=instance.exports.memory.buffer.byteLength;
  }
  const [stdout,stderr]=h.output();
  parentPort.postMessage({instances,exit,error,remaining,linearBytes,stdout,stderr});
} else {
  const [wasmArg,mode,modelPath,certPath,journalArg]=process.argv.slice(2);
  const negative=mode==="verify-negative"||mode==="run-negative";
  const execute=mode==="run"||mode==="run-negative";
  assert(wasmArg&&["verify","run","verify-negative","run-negative"].includes(mode)&&modelPath&&certPath&&
    process.argv.length===(execute?7:6)&&Boolean(journalArg)===execute,
    "usage: node run_job.mjs WASM verify|run|verify-negative|run-negative MODEL CERT_OR_DASH [FRESH_JOURNAL]");
  assert(process.versions.node==="24.24.0","unexpected Node version");
  const wasm=resolve(wasmArg); admit(wasm); hostTest();
  if(execute)assert(!existsSync(journalArg),"fresh journal required; never replay");
  const raw=readBounded(modelPath,32768), modelHash=hash(raw);
  const certificate=certPath==="-"?null:readBounded(certPath,131072);
  const packed=pack(raw,certificate), frame=Buffer.from(packed.frame,"base64");
  assert(frame.length>=84&&frame.length<=MAX_WIRE&&frame.subarray(0,4).toString()==="LXH1"&&
    frame.subarray(20,84).toString()===modelHash,"model-to-frame identity or size mismatch");
  if(FRAMES[modelHash])assert(hash(frame)===FRAMES[modelHash],"known frame pin changed");
  if(negative) {
    assert(modelHash===LP&&certificate===null,"negative mode requires exact known LP source and no certificate");
    frame.writeUInt32LE(1,16); // fixed test-only corruption of the reserved field
  }
  const frameHash=hash(frame), header={artifact:WASM,model_sha256:modelHash,frame_sha256:frameHash,frame_bytes:frame.length,
    proof_sha256:certificate?hash(certificate):null,certified_lower_bound:packed.lower,negative};
  if(!execute) {
    console.log(JSON.stringify({...header,imports:NAMES.length,memory_max:MAX_MEMORY,instances:0}));
  } else {
    const dir=resolve(journalArg); mkdirSync(dir,{mode:0o700});
    const start={...header,launcher_sha256:hash(readFileSync(SCRIPT)),utc:new Date().toISOString(),
      deadline_ms:DEADLINE,fuel:FUEL,memory_max:MAX_MEMORY,max_stdout:4000,max_stderr:2000};
    flushWrite(resolve(dir,"model.json"),raw);flushWrite(resolve(dir,"frame.bin"),frame);
    if(certificate)flushWrite(resolve(dir,"certificate.json"),certificate);
    durable(dir,"started.json",start);
    const t0=performance.now();
    let r=null, err=null, timeout=false, verified=null;
    try {
      r=await new Promise((res,rej)=>{
        const worker=new Worker(new URL(import.meta.url),{workerData:{wasm,frame,frameHash},
          resourceLimits:{maxOldGenerationSizeMb:64}});
        const timer=setTimeout(()=>{timeout=true;worker.terminate().then(()=>rej(Error("wall time")));},DEADLINE);
        worker.once("message",x=>{clearTimeout(timer);res(x);});
        worker.once("error",e=>{clearTimeout(timer);rej(e);});
        worker.once("exit",x=>{clearTimeout(timer);rej(Error("worker exited without a receipt: "+x));});
      });
      const stdout=Buffer.from(r.stdout),stderr=Buffer.from(r.stderr);
      flushWrite(resolve(dir,"stdout.jsonl"),stdout);flushWrite(resolve(dir,"stderr.log"),stderr);
      assert(r.instances===1&&r.error===null&&Number.isInteger(r.remaining)&&r.remaining>=0&&r.remaining<FUEL&&
        r.linearBytes<=MAX_MEMORY,"guest limits or failure");
      if(negative) {
        assert(r.exit===2&&stdout.length===0&&stderr.toString()==="invalid bounded sparse model\n","invalid frame not refused");
        verified={invalid_frame_rejected:true};
      } else {
        assert(r.exit===0&&stderr.length===0,"unexpected guest exit/stderr");
        verified=verifyOutput(dir,certificate);
        assert(verified.problem_sha256===modelHash&&
          (certificate?(verified.optimal||verified.infeasible):verified.feasible),"result not independently verified");
      }
    } catch(e) {err=String(e);}
    const out={state:err?(r?"failed":"uncertain"):"pass",err,timeout,
      instances:r?.instances??null,exit:r?.exit??null,guest_error:r?.error??null,
      elapsed_ms:performance.now()-t0,fuel_used:r?.remaining!=null?FUEL-r.remaining:null,
      linear_bytes:r?.linearBytes??null,utc:new Date().toISOString(),verified,
      started_sha256:hash(readFileSync(resolve(dir,"started.json")))};
    if(r) {out.stdout_sha256=hash(Buffer.from(r.stdout));out.stderr_sha256=hash(Buffer.from(r.stderr));}
    durable(dir,"terminal.json",out);console.log(JSON.stringify(out));if(err)process.exitCode=1;
  }
}
