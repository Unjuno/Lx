/* Local fixture storage only. No cloud credentials, deployment, or network. */
import assert from 'node:assert/strict';
import {createHash, randomUUID} from 'node:crypto';
import {closeSync, constants, fstatSync, fsyncSync, lstatSync, openSync, readFileSync, readdirSync, realpathSync, renameSync, unlinkSync, writeFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

export const digest = value => createHash('sha256').update(value).digest('hex');
export const stateKey = 'research-runner/v1/state.json';
const supportedKey = /^(?:research-runner\/v1\/(?:state\.json|archived-result\/[a-f0-9]{32}\.json|terminal\/[a-f0-9]{32}\/[a-f0-9]{32}\.json|datasets\/[a-f0-9]{64})|research-runner\/v3\/dataset-index\/[a-f0-9]{64}\.json)$/;
const cap = 256*1024;
const text = bytes => new TextDecoder('utf-8',{fatal:true}).decode(bytes);

const sourcePins = {
  'worker.mjs':'0e6a94d5d35a2ca5270a8d61a3216221ac8685d8565e87481260e7c60ddf06a5',
  'research-runner.mjs':'570943835c17cf577b6be6a818dca82b9f8255cdc027fec1128763004d96d66c',
  'project-bundle.mjs':'8d57663b187c8299af2c88258e383137482b575c60cf6a96870d35bc293e2c13',
  'transfer-session.mjs':'e4f44b76a3707cceb706f36bc5028dcaa9cfdd4e2762a13aeee18a2956c82a32',
  'numeric.mjs':'b74e7f5bfa3fdf970a8e330c9fd7ceae4755cc35613775d31b1c0034eb51de14',
  'l1-script.mjs':'31843c34f821de7850ec004477104b9567bb76865db467ce7861e57d69dbcabf',
  'multipart-probe.mjs':'60aa804666a8ed09819b030fd27dcd2e50deeba2beaa8ea2aaa1132d278ef542',
  'runner-diagnostics.mjs':'d01b0a3a54c93ad5e2e22a0d28792596bbccd2081bb80b2753ae7ed999a09f6f',
  'vendor/stablelib/binary.mjs':'b36d9c936a6c7ca116e7328946cf557e71bc79655ee24abe571a415b0968a3b3',
  'vendor/stablelib/int.mjs':'2f4d8ce1402a0c0734ccd1990215b8602e4b97834709cebeba9b031107726d31',
  'vendor/stablelib/sha256.mjs':'bc1be7b0dee04a1b274fe813588bc534ce6859149631484a1f96d71fe819a7ba',
  'vendor/stablelib/wipe.mjs':'7091a54360842d328851a6ade0a55b0bb389ffec41b5e81a5d41e5ee7c6d51f5',
};
function boundedRegular(path,limit,optional=false) {
  let fd;
  try {fd=openSync(path,constants.O_RDONLY|constants.O_NOFOLLOW);}
  catch(e){if(optional&&e.code==='ENOENT')return null; throw e;}
  try {
    const stat=fstatSync(fd);
    assert(stat.isFile()&&stat.size>0&&stat.size<=limit,'unexpected local object');
    const bytes=readFileSync(fd);
    assert.equal(bytes.length,stat.size,'unstable local file');
    return bytes;
  } finally {closeSync(fd);}
}
function syncDirectory(path) {
  const fd=openSync(path,constants.O_RDONLY|constants.O_DIRECTORY|constants.O_NOFOLLOW);
  try {fsyncSync(fd);} finally {closeSync(fd);}
}
export function openDiskProbeLog(directory,{readOnly=false}={}) {
  const root=resolve(directory);
  const dir=lstatSync(root);
  assert(dir.isDirectory()&&(dir.mode&0o077)===0&&realpathSync(root)===root,'isolated 0700 directory required');
  const events=[];
  const pathFor=key=>{
    assert(supportedKey.test(key),'not a local v71 job object key');
    return join(root,digest(key));
  };
  const read=(key,op)=>{
    const bytes=boundedRegular(pathFor(key),cap,true);
    events.push({op,key,present:bytes!==null});
    if(!bytes)return null;
    if(key.startsWith('research-runner/v1/datasets/'))
      assert.equal(digest(bytes),key.slice(-64),'local blob hash mismatch');
    return bytes;
  };
  const denied=op=>{events.push({op:'denied-'+op});throw Error('local adapter closed: '+op);};
  const bucket={
    async head(key){
      const bytes=read(key,'head');
      return bytes&&{size:bytes.length,etag:digest(bytes)};
    },
    async get(key,options={}){
      assert(Object.keys(options).every(x=>x==='range'),'unsupported local get options');
      const bytes=read(key,'get');
      if(!bytes)return null;
      const range=options.range;
      if(range!==undefined)assert(Object.keys(range).length===2&&Number.isSafeInteger(range.offset)&&
        Number.isSafeInteger(range.length)&&range.offset>=0&&range.length>0&&
        range.offset+range.length<=bytes.length,'invalid local range');
      const data=range?bytes.subarray(range.offset,range.offset+range.length):bytes;
      const base=()=>new Uint8Array(data).buffer;
      return {size:bytes.length,etag:digest(bytes),...(range?{range:{...range}}:{}),
        body:new Blob([data]).stream(),arrayBuffer:async()=>base(),json:async()=>JSON.parse(text(data))};
    },
    async put(key,value,{onlyIf,sha256}={}){
      if(readOnly)return denied('put');
      const path=pathFor(key);
      assert(!key.startsWith('research-runner/v3/dataset-index/'),'no index writes in this fixture');
      assert(typeof value==='string'||value instanceof Uint8Array,'unsupported local put payload');
      const data=Buffer.from(value);
      assert(data.length>0&&data.length<=cap,'local write exceeds fixture cap');
      const hash=digest(data),none=onlyIf?.get('if-none-match'),match=onlyIf?.get('if-match');
      const old=boundedRegular(path,cap,true);
      assert(none==='*'&&!match || key===stateKey&&!none&&/^"[a-f0-9]{64}"$/.test(match??''),'unexpected CAS');
      if(none==='*'&&old || match&&(!old||match!=='"'+digest(old)+'"')){
        events.push({op:'not-written',key});return null;
      }
      if(sha256!==undefined)assert.equal(sha256,hash,'expected hash mismatch');
      if(key.startsWith('research-runner/v1/datasets/'))assert.equal(key.slice(-64),hash,'immutable key mismatch');
      const temp=join(root,'.write-'+randomUUID());
      let fd,opened=false;
      try {
        fd=openSync(temp,'wx',0o600);opened=true;
        writeFileSync(fd,data);
        fsyncSync(fd);
        closeSync(fd);fd=undefined;
        renameSync(temp,path);opened=false;
        syncDirectory(root);
      } finally {
        if(fd!==undefined)closeSync(fd);
        if(opened)unlinkSync(temp);
      }
      events.push({op:'put',key,bytes:data.length,sha256:hash});
      return {size:data.length,etag:hash};
    },
    async delete(){return denied('delete');},
    async list(){return denied('list');},
  };
  // Condition checks are serialized by the fixture's one writer. This does not model
  // multi-writer R2 races or grant access beyond its approved local fixture directory.
  return {bucket,events};
}
export async function loadPinnedWorker(source) {
  const root=realpathSync(resolve(source));
  for(const [p,pin] of Object.entries(sourcePins)){
    const file=join(root,p);
    assert.equal(realpathSync(file),file,'source must not be redirected');
    assert.equal(digest(boundedRegular(file,256*1024)),pin,'v71 source pin '+p);
  }
  return (await import(pathToFileURL(join(root,'worker.mjs')).href)).default;
}
export async function callLocalMcp(worker,bucket,name,args,waitUntil) {
  const endpoint=new Request('https://example.invalid/mcp',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({jsonrpc:'2.0',id:'v71-local-archive',method:'tools/call',params:{name,arguments:args}})});
  const response=await worker.fetch(endpoint,{PROBE_LOG:bucket},{waitUntil});
  assert.equal(response.status,200);
  const body=await response.json();
  assert.equal(body.id,'v71-local-archive');
  assert(!body.error&&!body.result?.isError&&body.result?.structuredContent,'bad local RPC');
  return body.result.structuredContent;
}
