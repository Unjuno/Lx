// Original path-free receipt transport verifier for fixed-profile owner-private Sites.
// No fetch, claim, execution, storage, access grant, or scientific certification.
const enc=new TextEncoder(),dec=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true});
const HASH=/^[0-9a-f]{64}$/,REQ=/^[A-Za-z0-9_-]{16,80}$/,NAM=/^[a-z][a-z0-9_]{0,31}$/;
const RECEIPT_KEYS=['schema','result_id','pack_id','fixture_sha256','wasm_sha256','data_sha256','request_id','started_at','retained_at','outcome','payload_sha256','artifacts','terminal','metric','client_outcome','failure_kind','evidence_scope'];
const EXPECTED_KEYS=['schema','result_id','pack_id','fixture_sha256','wasm_sha256','data_sha256','request_id','evidence_scope','receipt_sha256'];
const BODY_MAX=3145728,ARTIFACT_MAX=1048576,DEPTH_MAX=64,NODE_MAX=100000;
function ck(ok,msg){if(!ok)throw new Error(msg)}
function record(x){return x!==null&&typeof x==='object'&&!Array.isArray(x)&&(Object.getPrototypeOf(x)===null||Object.getPrototypeOf(x)===Object.prototype)}
function own(x,k){return Object.prototype.hasOwnProperty.call(x,k)}
function exact(x,n){return record(x)&&Object.keys(x).length===n.length&&n.every(k=>own(x,k))}
function nat(x,max=Number.MAX_SAFE_INTEGER){return Number.isSafeInteger(x)&&x>=0&&x<=max}
function str(x,n){return typeof x==='string'&&x.length<=n&&wellFormed(x)}
function wellFormed(s){
 for(let i=0;i<s.length;i++){const u=s.charCodeAt(i);if(u>=0xd800&&u<=0xdbff){if(++i>=s.length)return false;const v=s.charCodeAt(i);if(v<0xdc00||v>0xdfff)return false}else if(u>=0xdc00&&u<=0xdfff)return false}
 return true;
}
function bytesOf(raw,max){
 if(typeof raw==='string'){ck(raw.length<=max&&wellFormed(raw),'response text bound or Unicode');const b=enc.encode(raw);ck(b.byteLength<=max,'response byte cap');return b}
 ck(raw instanceof Uint8Array||raw instanceof ArrayBuffer,'response must be bytes/text');const b=raw instanceof Uint8Array?raw:new Uint8Array(raw);ck(b.byteLength<=max,'response byte cap');return b.slice();
}
// Strict bounded JSON scanner, duplicate decoded keys, null-prototype records, UTF8/lone surrogate rejection.
export function parseBoundedReceiptJson(raw,{maxBytes=65536,maxDepth=32,maxNodes=25000}={}){
 ck(nat(maxBytes,BODY_MAX)&&maxBytes>0&&nat(maxDepth,DEPTH_MAX)&&maxDepth>0&&nat(maxNodes,NODE_MAX)&&maxNodes>0,'parser limits');
 let s;try{s=dec.decode(bytesOf(raw,maxBytes))}catch{throw new Error('invalid UTF-8 or response cap')};ck(wellFormed(s),'invalid Unicode');
 let i=0,nodes=0;const num=/-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/y;
 function budget(depth){ck(depth<=maxDepth&&++nodes<=maxNodes,'JSON budget')}
 function ws(){while(i<s.length&&(s[i]===' '||s[i]==='\t'||s[i]==='\n'||s[i]==='\r'))i++}
 function quoted(){
  ck(s[i]==='"','JSON string');const st=i++;let closed=false;
  while(i<s.length){const c=s.charCodeAt(i++);if(c===34){closed=true;break}if(c===92){ck(i<s.length,'JSON escape');i++}else ck(c>=32,'JSON control character')}
  ck(closed,'unterminated JSON string');let x;try{x=JSON.parse(s.slice(st,i))}catch{throw new Error('invalid JSON string escape')};ck(typeof x==='string'&&wellFormed(x),'invalid decoded Unicode');return x;
 }
 function value(depth){
  budget(depth);ws();const c=s[i];
  if(c==='"')return quoted();
  if(c==='{'){
   i++;ws();const o=Object.create(null),seen=new Set();if(s[i]==='}'){i++;return o}
   while(true){budget(depth+1);ws();const k=quoted();ck(!seen.has(k),'duplicate decoded JSON key');seen.add(k);ws();ck(s[i++]===':','JSON colon');o[k]=value(depth+1);ws();if(s[i]==='}'){i++;return o}ck(s[i++]===',','JSON object separator')}
  }
  if(c==='['){
   i++;ws();const a=[];if(s[i]===']'){i++;return a}
   while(true){a.push(value(depth+1));ws();if(s[i]===']'){i++;return a}ck(s[i++]===',','JSON array separator')}
  }
  for(const [lit,v] of [['null',null],['true',true],['false',false]])if(s.startsWith(lit,i)){i+=lit.length;return v}
  num.lastIndex=i;const m=num.exec(s);ck(m!==null,'JSON value');i=num.lastIndex;const x=Number(m[0]);ck(Number.isFinite(x)&&(!Number.isInteger(x)||Number.isSafeInteger(x))&&!Object.is(x,-0),'unsafe JSON number');return x;
 }
 const out=value(1);ws();ck(i===s.length,'trailing JSON data');return out;
}
function deepFreeze(x){if(x!==null&&typeof x==='object'){for(const v of Object.values(x))deepFreeze(v);Object.freeze(x)}return x}
function toHex(a){const table='0123456789abcdef';let s='';for(const b of a)s+=table[b>>4]+table[b&15];return s}
async function digest(b){
 ck(globalThis.crypto?.subtle&&typeof globalThis.crypto.subtle.digest==='function','WebCrypto unavailable');return toHex(new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256',b)));
}
async function digestJson(x){let s;try{s=JSON.stringify(x)}catch{throw new Error('JSON hash encoding')};ck(typeof s==='string'&&wellFormed(s),'JSON hash encoding');return digest(enc.encode(s))}
function hash(x){return typeof x==='string'&&HASH.test(x)}
function decodeHex(s,n){
 ck(typeof s==='string'&&s.length===2*n&&/^[0-9a-f]*$/.test(s),'noncanonical artifact hex');const a=new Uint8Array(n);for(let i=0;i<n;i++)a[i]=Number.parseInt(s.slice(i*2,i*2+2),16);return a;
}
function verifyConfig(expected,policy){
 ck(exact(expected,EXPECTED_KEYS),'expected context roster');
 for(const k of ['result_id','pack_id','fixture_sha256','wasm_sha256','data_sha256'])ck(hash(expected[k]),'expected identity pin');
 ck(str(expected.schema,128)&&expected.schema.length>0&&str(expected.evidence_scope,4096)&&expected.evidence_scope.length>0,'expected schema/scope');
 ck(expected.request_id===null||typeof expected.request_id==='string'&&REQ.test(expected.request_id),'expected request identity');ck(expected.receipt_sha256===null||hash(expected.receipt_sha256),'expected receipt pin');
 ck(exact(policy,['artifactCaps','aggregateCap','responseCap','allowedOutcomes','validateTerminal','validateMetric','canonicalTerminal','canonicalMetric','deriveOutcome']),'policy roster');
 for(const k of ['validateTerminal','validateMetric','canonicalTerminal','canonicalMetric','deriveOutcome'])ck(typeof policy[k]==='function','trusted profile callback required');
 ck(Array.isArray(policy.artifactCaps)&&policy.artifactCaps.length>0&&policy.artifactCaps.length<=8&&nat(policy.aggregateCap,ARTIFACT_MAX)&&policy.aggregateCap>0&&nat(policy.responseCap,BODY_MAX)&&policy.responseCap>0,'policy caps');
 ck(Array.isArray(policy.allowedOutcomes)&&policy.allowedOutcomes.length>0&&policy.allowedOutcomes.length<=3&&new Set(policy.allowedOutcomes).size===policy.allowedOutcomes.length&&policy.allowedOutcomes.every(x=>['passed','failed','semantic_hold'].includes(x)),'policy outcomes');
 const names=new Set();let sum=0;
 for(const p of policy.artifactCaps){ck(Array.isArray(p)&&p.length===2&&typeof p[0]==='string'&&NAM.test(p[0])&&!names.has(p[0])&&nat(p[1],ARTIFACT_MAX),'policy artifact cap');names.add(p[0]);sum+=p[1];ck(nat(sum,8*ARTIFACT_MAX),'policy cap sum')}
 return [...names];
}
function copyConfig(expected,policy){
 const names=verifyConfig(expected,policy),e=Object.freeze(Object.fromEntries(EXPECTED_KEYS.map(k=>[k,expected[k]])));
 const p=Object.freeze({...policy,artifactCaps:Object.freeze(policy.artifactCaps.map(x=>Object.freeze([...x]))),allowedOutcomes:Object.freeze([...policy.allowedOutcomes])});
 return {e,p,names};
}
// Expected context and callbacks come from trusted fixed-profile caller, not the response.
export async function verifyRetainedReceiptBody(raw,expected,policy){
 const {e,p,names}=copyConfig(expected,policy);
 const saved=parseBoundedReceiptJson(raw,{maxBytes:p.responseCap});
 ck(exact(saved,['receipt','receipt_sha256'])&&hash(saved.receipt_sha256),'receipt envelope');
 const z=saved.receipt;
 ck(exact(z,RECEIPT_KEYS),'receipt field roster');
 for(const k of ['schema','result_id','pack_id','fixture_sha256','wasm_sha256','data_sha256','evidence_scope'])ck(z[k]===e[k],'receipt context '+k);
 ck(typeof z.request_id==='string'&&REQ.test(z.request_id)&&(e.request_id===null||z.request_id===e.request_id),'receipt request');
 ck(nat(z.started_at)&&nat(z.retained_at)&&z.retained_at>=z.started_at&&hash(z.payload_sha256)&&p.allowedOutcomes.includes(z.outcome)&&typeof z.client_outcome==='string'&&['completed','failed'].includes(z.client_outcome)&&(z.failure_kind===null||str(z.failure_kind,128)),'receipt scalar fields');
 ck(exact(z.artifacts,names),'artifact roster');
 let total=0;
 // Check every size and the aggregate before decoding any binary artifact.
 for(const [k,max] of p.artifactCaps){
  const a=z.artifacts[k];ck(exact(a,['bytes','sha256','hex'])&&nat(a.bytes,max)&&hash(a.sha256)&&typeof a.hex==='string'&&a.hex.length===2*a.bytes&&/^[0-9a-f]*$/.test(a.hex),'artifact row '+k);
  total+=a.bytes;ck(nat(total,p.aggregateCap),'aggregate artifact cap');
 }
 deepFreeze(saved);
 // Exact deployed wire hash, not sorted canonical LF.
 ck(await digestJson(z)===saved.receipt_sha256&&(e.receipt_sha256===null||saved.receipt_sha256===e.receipt_sha256),'receipt hash');
 ck(p.validateTerminal(z.terminal,z.client_outcome,z.failure_kind)===true&&p.validateMetric(z.metric)===true,'profile terminal or metric');
 const bytes=Object.create(null),artifacts=Object.create(null);
 for(const [k] of p.artifactCaps){
  const a=z.artifacts[k],b=decodeHex(a.hex,a.bytes);ck(await digest(b)===a.sha256,'artifact integrity '+k);bytes[k]=b;artifacts[k]={bytes:a.bytes,sha256:a.sha256,hex:a.hex};
 }
 const terminal=p.canonicalTerminal(z.terminal),metric=p.canonicalMetric(z.metric);
 const payload={request_id:z.request_id,artifacts,terminal,metric,client_outcome:z.client_outcome,failure_kind:z.failure_kind};
 ck(await digestJson(payload)===z.payload_sha256,'payload hash');
 const scratch=Object.create(null);for(const k of names)scratch[k]=bytes[k].slice();
 ck(await p.deriveOutcome(z,scratch)===z.outcome,'profile outcome mismatch');
 return {receipt:z,receiptSha256:saved.receipt_sha256,bytes,outcome:z.outcome,resultId:z.result_id,transportVerified:true,sameExpectedReceipt:e.receipt_sha256!==null&&e.request_id!==null,scienceAccepted:false,formalSiteAccepted:false};
}
