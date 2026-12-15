// Synthetic L1 restore rehearsal, not an endpoint or an R2 client.
// Uses Web APIs only. Every byte and key is fabricated here. No fetch, file,
// process, account, deployment or live object input. Imports are test-only:
// a caller can pass the trusted recovered runner function to the final test.
const enc = new TextEncoder();
const dec = new TextDecoder("utf-8", {fatal: true});
const day = 86_400_000;
const v68 = "a8db995fed08c4f0b9e81fa763e44b929080354c929ce404053160c78712caaf";
// Historical dummy-suffix fixture identity, not the current candidate.
const named = "a9b87adf13bd40c6cfded8b5fdfd5b3a53d0f691b58d48713952fc47b1f99ffa";
const pinned = new Map([
  [v68, "90646152a4035660c785e6025b92ed1f77c35351ba6e4ebfacd455c17bc15b00"],
  [named, "0a18bb4c576e589622e9c9b5df3bff24d605bcd8e55f5643b6991d94f929547d"]
]);
const root = "research-runner/";
const base = root + "v1/";
const index = root + "v3/dataset-index/";
const transfer = root + "v2/transfers/";
const state = base + "state.json";
const work = base + "workspace.json";
const snap = root + "maintenance-snapshots/v1/synthetic-only/";
const start = snap + "START", manifest = snap + "manifest.json", seal = snap + "COMMITTED";
const type = "application/octet-stream";
const png = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=";
const bytes = x => enc.encode(x);
const id = i => i.toString(16).padStart(32, "0");
const sha = async data => Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", data)),
  b => b.toString(16).padStart(2, "0")).join("");
const json = value => bytes(JSON.stringify(value, (_k, v) =>
  !v || typeof v !== "object" || Array.isArray(v) ? v :
    Object.fromEntries(Object.keys(v).sort().map(k => [k, v[k]]))));
function check(ok) { if (!ok) throw Error("synthetic restoration refused"); }
async function refuses(fn) {
  try { await fn(); } catch (e) {
    if (e.message === "synthetic restoration refused") return;
    throw e;
  }
  throw Error("negative control accepted");
}

// Independently reproduce test_l1_checkpoint.py's two SMALL canonical fixtures.
// No Python dependency at runtime. Fixed-epoch digests bind all rows and bytes.
async function synthetic(build, now) {
  check(pinned.has(build) && Number.isSafeInteger(now));
  const rows = [], store = new Map(), past = [], requests = [], uploads = [];
  const add = async (key, value, mime = "application/json") => {
    const b = value instanceof Uint8Array ? value : json(value);
    const h = await sha(b);
    check(!rows.some(r => r[0] === key));
    rows.push([key, "fixture-1", mime, b.length, h]);
    if (!store.has(snap + h)) store.set(snap + h, b.slice());
  };
  await add(work, {files:[{name:"x.txt",content:"x",bytes:1,sha256:await sha(bytes("x"))}]});
  for (let i = 1; i <= (build === named ? 3 : 2); ++i) {
    const job = id(i), attempt = id(10+i);
    const finish = now - (i === 1 ? 100 : day + i);
    const req = {id:job,request_id:"fixture-"+i,fingerprint:await sha(Uint8Array.of(i)),
      submitted_at:finish-1};
    requests.push(req);
    const result = {exit_code:0,stdout:"ok\n"};
    const m = {runtime_build:i === 3 ? named : v68,request_fingerprint:req.fingerprint};
    if (i === 1) {
      const b = Uint8Array.from(atob(png), c => c.charCodeAt(0)), h = await sha(b);
      m.artifact = {mime_type:"image/png",max_bytes:65536};
      await add(base+"artifacts/"+job+"/"+attempt+"/"+h, b, "image/png");
      result.artifact = {sha256:h,bytes:b.length,filename:"plot.png",mime_type:"image/png",
        width:1,height:1};
    }
    if (i === 3) {
      const b = bytes("42"), h = await sha(b);
      m.result_retention = "archived";
      m.outputs = [{name:"answer",max_bytes:16,mime_type:type}];
      await add(base+"datasets/"+h, b, type);
      result.binary_outputs = [{name:"answer",bytes:b.length,dataset_id:h,sha256:h,mime_type:type}];
    }
    const outcome = {state:"succeeded",result};
    await add(base+"terminal/"+job+"/"+attempt+".json", {job_id:job,attempt_id:attempt,
      stop_observed:true,finished_at:finish,outcome});
    const done = {...req,...outcome,attempt_id:attempt,finished_at:finish,
      stop_observed:true,execution_manifest:m};
    if (i === 1) past.push(done);
    if (i === 3) await add(base+"archived-result/"+job+".json", done);
  }
  await add(state, {active:null,past,requests});
  for (const indexed of [false,true]) {
    const text = indexed ? "fixture-index" : "fixture-raw";
    const b = bytes(text), h = await sha(b), u = await sha(bytes("id-"+text));
    const p = transfer+u+"/", parts = [{offset:0,bytes:b.length,hash:h}];
    await add(p+"parts/0/"+h, b, type);
    await add(p+"state", {state:"verified",bytes:b.length,sha256:h,offset:b.length,
      parts,expires_at:now+day,raw:true,index:indexed});
    if (indexed) await add(index+h+".json", {schema:"l1-dataset-index/v1",upload_id:u,
      sha256:h,bytes:b.length,block_bytes:4*1024*1024,parts});
    else await add(base+"datasets/"+h, b, type);
    uploads.push({u,h,text});
  }
  rows.sort(([a],[b]) => a < b ? -1 : a > b ? 1 : 0);
  const body = json({scope:"synthetic-only",identity:{build,project:"synthetic-project",
    binding:"synthetic-private-store",frozen:true,ready:true,unresolved:0,private:true},
    objects:rows});
  const digest = await sha(body);
  if (now === day * 3) check(digest === pinned.get(build));
  const staged = new Map([[start,bytes(digest)],...store,[manifest,body],[seal,bytes(digest)]]);
  // The only expected absences: direct data may not have an index, and a
  // cold request without retained content may not have an archive.
  const absent = new Set([index+uploads[0].h+".json",base+"archived-result/"+id(2)+".json"]);
  return {staged,digest,absent,uploads,requests};
}

