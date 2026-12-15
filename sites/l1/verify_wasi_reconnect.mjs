// Local only. Supply the verification directory from stage.py, never a live Site.
// A fresh process per phase shares only the explicitly serialized test snapshot.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { createReadStream, readFileSync, readdirSync } from "node:fs";
import { join, resolve } from "node:path";
import { Readable } from "node:stream";
import { fileURLToPath, pathToFileURL } from "node:url";
import { deserialize, serialize } from "node:v8";

const lock = JSON.parse(readFileSync(new URL("./stage.lock.json", import.meta.url), "utf8"));
const sha = x => createHash("sha256").update(x).digest("hex");
const plan = [
  ["recovered-v68","init"],
  ["final-v68","bridge-read"],
  ["final-named","preflight-read"],
  ["final-named","write"],
  ["final-named","reconnect"],
  ["final-named","half"],
  ["final-v68","rollback"],
  ["recovered-v68","rollback"],
  ["final-named","resume"],
  ["final-named","audit"],
  ["final-named","reconnect"],
  ["final-named","rollup"],
  ["final-v68","archive"],
  ["recovered-v68","archive"],
  ["held-named","archive"],
  ["final-named","archive"]
];
const expectedPng = "473f2bcf6edf2591c4fc7274b5907df49a881135927b847b4c93c325ea9d4b3c";
const golden = {
  "files": [
    "5abf08208325f24a8ce29d3ab33f516eef4277dfc1042886351ad19f41b57afa",
    "a6b4f5b4e0bc7d43f8adbb9c0630aa8a2d9816a3035a4ef12bac50b3c5fdf98e",
    "1f560f9479bde0f435db32037b2d5893ef72769b3c5332088f8bddb65362d5f6",
    "b1867b043d3d0e4b30a5b33e2021a79b1424f5654a36c934806008560af00a85"
  ],
  "all": "84dfe34619f5e1098e1dbbbece5e5f21fa873bcbb99180a32345b671958cf611"
};

function normalize(metrics, index) {
  // Omit OS process IDs and random request attempt IDs from the public log.
  const { id, ...publicRow } = metrics;
  for (const key of ["namedStatus", "oldPng", "oldText"]) {
    if (publicRow[key]) publicRow[key] = publicRow[key].map(row => row[1]);
  }
  return { stage: index + 1, ...publicRow };
}

