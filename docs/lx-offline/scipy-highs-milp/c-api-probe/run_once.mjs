import { createHash } from "node:crypto";
import { closeSync, existsSync, fsyncSync, mkdirSync, openSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";
import { isMainThread, parentPort, Worker, workerData } from "node:worker_threads";

const WASM="6cf575a871ac5a6c8b94b48d38e17af42e357dbd59e23306883021bed46b1724", SIZE=7711069;
const HEADER="24bba6d4f6a492e2ee1a412922c5e1c2f10c174bd2a4c18af47c10c938668587";
const FUEL=650000000, DEADLINE=20000, MAX_MEMORY=96*1024*1024;
const NAMES="clock_time_get fd_close fd_fdstat_get fd_fdstat_set_flags fd_prestat_dir_name fd_prestat_get fd_read fd_seek fd_write proc_exit sched_yield".split(" ").sort();
const PROOF_FILES={
  "c-api-probe/fixture.py":"c6fd50e91c2f82e7976a68585ba531051b61939ff63beb4946b6d42bfd46309a",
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
function host(getBuffer) {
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
    fd_read(fd,_iov,_count,out) {
      if(fd!==0)return BADF;
      if(!ok(out,4))return FAULT;
      view().setUint32(out,0,true); return 0;
    },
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
  const h=host(()=>mem), g=h.imports;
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

function proof(args) {
  for(const [f,sha] of Object.entries(PROOF_FILES)) assert(hash(readFileSync(resolve(ROOT,f)))===sha,"proof file pin "+f);
  const r=spawnSync("python3",["-BI",resolve(ROOT,"c-api-probe/fixture.py"),...args],
    {timeout:5000,maxBuffer:32768,env:{PATH:process.env.PATH,LC_ALL:"C"}});
  assert(r.status===0&&r.stderr.length===0,"independent certificate verification failed");
  return r.stdout;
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
  const h=host(()=>instance.exports.memory.buffer);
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
  const [wasmArg,mode="verify",journalArg]=process.argv.slice(2);
  assert(wasmArg&&["verify","run"].includes(mode)&&process.argv.length<6,
    "usage: node run_once.mjs FILE.wasm verify | run FRESH_JOURNAL");
  assert(process.versions.node==="24.24.0","unexpected Node version");
  const wasm=resolve(wasmArg); admit(wasm); hostTest();
  assert(hash(proof([]))===HEADER,"independently certified fixture differs");
  if(mode==="verify") {
    assert(!journalArg,"verify mode does not create a journal");
    console.log(JSON.stringify({artifact:WASM,imports:NAMES.length,header:HEADER,memory_max:MAX_MEMORY,instances:0}));
  } else {
    assert(journalArg&&!existsSync(journalArg),"fresh journal required; never replay");
    const dir=resolve(journalArg); mkdirSync(dir,{mode:0o700});
    const start={artifact:WASM,launcher_sha256:hash(readFileSync(SCRIPT)),utc:new Date().toISOString(),
      deadline_ms:DEADLINE,fuel:FUEL,memory_max:MAX_MEMORY,max_stdout:4000,max_stderr:2000};
    durable(dir,"started.json",start);
    const t0=performance.now();
    let r=null, err=null, timeout=false, verified=null;
    try {
      r=await new Promise((res,rej)=>{
        const worker=new Worker(new URL(import.meta.url),{workerData:{wasm},resourceLimits:{maxOldGenerationSizeMb:64}});
        const timer=setTimeout(()=>{timeout=true;worker.terminate().then(()=>rej(Error("wall time")));},DEADLINE);
        worker.once("message",x=>{clearTimeout(timer);res(x);});
        worker.once("error",e=>{clearTimeout(timer);rej(e);});
        worker.once("exit",x=>{clearTimeout(timer);rej(Error("worker exited without a receipt: "+x));});
      });
      const stdout=Buffer.from(r.stdout),stderr=Buffer.from(r.stderr);
      flushWrite(resolve(dir,"stdout.jsonl"),stdout);flushWrite(resolve(dir,"stderr.log"),stderr);
      assert(r.instances===1&&r.exit===0&&r.error===null&&stderr.length===0&&
        Number.isInteger(r.remaining)&&r.remaining>=0&&r.remaining<FUEL&&r.linearBytes<=MAX_MEMORY,
        "guest did not pass");
      verified=JSON.parse(proof(["--verify",resolve(dir,"stdout.jsonl")]).toString());
      assert(verified.lp?.certified_optimum==="18457/21"&&verified.milp?.certified_optimum==="898",
        "wrong certificate result");
    } catch(e) { err=String(e); }
    const out={state:err?(r?"failed":"uncertain"):"pass",err,timeout,
      instances:r?.instances??null,exit:r?.exit??null,guest_error:r?.error??null,
      elapsed_ms:performance.now()-t0,fuel_used:r?.remaining!=null?FUEL-r.remaining:null,
      linear_bytes:r?.linearBytes??null,utc:new Date().toISOString(),verified,
      started_sha256:hash(readFileSync(resolve(dir,"started.json")))};
    if(r) {out.stdout_sha256=hash(Buffer.from(r.stdout));out.stderr_sha256=hash(Buffer.from(r.stderr));}
    durable(dir,"terminal.json",out);console.log(JSON.stringify(out));if(err)process.exitCode=1;
  }
}