// This adapter NEVER falls through to a live store. Version, metadata,
// lengths and digests are pinned by an independent trusted manifest digest.
// It only accepts one of the private synthetic fixtures produced above.
async function view(staged, expected, absent) {
  const checkSeal = async () => {
    check(staged.has(start) && staged.has(seal) && staged.has(manifest));
    check(dec.decode(staged.get(start)) === expected && dec.decode(staged.get(seal)) === expected);
    check(await sha(staged.get(manifest)) === expected);
  };
  await checkSeal();
  const meta = JSON.parse(dec.decode(staged.get(manifest)));
  check(meta.scope === "synthetic-only" && meta.identity.project === "synthetic-project"
    && meta.identity.binding === "synthetic-private-store" && pinned.has(meta.identity.build));
  const rows = new Map(), expectedKeys = new Set([start,manifest,seal]);
  for (const [key,version,mime,size,h] of meta.objects) {
    check(!rows.has(key) && !absent.has(key) && version === "fixture-1");
    const path = snap+h;
    expectedKeys.add(path);
    rows.set(key,{path,mime,size,h});
  }
  check(staged.size === expectedKeys.size && [...staged.keys()].every(k => expectedKeys.has(k)));
  const read = async key => {
    await checkSeal();
    if (absent.has(key)) return null;
    check(rows.has(key));
    const {path,mime,size,h} = rows.get(key);
    const data = staged.get(path)?.slice();
    check(data && data.length === size && await sha(data) === h);
    return {data,meta:{size,etag:h,httpMetadata:{contentType:mime}}};
  };
  for (const key of rows.keys()) await read(key);
  const bucket = {
    async head(key) { return (await read(key))?.meta ?? null; },
    async get(key, options) {
      const object = await read(key);
      if (!object) return null;
      const range = options?.range;
      check(!options || Object.keys(options).length === 1 && !!range);
      let data = object.data;
      if (range) {
        const {offset,length} = range;
        check(Object.keys(range).length === 2 && Number.isSafeInteger(offset) && offset >= 0
          && Number.isSafeInteger(length) && length > 0 && offset <= data.length-length);
        data = data.slice(offset,offset+length);
      }
      return {...object.meta,...(range ? {range:{...range}} : {}),
        json:async () => JSON.parse(dec.decode(data)),
        arrayBuffer:async () => data.slice().buffer,
        body:new ReadableStream({start(c){c.enqueue(data.slice());c.close();}})};
    }
  };
  return Object.freeze(bucket);
}

// Exhaust the single-writer interleavings. An older accepted writer can
// commit AFTER both inventories, even if its ACK precedes the seal.
function checkFence() {
  let merged = 0, prior = 0, stale = 0, staleLate = 0, clean = 0;
  function visit(a,b,s) {
    if (a) visit(a.slice(1),b,s+a[0]);
    if (b) visit(a,b.slice(1),s+b[0]);
    if (a || b) return;
    merged++;
    const before = (x,y) => s.indexOf(x) < s.indexOf(y);
    if (!before("A","C")) return;  // new admissions refused
    prior++;
    const same = before("P","0") || before("1","P");
    if (same && before("1","P")) {
      stale++;
      if (before("K","S")) staleLate++;
    }
    if (before("K","0")) {
      check(same && before("P","0"));
      clean++;
    }
  }
  visit("APK","C01S","");  // Admit, aPply, acK / Close, scans 0/1, Seal
  check(merged === 35 && prior === 15 && stale === 3 && staleLate === 1 && clean === 3);
  return {merged,prior,stale,staleLate,clean,held:prior-clean};
}

