// Original portable evidence oracle for the fixed legacy Optuna grid case.
// Pure byte/number verification only. No Optuna import, engine, filesystem or network.
// Public legacy fixture identity: recovery/linux-cpu/verify_linux_cpu.py line 23.
// The grid-proof wire below is NEW/PROPOSED; do not interpret old result bytes as this wire.
export const FIXTURE_SHA256='b8f3aea6bd198beab79df37aee5d386596b9dd156a53eb45113a258d1913c433';
export const LEGACY_OPTUNA_VERSION='4.3.0';
export const PROOF_CAP=8192;
const SCHEMA='lx.optuna-fixed-grid-proof/v1';
const ck=(v,m)=>{if(!v)throw new Error(m)};
const exact=(x,ks)=>x!==null&&typeof x==='object'&&!Array.isArray(x)&&
 (Object.getPrototypeOf(x)===Object.prototype||Object.getPrototypeOf(x)===null)&&
 Reflect.ownKeys(x).length===ks.length&&ks.every(k=>Object.hasOwn(x,k)&&Object.getOwnPropertyDescriptor(x,k).enumerable&&'value' in Object.getOwnPropertyDescriptor(x,k));
const integer=x=>Number.isSafeInteger(x)&&!Object.is(x,-0);
const finite=x=>typeof x==='number'&&Number.isFinite(x)&&!Object.is(x,-0);
const version=x=>typeof x==='string'&&x.length<=32&&/^(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})(?![\s\S])/.test(x);
const bareMetric=m=>exact(m,['trial_count','best_value','best_x','optuna_version'])&&
 integer(m.trial_count)&&m.trial_count===4&&finite(m.best_value)&&m.best_value===0&&
 integer(m.best_x)&&m.best_x===2&&version(m.optuna_version);
export function validateOptunaGridMetric(m){return m===null||bareMetric(m)}
export function canonicalOptunaGridMetric(m){
 ck(validateOptunaGridMetric(m),'metric shape');
 return m===null?null:{trial_count:m.trial_count,best_value:m.best_value,best_x:m.best_x,optuna_version:m.optuna_version};
}
function proofObject(z){
 ck(exact(z,['schema','fixture_sha256','optuna_version','sampler','seed','direction','trials','best_value','best_params']),'proof roster');
 ck(z.schema===SCHEMA&&z.fixture_sha256===FIXTURE_SHA256&&version(z.optuna_version),'proof identity/version');
 ck(z.sampler==='GridSampler'&&z.seed===4&&z.direction==='minimize','fixed sampler/seed/direction');
 ck(Array.isArray(z.trials)&&z.trials.length===4,'trial count');
 const visited=new Set(),rows=[];
 for(let i=0;i<4;i++){
  const t=z.trials[i];ck(exact(t,['number','state','params','value'])&&integer(t.number)&&t.number===i&&t.state==='COMPLETE','trial identity/state');
  ck(exact(t.params,['x'])&&integer(t.params.x)&&t.params.x>=0&&t.params.x<=3&&!visited.has(t.params.x),'grid membership/duplicate');
  const x=t.params.x;visited.add(x);ck(finite(t.value)&&t.value===(x-2)*(x-2),'objective mismatch');
  rows.push({number:i,state:'COMPLETE',params:{x},value:t.value});
 }
 ck(visited.size===4&&[0,1,2,3].every(x=>visited.has(x)),'grid completeness');
 const best=rows.reduce((a,b)=>b.value<a.value?b:a);
 ck(exact(z.best_params,['x'])&&integer(z.best_params.x)&&finite(z.best_value)&&z.best_params.x===best.params.x&&z.best_value===best.value&&best.params.x===2&&best.value===0,'best mismatch');
 return {schema:SCHEMA,fixture_sha256:FIXTURE_SHA256,optuna_version:z.optuna_version,sampler:'GridSampler',seed:4,direction:'minimize',trials:rows,best_value:0,best_params:{x:2}};
}
export function canonicalOptunaGridProof(z){return JSON.stringify(proofObject(z))+'\n'}
// Intrinsic typed-array metadata avoids prototype/own-property byte spoofing.
// Reject shared backing memory; take one private snapshot before parsing.
const TAP=Object.getPrototypeOf(Uint8Array.prototype);
const tag=Object.getOwnPropertyDescriptor(TAP,Symbol.toStringTag).get;
const lengthGet=Object.getOwnPropertyDescriptor(TAP,'byteLength').get;
const offsetGet=Object.getOwnPropertyDescriptor(TAP,'byteOffset').get;
const bufferGet=Object.getOwnPropertyDescriptor(TAP,'buffer').get;
const backingLengthGet=Object.getOwnPropertyDescriptor(ArrayBuffer.prototype,'byteLength').get;
function snapshotProofBytes(raw){
 ck(ArrayBuffer.isView(raw)&&tag.call(raw)==='Uint8Array','proof byte brand');
 const n=lengthGet.call(raw),off=offsetGet.call(raw),buf=bufferGet.call(raw);
 ck(integer(n)&&integer(off)&&n>=0&&off>=0&&n<=PROOF_CAP,'proof byte cap');
 const total=backingLengthGet.call(buf); // SharedArrayBuffer and fake buffers reject.
 ck(integer(total)&&off<=total&&n<=total-off,'proof backing bounds');
 const view=new Uint8Array(buf,off,n),copy=new Uint8Array(n);
 copy.set(view);return copy;
}
function verifyProofSnapshot(raw){
 ck(raw.length>0,'proof byte cap');
 let s='';for(let i=0;i<raw.length;i++){const v=raw[i];ck((v>=32&&v<=126)||(v===10&&i===raw.length-1),'proof ASCII/LF');s+=String.fromCharCode(v)}
 let z;try{z=JSON.parse(s)}catch{throw new Error('proof JSON')}
 const p=proofObject(z);ck(JSON.stringify(p)+'\n'===s,'proof canonical bytes');
 const metric={trial_count:4,best_value:0,best_x:2,optuna_version:p.optuna_version};
 return {numericVerified:true,versionExact:p.optuna_version===LEGACY_OPTUNA_VERSION,metric,outcome:p.optuna_version===LEGACY_OPTUNA_VERSION?'passed':'semantic_hold',nativeOriginVerified:false,actualGuestVerified:false,formalSiteAccepted:false};
}
export function verifyOptunaGridArtifact(raw){return verifyProofSnapshot(snapshotProofBytes(raw))}
// Callback for a FUTURE fixed-profile policy using the existing retained-receipt helper.
// Transport identity, terminal validation, stdout/stderr integrity and actual native origin are separate.
export function deriveOptunaGridOutcome(receipt,bytes){
 ck(receipt&&receipt.fixture_sha256===FIXTURE_SHA256,'receipt fixture identity');
 ck(bytes&&Object.hasOwn(bytes,'grid-proof'),'proof artifact required');
 const raw=snapshotProofBytes(bytes['grid-proof']);
 if(receipt.client_outcome==='failed'){
  ck(typeof receipt.failure_kind==='string'&&receipt.failure_kind.length>0&&raw.length===0&&receipt.metric===null,'failed proof suppression');
  return 'failed';
 }
 ck(receipt.client_outcome==='completed'&&receipt.failure_kind===null&&bareMetric(receipt.metric),'completed receipt shape');
 const q=verifyProofSnapshot(raw);ck(JSON.stringify(canonicalOptunaGridMetric(receipt.metric))===JSON.stringify(q.metric),'metric/artifact mismatch');
 return q.outcome;
}
