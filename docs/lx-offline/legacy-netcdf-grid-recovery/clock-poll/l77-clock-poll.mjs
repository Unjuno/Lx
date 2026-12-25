// Fixed L77 local clock-only Preview1 poll subset. No descriptor, path, socket, or guest shared-memory access.
// WASI snapshot-01: subscription48 bytes, event32 bytes, nevents u32. Full poll is not implemented.
export const POLL_REASONS=Object.freeze(['poll_count','poll_buffer','poll_overlap','poll_type_fd_read','poll_type_fd_write','poll_type_unknown','poll_clock','poll_flags','poll_clock_value','poll_timeout_cap','poll_budget','poll_clock_rollback','poll_stall','poll_memory_changed']);
export const POLL_CAPS=Object.freeze({perCallNs:100000000n,aggregateNs:500000000n,maxAttempts:32,maxIterationsPerCall:1000000,maxIterationsTotal:4000000,maxPausesPerCall:128,maxPausesTotal:512,pauseSliceNs:2000000n});
const U64=(1n<<64n)-1n,MIN=(...x)=>x.reduce((a,b)=>a<b?a:b);
const isTime=x=>typeof x==='bigint'&&x>=0n&&x<=U64;
const readMono=()=>{const x=performance.now();return Number.isFinite(x)&&x>=0?BigInt(Math.round(x*1000000)):null};
const readReal=()=>{const x=Date.now();return Number.isSafeInteger(x)&&x>=0?BigInt(x)*1000000n:null};
// Optional host-private wait buffer, never exported or shared with guest; browser without SAB
// or unavailable Atomics.wait falls back to finite iteration + actual monotonic deadline guards.
function makeHostPause(){
 let word=null;
 try{if(typeof SharedArrayBuffer==='function'&&typeof Atomics==='object'&&typeof Atomics.wait==='function')word=new Int32Array(new SharedArrayBuffer(4))}catch{}
 return ns=>{if(word===null)return false;try{Atomics.wait(word,0,0,Number(ns)/1000000);return true}catch{word=null;return false}};
}
function ranges(buffer,i,o,n){
 if(!(buffer instanceof ArrayBuffer))return false;
 const ok=(p,z,a)=>Number.isSafeInteger(p)&&p>=0&&p%a===0&&p<=buffer.byteLength&&z<=buffer.byteLength-p;
 return ok(i,48,8)&&ok(o,32,8)&&ok(n,4,4);
}
const overlaps=(a,al,b,bl)=>a<b+bl&&b<a+al;
export function makeL77ClockPoll(memory,deny,options={}){
 // Only synthetic tests may inject clocks/pause; fixed actual host passes no options.
 const mono=options.monotonicNow??readMono,real=options.realtimeNow??readReal,pause=options.pause??makeHostPause();
 let attempts=0,spent=0n,iterations=0,pauses=0,requestedTotal=0n,lastMonoSeen=null;
 const fail=r=>deny(r); // exact caller supplies existing deny('poll_oneoff',76,reason).
 const getTime=f=>{try{const x=f();return isTime(x)?x:null}catch{return null}};
 return (inPtr,outPtr,nsubs,neventsPtr)=>{
  if(++attempts>POLL_CAPS.maxAttempts)return fail('poll_budget');
  if(nsubs!==1)return fail('poll_count');
  let b;try{b=memory()}catch{return fail('poll_buffer')}
  if(!ranges(b,inPtr,outPtr,neventsPtr))return fail('poll_buffer');
  if(overlaps(inPtr,48,outPtr,32)||overlaps(inPtr,48,neventsPtr,4)||overlaps(outPtr,32,neventsPtr,4))return fail('poll_overlap');
  const v=new DataView(b),type=v.getUint8(inPtr+8);
  if(type!==0)return fail(type===1?'poll_type_fd_read':type===2?'poll_type_fd_write':'poll_type_unknown');
  const id=v.getUint32(inPtr+16,true),flags=v.getUint16(inPtr+40,true);
  if(id!==0&&id!==1)return fail('poll_clock');
  if(flags!==0&&flags!==1)return fail('poll_flags');
  const userdata=v.getBigUint64(inPtr,true),timeout=v.getBigUint64(inPtr+24,true);
  // precision is optional extra coalescing time; this narrow subset adds no coalescing delay.
  v.getBigUint64(inPtr+32,true);
  const startMono=getTime(mono),startClock=id===1?startMono:getTime(real);
  if(startMono===null||startClock===null)return fail('poll_clock_value');
  if(lastMonoSeen!==null&&startMono<lastMonoSeen){spent=POLL_CAPS.aggregateNs;return fail('poll_clock_rollback')}
  lastMonoSeen=startMono;
  const deadline=flags===1?timeout:startClock+timeout;
  if(deadline>U64)return fail('poll_clock_value');
  const commit=()=>{
   let current;try{current=memory()}catch{return fail('poll_memory_changed')}
   if(current!==b||!ranges(current,inPtr,outPtr,neventsPtr))return fail('poll_memory_changed');
   // Stage the complete clock event before any writes. No fd payload; zero padding.
   const event=new Uint8Array(32),ev=new DataView(event.buffer);
   ev.setBigUint64(0,userdata,true);ev.setUint16(8,0,true);ev.setUint8(10,0);
   new Uint8Array(b,outPtr,32).set(event);v.setUint32(neventsPtr,1,true);
   return 0;
  };
  if(deadline<=startClock)return commit(); // actual clock value already reached target
  const delta=deadline-startClock;
  if(delta>POLL_CAPS.perCallNs)return fail('poll_timeout_cap');
  const remaining=POLL_CAPS.aggregateNs-spent;
  if(delta>remaining)return fail('poll_budget');
  const reserve=MIN(POLL_CAPS.perCallNs,remaining),before=spent;
  // Reserve the monitored wait budget; only release unused portion after trustworthy elapsed time.
  spent+=reserve;
  let priorMono=startMono,priorClock=startClock,requested=0n,localPauses=0;
  for(let k=0;k<POLL_CAPS.maxIterationsPerCall;k++){
   if(++iterations>POLL_CAPS.maxIterationsTotal)return fail('poll_stall');
   const m=getTime(mono);
   if(m===null){spent=POLL_CAPS.aggregateNs;return fail('poll_clock_value')}
   if(m<priorMono){spent=POLL_CAPS.aggregateNs;return fail('poll_clock_rollback')}
   priorMono=m;lastMonoSeen=m;
   const elapsed=m-startMono;
   if(elapsed>reserve){spent=POLL_CAPS.aggregateNs;return fail('poll_budget')}
   const now=id===1?m:getTime(real);
   if(now===null){spent=POLL_CAPS.aggregateNs;return fail('poll_clock_value')}
   if(id===0&&now<priorClock){spent=POLL_CAPS.aggregateNs;return fail('poll_clock_rollback')}
   priorClock=now;
   if(now>=deadline){spent=before+elapsed;return commit()}
   if(elapsed===reserve)return fail('poll_budget');
   // Requesting waits is bounded independently of the monotonic samples (also catches stall).
   const step=MIN(deadline-now,reserve-elapsed,reserve-requested,POLL_CAPS.aggregateNs-requestedTotal,POLL_CAPS.pauseSliceNs);
   if(step<=0n)return fail(requestedTotal>=POLL_CAPS.aggregateNs?'poll_budget':'poll_stall');
   if(localPauses>=POLL_CAPS.maxPausesPerCall||pauses>=POLL_CAPS.maxPausesTotal)return fail('poll_stall');
   let slept=false;try{slept=pause(step)===true}catch{}
   if(slept){requested+=step;requestedTotal+=step;localPauses++;pauses++;}
  }
  return fail('poll_stall');
 };
}