export async function checkSyntheticRestoration() {
  let failures = 0;
  const reject = async fn => { await refuses(fn); failures++; };
  for (const build of [v68,named]) {
    const {staged,digest,absent,uploads} = await synthetic(build, day*3);
    const open = s => view(s,digest,absent);
    const b = await open(staged);
    check(Object.keys(b).sort().join(",") === "get,head" && Object.isFrozen(b));
    check((await (await b.get(state)).json()).active === null);
    check((await (await b.get(work)).json()).files[0].content === "x");
    check(await b.get(index+uploads[0].h+".json") === null);
    const raw = base+"datasets/"+uploads[0].h;
    check(dec.decode(await (await b.get(raw,{range:{offset:1,length:3}})).arrayBuffer()) === "ixt");
    const changed = new Uint8Array(await (await b.get(raw)).arrayBuffer());
    changed[0] ^= 1;
    check(dec.decode(await (await b.get(raw)).arrayBuffer()) === uploads[0].text);
    for (const k of staged.keys()) {
      const lost = new Map(staged); lost.delete(k);
      await reject(() => open(lost));
      const corrupted = new Map(staged);
      const data = corrupted.get(k).slice(); data[0] ^= 1;
      corrupted.set(k,data);
      await reject(() => open(corrupted));
    }
    await reject(() => open(new Map([...staged,[snap+"unplanned",bytes("x")]])));
    for (const k of ["other",snap+"START",base+"diagnostics/sample",base+"datasets/../state.json"])
      await reject(() => b.get(k));
    for (const [offset,length] of [[-1,1],[0,0],[0,12],[1.5,2],[1,Number.MAX_SAFE_INTEGER]])
      await reject(() => b.get(raw,{range:{offset,length}}));
    const bad = new Map(staged);
    const ledger = JSON.parse(dec.decode(bad.get(manifest)));
    ledger.objects[0][0] = base+"diagnostics/other";
    const m = json(ledger), h = bytes(await sha(m));
    bad.set(manifest,m); bad.set(start,h); bad.set(seal,h);
    await reject(() => open(bad));
    const replaced = new Map(staged);
    const active = await open(replaced);
    replaced.set(snap+uploads[0].h,bytes("stale"));
    await reject(() => active.get(raw));
    replaced.delete(seal);
    await reject(() => active.get(state));
  }
  return {synthetic:true,pinned_manifests:2,rejected:failures,fence:checkFence()};
}

// Pass ONLY a trusted local researchCall function. This exercises actual
// reader logic, not a live job, live storage, or a candidate runtime build.
export async function checkRunnerReadback(researchCall, supportsNamed) {
  check(typeof researchCall === "function" && typeof supportsNamed === "boolean");
  let reads = 0, writes = 0, starts = 0, checks = 0;
  for (const build of [v68,named]) {
    const {staged,digest,absent,uploads,requests} = await synthetic(build, Date.now());
    const b = await view(staged,digest,absent);
    const refuseWrite = () => { writes++; throw Error("unexpected write"); };
    const noWork = () => { starts++; throw Error("unexpected dispatch"); };
    const store = Object.freeze({...b,put:refuseWrite,delete:refuseWrite,
      createMultipartUpload:refuseWrite,resumeMultipartUpload:refuseWrite});
    const call = async (name,args) => {
      reads++;
      return researchCall(store,name,args,{waitUntil:noWork},noWork);
    };
    const pass = ok => { check(ok); checks++; };
    const first = requests[0];
    const receipt = await call("runner_request_receipt",
      {request_id:first.request_id,expected_fingerprint:first.fingerprint});
    pass(receipt.state === "succeeded" && receipt.stop_observed === true
      && receipt.job_id === id(1) && receipt.attempt_id === id(11));
    const result = await call("runner_result",{job_id:id(1)});
    pass(result.result?.stdout === "ok\n" && result.stop_observed === true);
    const image = await call("runner_artifact_read",{job_id:id(1)});
    pass(image.blob === png && image.mime_type === "image/png");
    const cold = await call("runner_request_receipt",{request_id:requests[1].request_id});
    pass(cold.state === "result_not_retained" && cold.dispatch === "not_requested");
    const file = await call("runner_workspace_read",{name:"x.txt"});
    pass(file.content === "x" && file.sha256 === await sha(bytes("x")));
    for (const {u,h,text} of uploads) {
      const r = await call("runner_transfer_read",{upload_id:u,offset_bytes:0,length_bytes:text.length});
      pass(r.dataset_id === h && r.sha256 === h && atob(r.base64) === text);
    }
    if (build === named) {
      const old = await call("runner_result",{job_id:id(3)});
      if (supportsNamed) {
        pass(old.state === "succeeded" && old.stop_observed === true);
        const part = await call("runner_output_read",{job_id:id(3),name:"answer",offset:0,length:2});
        pass(part.name === "answer" && part.chunk_sha256 === await sha(bytes("42"))
          && atob(part.base64) === "42");
      } else pass(old.state === "result_not_retained");
    }
    check(!writes && !starts && await sha(staged.get(manifest)) === digest);
  }
  return {synthetic:true,archive_readable:supportsNamed,reads,writes,starts,checks};
}
