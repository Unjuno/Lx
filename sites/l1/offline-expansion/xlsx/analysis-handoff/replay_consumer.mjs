// Reproducibility: the default verifies exact archives and does not invoke a guest.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {closeSync,fsyncSync,lstatSync,openSync,readFileSync,readdirSync,writeFileSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const [, , archive, mode='--verify-only', attemptDir] = process.argv;
assert.ok(archive && (mode==='--verify-only' ? !attemptDir : mode==='--run-consumer' && attemptDir),
          'usage: node replay_consumer.mjs ARCHIVED_LX [--verify-only | --run-consumer PRIVATE_EMPTY_DIR]');
const here=dirname(fileURLToPath(import.meta.url)),old=dirname(here),root=resolve(archive);
const sha=b=>createHash('sha256').update(b).digest('hex');
const pin=(name,want)=>{
  assert.ok(lstatSync(name).isFile(),'not regular: '+name);
  const data=readFileSync(name);assert.equal(sha(data),want,name);return data;
};
const receiptSHA='58420d8b55398fb481837fe013c9d2e2b077bbcac966b3b9983640b30f105b05';
const history=JSON.parse(pin(resolve(here,'receipt.json'),receiptSHA));
assert.equal(history.verified,true);
assert.equal(history.stop_observed,true);
assert.equal(history.consumer_guest_calls,1);
assert.equal(history.producer.fresh_guest_calls,0);
const prior=JSON.parse(pin(resolve(old,'wasi-acceptance-final.json'),history.producer.receipt_sha256));
assert.equal(prior.exit_code,0);
assert.equal(prior.wasm_sha256,history.producer.wasm_sha256);
assert.equal(prior.stdlib_sha256,history.producer.archive_sha256);
const binary=pin(resolve(root,'l1-numpy-metered.wasm'),history.consumer.wasm_sha256);
const zip=pin(resolve(root,'python315-l1.zip'),history.consumer.archive_sha256);
const loader=resolve(root,'shim-candidate','runtime.mjs');
pin(loader,history.consumer.policy_sha256);
pin(resolve(root,'shim-candidate/shim/package.json'),'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c');
const shims=resolve(root,'shim-candidate/shim/dist');
const files=readdirSync(shims,{withFileTypes:true});
assert.ok(files.length===9 && files.every(x=>x.isFile()));
const inventory=files.map(x=>x.name).sort().map(n=>[n,sha(readFileSync(resolve(shims,n)))]);
assert.equal(sha(JSON.stringify(inventory)),'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
const trackedSource=readFileSync(resolve(here,'read_typed_analyze.py'));
assert.ok(trackedSource.at(-1)===10 && trackedSource.at(-2)!==10,'unexpected source line ending');
// Restore precisely the historical extra terminal LF before pinning the executed source.
const src=Buffer.concat([trackedSource,Buffer.from([10])]);
assert.equal(sha(src),history.consumer.source_sha256,'historical source pin');
const framed=pin(resolve(old,'expected-workbook.xlsx.b64'),history.handoff.writer_equal_reference_sha256);
const carrier=framed.toString('ascii').trim();
const typed=Buffer.from(carrier,'base64');
assert.equal(typed.toString('base64'),carrier);
assert.equal(typed.length,history.handoff.bytes);
assert.equal(sha(typed),history.handoff.sha256);
assert.equal(sha(typed),prior.result_xlsx_sha256);
const expected=Buffer.from(history.stdout,'utf8');
assert.equal(sha(expected),history.expected_stdout_sha256);
assert.equal(sha(expected),history.stdout_sha256);
assert.equal(expected.length,history.stdout_bytes);
assert.equal(history.consumer.fuel_cap,650000000);
assert.equal(history.consumer.memory_max_mib,96);
assert.ok(src.length<=16384 && carrier.length<=8192 && !src.includes(0));
const mod=new WebAssembly.Module(binary);
assert.ok(WebAssembly.Module.exports(mod).some(x=>x.name==='__l1_remaining'&&x.kind==='global'));
const selected={manifest_receipt_sha256:receiptSHA,workbook_sha256:sha(typed),
                consumer_wasm_sha256:sha(binary),consumer_zip_sha256:sha(zip),fuel_cap:650000000,
                expected_stdout_sha256:sha(expected),producer_guest_starts:0};
if(mode==='--verify-only'){
  console.log(JSON.stringify({...selected,archives_verified:true,consumer_guest_starts:0}));
  process.exit(0);
}
const out=resolve(attemptDir);
const dir=lstatSync(out);
assert.ok(dir.isDirectory() && (dir.mode&0o077)===0 && dir.uid===process.getuid(),
          'attempt directory must be private, real and owned');
const owned=resolve(out,'attempt.json');
const terminal=resolve(out,'terminal.json');
assert.ok(readdirSync(out).length===0,'attempt directory not empty; resolve previous attempt, do not replay');
globalThis.fetch=()=>{throw Error('offline reproduction only');};
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const run=createWasiRunner(mod,zip);
const fd=openSync(owned,'wx',0o600);
try {
  writeFileSync(fd,JSON.stringify({...selected,state:'consumer_pending_or_started'})+'\n');
  fsyncSync(fd);
} finally { closeSync(fd); }
const dirFd=openSync(out,'r');
try{fsyncSync(dirFd);}finally{closeSync(dirFd);}
const result=run(src.toString('utf8'),{fuel:650000000,
                                     workspaceFiles:[{name:'typed-workbook.b64',content:carrier}]});
const verified=result.exit_code===0 && result.termination===null && result.stderr==='' &&
               Buffer.from(result.stdout).equals(expected) &&
               Number.isInteger(result.fuel_used) && result.fuel_used>0 && result.fuel_used<=650000000;
const observed={...selected,verified,consumer_guest_starts:1,stop_observed:true,
                stdout_sha256:sha(result.stdout),...result};
writeFileSync(terminal,JSON.stringify(observed)+'\n',{flag:'wx',mode:0o600});
console.log(JSON.stringify(observed));
if(!verified)process.exitCode=1;