function validate(stages) {
  assert.equal(stages.length, plan.length);
  const expired = ["result_not_retained", "result_not_retained", "result_not_retained",
    "unknown_job", "result_not_retained", "unknown_job"];
  const held = ["succeeded", "succeeded", "succeeded", "unknown_job", "succeeded",
    "artifact_unavailable"];
  const fallback = [...expired];
  fallback[4] = "invalid_input";
  for (const [i, row] of stages.entries()) {
    const [name, phase] = plan[i];
    const readsNamed = name === "final-named" || name === "held-named";
    const archived = i >= 11;
    assert.equal(row.stage, i + 1);
    assert.equal(row.name, name);
    assert.equal(row.phase, phase);
    assert.equal(row.build, lock.builds[name].runtime);
    assert.match(row.stateDigest, /^[a-f0-9]{64}$/);
    assert.equal(row.originalTerminals, 2);
    assert.equal(row.originalStoragePng, 68);
    if (i >= 3) assert.equal(row.retainedBytes, 1048576);
    if (archived) {
      assert.deepEqual(row.oldText, expired);
      assert.deepEqual(row.oldPng, expired);
      assert.deepEqual(row.namedStatus, readsNamed ? held : fallback);
    } else {
      assert.equal(row.pngBytes, 68);
      assert.equal(row.pngHash, expectedPng);
    }
    const starts = { init: 2, write: 1, rollup: 24 }[phase] ?? 0;
    assert.equal(row.guests, starts);
    assert.equal(row.real, starts);
    assert.equal(row.fixture, 0);
    assert.equal(row.schedules, 0);
    if (starts) {
      assert.equal(row.zip, lock.python_zip_sha256);
      assert.equal(row.wasm, lock.wasm_sha256);
      assert.equal(row.runs.length, starts);
      for (const run of row.runs) {
        assert.equal(run.code, 0);
        assert.ok(Number.isSafeInteger(run.fuel) && run.fuel > 0 && run.fuel <= 650000000);
      }
    } else {
      assert.equal(row.overwriteAttempts, 0);
      assert.equal(row.writes, 0);
    }
    if (phase === "rollup") {
      assert.equal(row.hotPast, 24);
      assert.equal(row.requests, 27);
    }
    if (i >= 3 && !readsNamed) {
      assert.equal(row.rollbackNamedResult, archived ? "result_not_retained" : "succeeded");
      assert.equal(row.rollbackNamedReceipt, row.rollbackNamedResult);
      assert.equal(row.oldOutputRoute, -32602);
      assert.equal(row.oldBinaryRoute, -32602);
      assert.equal(row.oldDuplicate, "invalid_input");
    }
    if ([3, 4, 10, 11, 14, 15].includes(i)) {
      assert.equal(row.physicalBytes, 1048576);
      assert.equal(row.logicalReassembled, 1048576);
      assert.equal(row.chunks, 128);
      assert.equal(row.allHash, golden.all);
      assert.deepEqual(row.outputHashes, golden.files);
      assert.equal(row.continueResult, archived ? "unknown_job" : "succeeded");
      if (starts === 0) {
        assert.equal(row.datasetGets, 128);
        assert.equal(row.consumed, 33554432);
      }
    }
    if (phase === "half" || phase === "resume") {
      assert.equal(row.datasetGets, 64);
      assert.equal(row.transferred, 524288);
      assert.equal(row.resumeOffset, phase === "half" ? 0 : 524288);
      assert.equal(row.wasInterrupted, phase === "resume");
      if (phase === "resume") assert.equal(row.resumedSha, golden.all);
    }
    if (phase === "audit") {
      assert.deepEqual(row.audit.map(item => [item.offset, item.length, item.code, item.actualRead]), [
        [0, 1, "success", 262144], [8189, 8192, "success", 262144],
        [262143, 1, "success", 262144], [0, 1, "artifact_integrity_mismatch", 262144],
        [0, 1, "success", 262144],
      ]);
    }
  }
  for (const [from, to] of [[0, 3], [3, 11], [11, 16]]) {
    assert.equal(new Set(stages.slice(from, to).map(s => s.stateDigest)).size, 1);
  }
  assert.equal(new Set(stages.map(s => s.stateDigest)).size, 3);
  const readonly = stages.filter(x => !x.real);
  const sum = (list, key) => list.reduce((n, m) => n + (m[key] ?? 0), 0);
  const summary = {
    passes: stages.length, real: sum(stages, "real"), fixture: sum(stages, "fixture"),
    readbackSets: stages.filter(s => s.allHash).length, readBytes: sum(stages, "logicalReassembled"),
    resumedBytes: sum(stages, "transferred"), readonlyPhases: readonly.length,
    readonlyStarts: sum(readonly, "guests"), readonlyWrites: sum(readonly, "writes"),
    schedules: sum(stages, "schedules"),
  };
  assert.deepEqual(summary, {"passes":16,"real":27,"fixture":0,"readbackSets":6,"readBytes":6291456,"resumedBytes":1048576,"readonlyPhases":13,"readonlyStarts":0,"readonlyWrites":0,"schedules":0});
  return summary;
}

function inspectDistribution(role, directory) {
  const root = resolve(directory, "dist/server");
  const h = createHash("sha256");
  function walk(dir) {
    const files = readdirSync(resolve(root, dir), { withFileTypes: true });
    files.sort((x, y) => x.name < y.name ? -1 : x.name > y.name ? 1 : 0);
    for (const f of files) {
      const name = dir + f.name;
      if (f.isDirectory()) {
        walk(name + "/");
        continue;
      }
      assert.ok(f.isFile());
      let data = readFileSync(resolve(root, name));
      if (name === "index.js") {
        assert.equal(sha(data), lock.builds[role].entry_sha256);
        data = data.subarray(data.indexOf(10) + 1);
      }
      h.update(JSON.stringify([name, sha(data)]) + "\n");
    }
  }
  walk("");
  const stamp = h.digest("hex");
  assert.equal(stamp, lock.builds[role].runtime, role + ": wrong distribution");
  return stamp;
}

function preflight(root) {
  const builds = {};
  for (const role of new Set(plan.map(([name]) => name))) {
    builds[role] = inspectDistribution(role, join(root, role));
  }
  for (const [path, [size, hash]] of Object.entries(lock.assets)) {
    const bytes = readFileSync(join(root, "recovered-v68", path));
    assert.equal(bytes.length, size);
    assert.equal(sha(bytes), hash);
  }
  return { builds, assets: Object.keys(lock.assets).length, hosted: false, runs: 0 };
}

