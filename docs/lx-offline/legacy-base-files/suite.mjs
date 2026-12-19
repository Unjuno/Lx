/** Exercise ordinary LX source handlers; never contact a Sites endpoint. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {researchCall} from '../../../research-runner.mjs';

const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const fuel = 650_000_000;
const id = /^[0-9a-f]{32}$/;
const left = "from pathlib import Path\np = Path('/work/dataset.bin')\n" +
  "assert p.read_bytes() == b'42', 'selected dataset bytes differ'\n" +
  "try:\n    with p.open('ab') as f:\n        f.write(b'!')\n        f.flush()\n" +
  "except OSError:\n    pass\nelse:\n    raise AssertionError('mounted input allowed a write')\n" +
  "assert p.read_bytes() == b'42', 'mounted input changed'\n" +
  "print('selected input: 42; unchanged and read-only')\n";
const filename = 'base-files-ci.py';
const note = 'base-files-note.txt';
const right = "from pathlib import Path\n" +
  "assert Path('/work/base-files-note.txt').read_bytes() == b'own input\\n', 'new snapshot unreadable'\n" +
  "try:\n    Path('/work/dataset.bin').read_bytes()\n" +
  "except FileNotFoundError:\n    pass\nelse:\n    raise AssertionError('previous run still mounted its dataset')\n" +
  "print('selected workspace: own input; previous dataset absent')\n";
const input = Buffer.from('x42y', 'ascii');
const ownNote = 'own input\n';
const expectedA = 'selected input: 42; unchanged and read-only\n';
const expectedB = 'selected workspace: own input; previous dataset absent\n';

class Bucket {
  #rows = new Map();
  #etag = 0;
  puts = [];
  ranges = [];
  async head(key) {
    const r = this.#rows.get(key);
    return r ? {size:r.bytes.length,etag:r.etag} : null;
  }
  async get(key, options) {
    const r = this.#rows.get(key);
    if (!r) return null;
    const range = options?.range;
    let bytes = r.bytes;
    if (range) {
      const {offset,length} = range;
      assert(Number.isSafeInteger(offset)&&Number.isSafeInteger(length)&&offset>=0&&length>0&&offset+length<=bytes.length);
      this.ranges.push({key,offset,length});
      bytes = bytes.subarray(offset,offset+length);
    }
    return {size:r.bytes.length,etag:r.etag,...(range?{range:{...range}}:{}),
      body:new Response(bytes).body,json:async()=>JSON.parse(bytes.toString('utf8'))};
  }
  async put(key, obj, {onlyIf}={}) {
    const prev = this.#rows.get(key);
    if (onlyIf?.get('If-None-Match')==='*' && prev) return null;
    if (onlyIf?.has('If-Match') && onlyIf.get('If-Match')!== '"'+prev?.etag+'"') return null;
    assert(typeof obj==='string'||obj instanceof Uint8Array);
    const r = {etag:String(++this.#etag),bytes:Buffer.from(obj)};
    this.#rows.set(key,r);
    this.puts.push({key,sha256:hash(r.bytes)});
    return {etag:r.etag,size:r.bytes.length};
  }
}
function result(job, end, expected) {
  assert.equal(end.job_id,job.job_id);
  assert.match(end.attempt_id,id);
  assert.equal(end.state,'succeeded','guest did not finish successfully: '+(end.diagnostic?.code??end.error??end.state));
  assert.equal(end.stop_observed,true);
  assert.deepEqual(end.execution_manifest,job.execution_manifest);
  const r=end.result;
  assert.equal(r.exit_code,0);
  assert.equal(r.termination,null);
  assert.equal(r.stderr,'');
  assert.equal(r.language,'site-wasi-python');
  assert.equal(r.python_version,'3.15.2');
  assert(Number.isSafeInteger(r.fuel_used)&&r.fuel_used>0&&r.fuel_used<=fuel,'not a bounded metered result');
  assert.equal(r.stdout,expected,'guest observable differs');
  return {job_id:end.job_id,attempt_id:end.attempt_id,request_fingerprint:job.execution_manifest.request_fingerprint,
    exit_code:r.exit_code,stop_observed:true,source_sha256:job.execution_manifest.source_sha256,
    stdout:r.stdout,stdout_sha256:hash(r.stdout),fuel_used:r.fuel_used};
}

export async function exercise(runWasi) {
  const b=new Bucket();
  const dispatches=[];
  let callbacks=0;
  const guest=(j)=>{
    assert.equal(j.language,'site-wasi-python');
    callbacks++;
    // These are the public runner adapter's ordinary selected-file options.
    return runWasi(j.code,{fuel:j.inputs.fuel??fuel,datasetBytes:j.datasetBytes,workspaceFiles:j.workspaceFiles});
  };
  const call=(name,args)=>researchCall(b,name,args,{waitUntil(p){dispatches.push(p);}},guest);
  const queue=async(name,args,want)=>{
    const before=dispatches.length,guestBefore=callbacks;
    const job=await call(name,args);
    assert.equal(job.state,'queued',JSON.stringify(job)); assert.equal(job.dispatch,'wait_until');
    assert.match(job.job_id,id);
    assert.equal(dispatches.length,before+1);
    await dispatches[before];
    assert.equal(callbacks,guestBefore+1);
    const writes=b.puts.length;
    const end=await call('runner_result',{job_id:job.job_id});
    assert.equal(b.puts.length,writes,'result read changed storage');
    assert.equal(dispatches.length,before+1,'result read dispatched a guest');
    assert.equal(callbacks,guestBefore+1);
    const receipt=result(job,end,want);
    const terminal='research-runner/v1/terminal/'+receipt.job_id+'/'+receipt.attempt_id+'.json';
    assert.equal(b.puts.filter(x=>x.key===terminal).length,1,'expected one stopped terminal');
    return {receipt,manifest:job.execution_manifest};
  };

  const dataset=hash(input);
  assert.deepEqual(await call('runner_dataset_put',{base64:input.toString('base64'),expected_sha256:dataset}),
    {dataset_id:dataset,bytes:4,status:'created'});
  const a=await queue('runner_dataset_run',{request_id:'local-ci-base-selected-input',
    dataset_id:dataset,offset:1,length:2,code:left},expectedA);
  assert.equal(a.manifest.source_sha256,hash(left));
  assert.deepEqual(a.manifest.dataset,{dataset_id:dataset,offset_bytes:1,length_bytes:2});
  assert.deepEqual(a.manifest.file_versions,[]);
  const datasetKey='research-runner/v1/datasets/'+dataset;
  assert.deepEqual(b.ranges,[{key:datasetKey,offset:1,length:2}]);

  async function workspace(name,content) {
    const row=await call('runner_workspace_put',{name,content});
    assert.deepEqual(row,{name,sha256:hash(content),bytes:Buffer.byteLength(content),status:'created'});
    return {name,sha256:row.sha256};
  }
  const entry=await workspace(filename,right), extra=await workspace(note,ownNote);
  const z=await queue('runner_workspace_run',{request_id:'local-ci-base-workspace-snapshot',entry,files:[extra]},expectedB);
  assert.equal(z.manifest.dataset,undefined);
  assert.deepEqual(z.manifest.file_versions.map(({name,sha256})=>({name,sha256})),[entry,extra]);
  assert.notEqual(z.receipt.job_id,a.receipt.job_id);
  assert.notEqual(z.receipt.attempt_id,a.receipt.attempt_id);
  assert.deepEqual(b.ranges,[{key:datasetKey,offset:1,length:2}]);
  const original=await b.get(datasetKey);
  assert.equal(hash(new Uint8Array(await new Response(original.body).arrayBuffer())),dataset);
  assert.equal(b.puts.filter(x=>x.key===datasetKey).length,1,'immutable dataset row was rewritten');
  assert.equal(dispatches.length,2);
  assert.equal(callbacks,2);
  return {dispatches:2,callbacks:2,
    cases:[{case:'dataset-readonly-selected-range',...a.receipt},
          {case:'input-snapshot-per-run',...z.receipt}]};
}