function runAll(root) {
  let state = { store: new Map(), counter: 0 };
  const rows = [], processes = new Set();
  for (const [index, [name, kind]] of plan.entries()) {
    const info = { root, name, state, kind };
    const proc = spawnSync(process.execPath, ["--expose-gc", fileURLToPath(import.meta.url), "--stage"], {
      input: serialize(info), maxBuffer: 32 * 1024 * 1024,
    });
    if (proc.status !== 0) {
      const details = proc.stderr?.toString().replace(/data:text[^\s]+/g, "(module)").slice(-2400);
      throw new Error([name, kind, proc.signal, proc.status, proc.error, details].filter(Boolean).join(" "));
    }
    const result = deserialize(proc.stdout);
    assert.equal(result.metrics.id, proc.pid);
    processes.add(proc.pid);
    state = result.state;
    const row = normalize(result.metrics, index);
    rows.push(row);
    console.log(JSON.stringify(row));
  }
  assert.equal(processes.size, plan.length);
  console.log(JSON.stringify(validate(rows)));
}

async function main(args) {
  if (args[0] === "--stage" && args.length === 1) {
    // Only snapshots created by runAll reach this internal child entry point.
    await stage(deserialize(readFileSync(0)));
  } else if (args[0] === "--check-log" && args.length === 2) {
    const lines = readFileSync(args[1] === "-" ? 0 : args[1], "utf8").trim().split(/\r?\n/);
    const rows = lines.map(line => JSON.parse(line));
    const summary = rows.pop();
    assert.deepEqual(validate(rows), summary);
    console.log(JSON.stringify({ scope: "record_only", runs: 0, recorded: summary }));
  } else if (args[0] === "--preflight" && args.length === 2) {
    console.log(JSON.stringify(preflight(resolve(args[1]))));
  } else if (args.length === 1 && !args[0].startsWith("--")) {
    const root = resolve(args[0]);
    preflight(root);
    runAll(root);
  } else {
    throw new Error("Usage: node verify_wasi_reconnect.mjs STAGE | --preflight STAGE | --check-log REPORT.jsonl");
  }
}

async function moduleAt(dir) {
  const url=pathToFileURL(resolve(dir,"dist/server/index.js"));
  const original=readFileSync(url,"utf8");
  const source=original.replace('import l1FixedModule from "./l1-fixed.wasm";','const l1FixedModule=new WebAssembly.Module(Uint8Array.from('+JSON.stringify([...readFileSync(new URL('./l1-fixed.wasm',url))])+'));')
    .replace('from "./vendor/stablelib/sha256.mjs";','from '+JSON.stringify(new URL('./vendor/stablelib/sha256.mjs',url).href)+';')
    .replace(/import\("(\.\/[^"]+)"\)/g,(_,p)=>"import("+JSON.stringify(new URL(p,url).href)+")");
  const mod=await import('data:text/javascript;base64,'+Buffer.from(source).toString("base64"));
  return mod;
}

async function stage({root: stageRoot, state, name, kind}) {
  const role = resolve(stageRoot, name);
  const stamp = inspectDistribution(name, role);
  // MCP fetch below invokes Worker code in this process; no network or R2.
  const worker=await moduleAt(role);
  const metrics={id:process.pid,name,phase:kind,reads:0,bytes:0,overwriteAttempts:0,writes:0,guests:0,schedules:0,real:0,fixture:0};
  const {store}=state;
  const connect=()=>({
   async head(k){ const rec=store.get(k);return rec?{size:rec.data.length}:null; },
   async get(k,o={}){
    const v=store.get(k);metrics.reads++;if(!v)return null;
    const {data,etag}=v;const blob=typeof data==='string'?Buffer.from(data):Buffer.from(data.buffer,data.byteOffset,data.byteLength);
    const payload=o.range?blob.subarray(o.range.offset??0,(o.range.offset??0)+(o.range.length??blob.length)):blob;
    metrics.bytes+=payload.byteLength; if(k.includes('/datasets/')){metrics.datasetGets=(metrics.datasetGets??0)+1;metrics.datasetBytes=(metrics.datasetBytes??0)+payload.byteLength;}
    let at=0;
    const isDataset=k.includes('/datasets/');
    if(isDataset&&o.range)metrics.ranges=(metrics.ranges??0)+1;
    const body=new ReadableStream({
     pull(controller){
      if(at>=payload.length){controller.close();return;}
      const next=payload.subarray(at,at+8192);
      if(isDataset)metrics.consumed=(metrics.consumed??0)+next.byteLength;
      at+=next.byteLength;controller.enqueue(next);
     }
    },{highWaterMark:0});
    return {etag,size:blob.byteLength,body,arrayBuffer:async()=>Uint8Array.from(payload).buffer,json:async()=>JSON.parse(blob.toString("utf8"))};
   },
   async put(k,data,o={}){
    metrics.overwriteAttempts++;
    const prior=store.get(k);
    const guard=o.onlyIf;
    if(guard?.has('If-None-Match')&&prior||guard?.has('If-Match')&&guard.get('If-Match')!=='"'+prior?.etag+'"')return null;
    const size=typeof data==='string'?Buffer.byteLength(data):data.byteLength;
    const stored={data:typeof data==='string'?data:Uint8Array.from(new Uint8Array(data.buffer??data,data.byteOffset??0,size)),etag:String(++state.counter)};
    store.set(k,stored);metrics.writes++;
    return {etag:stored.etag,size};
   }});
  const digest=()=>sha(JSON.stringify([...store.entries()].map(([k,{etag,data}])=>[k,etag,sha(data)])));
  const mark=()=>[state.counter,metrics.overwriteAttempts,metrics.guests,metrics.schedules,digest()];
  const ctx={waitUntil(){metrics.schedules++}};
  const noRun=()=>{metrics.guests++;throw Error('guest on readonly operation');};
  const read=(name,args)=>worker.researchCall(connect(),name,args,ctx,noRun);
  const direct=(name,args,guest)=>worker.researchCall(connect(),name,args,null,guest);
  async function mcp(name,args){
   const req=new Request('https://localhost/mcp',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name,arguments:args}})});
   const response=await worker.default.fetch(req,{PROBE_LOG:connect()},ctx);
   const raw=await response.json();
   return raw.error?{rpc_error:raw.error.code,description:raw.error.message}:
    {data:raw.result.structuredContent,resources:raw.result.content.filter(c=>c.type==='resource').map(c=>c.resource)};
  }
  const output=({state,metrics})=>{process.stdout.write(serialize({state,metrics}));};
  const ledger=()=>JSON.parse([...store].find(([k])=>k.endsWith('/state.json'))[1].data);
  const pngSeed=Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a1P8AAAAASUVORK5CYII=','base64');
  const oldRequest={request_id:'rb-old-png',code:"import os\ndata=bytes(["+Array.from(pngSeed).join(',')+"])\nos.write(int(os.environ['L1_ARTIFACT_FD']),data)\nprint('保持')",inputs:{artifact:'png'}};
  const oldTextRequest={request_id:'rb-old-text',code:"print('不変 Δ = 7')"};
  const sourceTool='runner_submit_site_wasi';
  const fp=x=>({request_id:x.request_id,expected_fingerprint:x.fingerprint});
  const job=x=>({job_id:x.id});
  async function runOne(q,guest){
   const submit=await direct(sourceTool,q,guest);assert.equal(submit.state,'queued',JSON.stringify(submit).slice(0,600));
   const result=await direct('runner_continue',{job_id:submit.job_id},guest);assert.equal(result.state,'succeeded',JSON.stringify(result).slice(0,600));
   const id={id:submit.job_id,request_id:q.request_id,attempt_id:result.attempt_id,fingerprint:submit.execution_manifest.request_fingerprint};
   const done=await read('runner_result',job(id));const rec=await read('runner_request_receipt',fp(id));
   for(const z of [done,rec]){assert.equal(z.attempt_id,id.attempt_id);assert.equal(z.state,'succeeded');assert.equal(z.stop_observed,true);}
   return {...id,done,rec,original:q};
  }
  async function oldCheck(record,png=false){
   const before=mark();
   const id=job(record);
   const done=await read('runner_result',id),rec=await read('runner_request_receipt',fp(record));
   for(const z of [done,rec]){assert.equal(z.attempt_id,record.attempt_id);assert.equal(z.stop_observed,true);assert.equal(z.state,'succeeded');assert.equal(z.execution_manifest?.request_fingerprint??z.request_fingerprint,record.fingerprint);}
   assert.deepEqual(done.result,record.done.result);assert.deepEqual(done.execution_manifest,record.done.execution_manifest);
   const oldViaMCP=await mcp('runner_result',id);assert.deepEqual(oldViaMCP.data.result,record.done.result);
   const same=await read(sourceTool,record.original);assert.equal(same.job_id,record.id);assert.equal(same.state,'succeeded');
   if(png){
    const a=await read('runner_artifact_read',id);
    const persisted=Buffer.from(a.blob,'base64');assert.equal(sha(persisted),sha(pngSeed));assert.equal(persisted.length,pngSeed.length);
    const m=await mcp('runner_artifact_read',id);
    for(const each of [oldViaMCP,m]){assert.equal(each.resources.length,1);assert.equal(sha(Buffer.from(each.resources[0].blob,'base64')),sha(pngSeed));}
    metrics.pngBytes=persisted.length;metrics.pngHash=sha(persisted);
   }
   assert.deepEqual(mark(),before);
  }

  // Only the archive store and Worker module imports are adapted for Node.

  async function makeWasi(){
  const root=resolve(role),read=p=>readFileSync(join(root,p));
  const load=(p)=>import(pathToFileURL(join(root,'dist/server/wasi',p)).href);
  const {loadPinnedRuntimeZIP}=await load('pinned-archive.mjs');
  const {createWasiRunner}=await load('site-wasi-runtime.mjs');
  const {archiveSpec:spec}=await load('archive-spec.mjs');
  const parts=spec.python.suffix_overlay?.parts??spec.python.parts;
  const assets=new Map([
   ...parts.map((p,i)=>[p.sha256,{size:p.bytes,path:join(stageRoot,'recovered-v68/recovered/v56',i?'zip-tail.bin':'zip-head.bin')}]),
   [spec.fonts.compressed_sha256,{size:spec.fonts.compressed_bytes,path:join(stageRoot,'recovered-v68/recovered/v43/fonts.bin')}]
  ]);
  for (const [id,a] of assets) {
   const b=readFileSync(a.path);assert.equal(b.length,a.size);assert.equal(sha(b),id);
  }
  const immutable={async get(key){
   const v=assets.get(key.replace('research-runner/runtime-archive/v1/',''));
   if(!v)return null;
   return {size:v.size,body:Readable.toWeb(createReadStream(v.path,{highWaterMark:65536}))};
  }};
  class DigestStream extends WritableStream{
   constructor(name){
    assert.equal(name,'SHA-256');
    const h=createHash('sha256');let ok,no;
    const digest=new Promise((r,j)=>{ok=r;no=j});
    super({write(c){h.update(c)},close(){ok(h.digest())},abort(c){no(c)}});
    this.digest=digest;
   }
  }
  const zip=await loadPinnedRuntimeZIP(immutable,spec.python,DigestStream);
  const fonts=await loadPinnedRuntimeZIP(immutable,spec.fonts,DigestStream);
  const wasm=read('dist/server/wasi/python315-metered.wasm');
  const run=createWasiRunner(new WebAssembly.Module(wasm),zip,fonts,spec.paths);

  assert.equal(sha(zip),cap.default.runtime_archive.python.zip_sha256);
  metrics.zip=sha(zip);metrics.wasm=sha(wasm);
  return run;
  }
  let engine;
  const realGuest=async p=>{
   metrics.guests++;metrics.real++;
   const t=performance.now();
   engine??=await makeWasi();
   const z=engine(p.code,{...p.inputs,workspaceFiles:p.workspaceFiles,datasetBytes:p.datasetBytes,datasetFiles:p.datasetFiles,projectFiles:p.projectFiles,dependencyFiles:p.dependencyFiles,directoryFiles:p.directoryFiles,dependencyBootstrap:p.dependencyBootstrap});
   (metrics.runs??=[]).push({ms:Math.round(performance.now()-t),code:z.exit_code,fuel:z.fuel_used??z.consumed_fuel});
   return z;
  };

  // Independent host-side oracle: 128 distinct slices across four outputs.

  const names=['red','green','blue','gray'];
  const expected=Array.from({length:4},(_,i)=>{
   const bytes=Buffer.alloc(262144);
   for(let p=0;p<bytes.length;p++)bytes[p]=(p%1024===0)?(128+i):(p%1024===1)?(p>>10):(p&255);
   return bytes;
  });

  assert.deepEqual(expected.map(bytes=>sha(bytes)),golden.files);
  assert.equal(sha(Buffer.concat(expected)),golden.all);
  const chunks=expected.map(v=>[...Array(32).keys()].map(j=>sha(v.subarray(j*8192,(j+1)*8192))));
  assert.equal(new Set(chunks.flat()).size,128);

  // Real guest writes two 128 KiB segments per output.

  const namedRequest={request_id:'rb-new-outputs',code:"import os,json\nfds=json.loads(os.environ['L1_OUTPUT_FDS'])\nseg=bytes(range(256))*4\nsample=[b''.join(bytes((128+k,j))+seg[2:] for j in range(256)) for k in range(4)]\nfor k,name in enumerate(('red','green','blue','gray')):\n data=sample[k]\n n1=os.write(fds[name],data[:131072])\n n2=os.write(fds[name],data[131072:])\n if n1!=131072 or n2!=131072: raise ValueError('size')\nprint(\"complete\")",inputs:{outputs:names.map(name=>({name,max_bytes:262144})),retain_result:true}};
  function rangeFor(z,index,part){
   return {job_id:z.id,name:names[index],offset:part*8192,length:8192};
  }
  async function batchRead(z){
   const before=mark();
   const res=await read('runner_result',job(z));assert.equal(res.state,'succeeded');assert.deepEqual(res.result,z.done.result);
   assert.equal(res.attempt_id,z.attempt_id);assert.equal(res.stop_observed,true);
   const rec=await read('runner_request_receipt',fp(z));assert.equal(rec.state,'succeeded');assert.equal(rec.attempt_id,z.attempt_id);assert.equal(rec.stop_observed,true);
   const met=res.result.binary_outputs;
   assert.equal(met.length,4);
   const out=names.map(()=>Buffer.alloc(262144));let count=0,total=0;
   for(let i=0;i<128;i++){
     const p=(i*53+19)%128,idx=p%4,j=p>>2;
     const row=met[idx];assert.equal(row.name,names[idx]);assert.equal(row.bytes,262144);
     assert.equal(row.sha256,golden.files[idx]);
     const args=rangeFor(z,idx,j);
     const m=await mcp('runner_output_read',args);
     const d=m.data;assert.ok(d,JSON.stringify(m).slice(0,220));assert.equal(d.name,args.name);assert.equal(d.offset,args.offset);assert.equal(d.length,8192);
     assert.equal(d.sha256,row.sha256);assert.equal(d.chunk_sha256,chunks[idx][j]);
     const b=Buffer.from(d.base64,'base64');
     assert.equal(b.length,8192);assert.equal(sha(b),chunks[idx][j]);
     b.copy(out[idx],args.offset);total+=b.length;count++;
   }
   assert.equal(count,128);assert.equal(total,1048576);assert.deepEqual(out.map(b=>sha(b)),golden.files);
   const all=sha(Buffer.concat(out));assert.equal(all,golden.all);
   for(let i=0;i<4;i++)assert.ok(out[i].equals(expected[i]));
   const saved=met.map(m=>store.get('research-runner/v1/datasets/'+m.sha256));
   assert.ok(saved.every(x=>x&&x.data.byteLength===262144));
   assert.deepEqual(saved.map(item=>sha(item.data)),golden.files);
   metrics.physicalBytes=saved.reduce((n,m)=>n+m.data.byteLength,0);
   metrics.logicalReassembled=total;metrics.chunks=count;metrics.allHash=all;metrics.outputHashes=out.map(b=>sha(b));
   const again=await read(sourceTool,z.original);assert.equal(again.job_id,z.id);assert.equal(again.state,'succeeded');assert.equal(again.attempt_id,z.attempt_id);
   const after=await read('runner_continue',job(z));if(['rollup','archive'].includes(kind)){assert.equal(after.code,'unknown_job');}else{assert.equal(after.state,'succeeded');assert.equal(after.attempt_id,z.attempt_id);}metrics.continueResult=after.state??after.code;
   assert.deepEqual(mark(),before);
  }
  async function rollbackCheck(z){
   const before=mark();
   const res=await read('runner_result',job(z)),rec=await read('runner_request_receipt',fp(z));
   metrics.rollbackNamedResult=res.state??res.code;metrics.rollbackNamedReceipt=rec.state??rec.code;
   if(res.result){
    assert.deepEqual(res.result,z.done.result);assert.equal(res.attempt_id,z.attempt_id);
    assert.equal(res.stop_observed,true);
   }
   if(rec.attempt_id)assert.equal(rec.attempt_id,z.attempt_id);
   const oldRead=await mcp('runner_output_read',rangeFor(z,0,0));
   assert.ok(!oldRead?.data?.base64);metrics.oldOutputRoute=oldRead.rpc_error??oldRead.data?.code;
   const oldBinary=await mcp('runner_binary_read',{job_id:z.id,offset:0,length:8192});
   assert.ok(!oldBinary?.data?.base64);metrics.oldBinaryRoute=oldBinary.rpc_error??oldBinary.data?.code;
   const dup=await read(sourceTool,z.original);
   assert.notEqual(dup.state,'queued');metrics.oldDuplicate=dup.state??dup.code;
   const follow=await read('runner_continue',job(z));assert.notEqual(follow.state,'queued');
   if(follow.attempt_id) assert.equal(follow.attempt_id,z.attempt_id);
   const side=await read(sourceTool,{...z.original,inputs:{}});assert.equal(side.code,'idempotency_conflict');
   assert.deepEqual(mark(),before);
  }

  // Age data out via ordinary jobs, never by modifying hot records directly.

  async function refreshPast(count=24){

   for(let i=0;i<count;i++){
    const fresh=await runOne({code:'print(7)',request_id:'rb-filler-'+i},realGuest);global.gc?.();
    assert.equal(fresh.done.result.stdout,'7\n');
   }
   assert.equal(ledger().past.length,24);
   for(const r of [state.text,state.png,state.batch]){
    assert.ok(!ledger().past.find(j=>j.id===r.id));assert.ok(ledger().requests.find(j=>j.id===r.id));
   }
   metrics.hotPast=ledger().past.length;metrics.requests=ledger().requests.length;
  }
  async function afterOld(r){
   const before=mark();
   const sequence=[
    ['runner_request_receipt',fp(r)],['runner_result',job(r)],['runner_status',job(r)],['runner_continue',job(r)],
    [sourceTool,r.original],['runner_artifact_read',job(r)]];
   const observations=[];
   for(const [tool,args] of sequence){
    const z=await read(tool,args);
    observations.push([tool,z.state??z.code,z.attempt_id??null,z.result?.stdout?sha(z.result.stdout):null]);
    if(z.attempt_id) assert.equal(z.attempt_id,r.attempt_id);
    if(z.job_id) assert.equal(z.job_id,r.id);
    if(z.blob) assert.equal(sha(Buffer.from(z.blob,'base64')),sha(pngSeed));
    if(z.result) assert.deepEqual(z.result,r.done.result);
    if(z.state)assert.ok(['succeeded','result_not_retained'].includes(z.state));
    assert.deepEqual(mark(),before);
   }
   return observations;
  }

  // Simulated client disconnection: carry the first 64 chunks, not a server cursor.

  async function partialResume(r){
   const before=mark();
   const status=await read('runner_request_receipt',fp(r));
   const jobrec=await read('runner_result',job(r));
   for(const z of [status,jobrec]) {assert.equal(z.attempt_id,r.attempt_id);assert.equal(z.state,'succeeded');assert.equal(z.stop_observed,true);}
   const flow=kind==='resume'?state.half:{id:r.id,token:r.fingerprint,attempt:r.attempt_id,at:0,items:[],author:process.pid};
   if(kind==='resume'){
    assert.equal(flow.at,64);assert.equal(flow.id,r.id);assert.equal(flow.attempt,r.attempt_id);assert.equal(flow.token,r.fingerprint);assert.notEqual(flow.author,process.pid);
   }
   const checksums=new Set();let transferred=0;
   for(let i=0;i<flow.at;i++){
    const cached=flow.items[i];assert.equal(sha(cached),chunks[i%4][i>>2]);checksums.add(sha(cached));
   }
   const boundary=kind==='resume'?128:64;
   for(let i=flow.at;i<boundary;i++){
    const args=rangeFor(r,i%4,i>>2);
    const reply=(await mcp('runner_output_read',args)).data;
    assert.equal(reply.attempt_id,flow.attempt);assert.equal(reply.name,args.name);assert.equal(reply.offset,args.offset);
    const piece=Buffer.from(reply.base64,'base64');
    assert.equal(piece.length,8192);assert.equal(sha(piece),chunks[i%4][i>>2]);assert.ok(!checksums.has(reply.chunk_sha256));checksums.add(reply.chunk_sha256);
    flow.items[i]=piece;transferred+=piece.length;
   }
   assert.equal(checksums.size,boundary);assert.equal(transferred,524288);
   metrics.transferred=transferred;metrics.resumeOffset=flow.at*8192;
   metrics.wasInterrupted=kind==='resume';flow.at=boundary;state.half=flow;
   if(kind==='resume'){
    const joined=Buffer.concat(names.flatMap((_,j)=>flow.items.filter((b,i)=>i%4===j)));
    assert.equal(sha(joined),golden.all);metrics.resumedSha=sha(joined);
    delete state.half;
   }
   assert.deepEqual(mark(),before);
  }

  // Only a private synthetic object copy is altered; restore it even on assertion failure.

  async function stressFixture(z){
   const before=mark(),where='research-runner/v1/datasets/'+golden.files[0], original=store.get(where);
   const params=rangeFor(z,0,0);
   const stateBefore=() => [metrics.datasetBytes??0,metrics.datasetGets??0,metrics.consumed??0,metrics.ranges??0];
   const cases=[];
   const run=async(args,expectedCode)=>{
    const start=stateBefore();
    const m=(await mcp('runner_output_read',args)).data;
    if(expectedCode)assert.equal(m.code,expectedCode);
    else {const chunk=Buffer.from(m.base64,'base64');assert.equal(sha(chunk),sha(expected[0].subarray(args.offset,args.offset+args.length)));assert.equal(m.chunk_sha256,sha(chunk));}
    const end=stateBefore();
    const diff=end.map((v,i)=>v-start[i]);assert.deepEqual(diff,[262144,1,262144,0]);
    cases.push({offset:args.offset,length:args.length,code:m.code??'success',actualRead:diff[2]});
   };
   await run({...params,length:1});
   await run({...params,offset:8189});
   await run({...params,offset:262143,length:1});
   const altered=Uint8Array.from(original.data);altered[altered.length-1]^=1;store.set(where,{...original,data:altered});
   try {await run({...params,length:1},'artifact_integrity_mismatch');}
   finally {store.set(where,original);}
   await run({...params,length:1});
   metrics.audit=cases;
   assert.deepEqual(mark(),before);
  }

  // Exercise normal runner submit/continue, receipt and MCP read paths.

  const cap=await read('runner_capabilities',{});
  metrics.build=cap.runtime_build?.sha256??cap.runtime_build;
  assert.equal(stamp,metrics.build);
  if(kind==='init'){
   state.png=await runOne(oldRequest,realGuest);
   state.text=await runOne(oldTextRequest,realGuest);
   assert.equal(state.text.done.result.stdout,'不変 Δ = 7\n');
   assert.equal(state.png.done.result.stdout,'保持\n');
  }
  if(kind==='rollup'){
   await refreshPast(24);
  }
  if(kind==='archive'||kind==='rollup'){
   metrics.oldPng=await afterOld(state.png);
   metrics.oldText=await afterOld(state.text);
   metrics.namedStatus=await afterOld(state.batch);
  }else{
   await oldCheck(state.png,true);
   await oldCheck(state.text);
  }

  if(kind==='write'){
   state.batch=await runOne(namedRequest,realGuest);
   assert.equal(state.batch.done.result.stdout,'complete\n');
   assert.deepEqual(state.batch.done.execution_manifest.outputs.map(x=>x.name),names);
  }
  if(state.batch){
   if(kind==='audit')await stressFixture(state.batch);
   else if(kind==='half'||kind==='resume')await partialResume(state.batch);
   else if(cap.named_outputs?.count===4)await batchRead(state.batch);else await rollbackCheck(state.batch);
  }
  if(!['write','init','rollup'].includes(kind))assert.equal(metrics.overwriteAttempts+metrics.guests+metrics.schedules,0);

  if(state.png) {
   const png=[...store.entries()].find(([k])=>k.includes('/artifacts/'+state.png.id+'/'));
   assert.ok(png);assert.equal(sha(png[1].data),sha(pngSeed));metrics.originalStoragePng=png[1].data.byteLength;
   for(const r of [state.png,state.text]){
    const id=[...store.entries()].find(([k])=>k.includes('/terminal/'+r.id+'/'));
    assert.ok(id);const saved=JSON.parse(id[1].data);
    assert.equal(saved.attempt_id,r.attempt_id);assert.equal(saved.stop_observed,true);
    assert.deepEqual(saved.outcome.result,r.done.result);
   }
   metrics.originalTerminals=2;
  }
  if(state.batch){
   const arc=store.get('research-runner/v1/archived-result/'+state.batch.id+'.json');
   assert.ok(arc);assert.deepEqual(JSON.parse(arc.data).result,state.batch.done.result);
   metrics.retainedBytes=0;
   for(const [i,file] of golden.files.entries()){
    const d=store.get('research-runner/v1/datasets/'+file).data;
    assert.equal(sha(d),file);metrics.retainedBytes+=d.byteLength;
   }
   assert.equal(metrics.retainedBytes,1048576);
  }
  metrics.stateDigest=digest();
  output({state,metrics});
}

await main(process.argv.slice(2));
