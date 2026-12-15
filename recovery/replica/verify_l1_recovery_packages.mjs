import {checkRecoveryBoundaries} from "./test_l1_recovery_boundaries.mjs";
// Offline verification only. No Sites calls, HTTP client, guest runs or hosted storage.
// Read only the four exact reconstructed packages below. No arbitrary scripts.
// Usage: node verify_l1_recovery_packages.mjs V68 HELD_V68 NAMED HELD_NAMED
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {lstatSync, readdirSync, readFileSync, realpathSync} from "node:fs";
import {join, resolve} from "node:path";
import {checkSyntheticRestoration, checkRunnerReadback} from "./test_l1_recovery_view.mjs";

const builds = [
  ["v68",        "a8db995fed08c4f0b9e81fa763e44b929080354c929ce404053160c78712caaf", false],
  ["held-v68",   "2a28854e453ce1d13dff9870e3138e4b07504b05b54c4671e5f84ac7e6c5c5b3", false],
  ["named",      "bd17fade4f7e0b63c50270d93974f03c8b7aec7e8470f3639dade80933a21725", true],
  ["held-named", "dd86577588a59b4e73d3e2d87f9919b59b3a50e5de6666977eeb0f9c5fd97090", true]
];
const tree = "054af642a9f5bf5f26bfdec6b4c327955e8de51a4804e927a0d5a19b7b4020e0";
const dirs = new Set(["vendor","vendor/stablelib","wasi","wasi/notices","wasi/shim","wasi/shim/dist"]);
const sha = data => createHash("sha256").update(data).digest("hex");
const moduleURL = text => "data:text/javascript;base64,"+Buffer.from(text).toString("base64");

// Match the emitted LX package digest, which excludes only the first line
// carrying that digest. Check every name before reading file contents. Keep
// only the verified modules required for reading; never import from disk.
function verify(folder, expected) {
  const root = resolve(folder,"dist/server");
  assert.equal(realpathSync(root),root);
  const names = [], files = new Map();
  function walk(prefix) {
    const entries = readdirSync(join(root,prefix), {withFileTypes:true});
    assert(entries.length <= 110);
    for (const e of entries.sort((a,b) => a.name < b.name ? -1 : a.name > b.name ? 1 : 0)) {
      const name = prefix+e.name;
      if (e.isDirectory()) {
        assert(dirs.has(name));
        walk(name+"/");
      } else {
        assert(e.isFile() && names.length < 104);
        names.push(name);
      }
    }
  }
  walk("");
  assert.equal(sha(JSON.stringify(names)),tree);
  const hash = createHash("sha256");
  let total = 0;
  for (const name of names) {
    const path = join(root,name), stat = lstatSync(path);
    total += stat.size;
    assert(stat.isFile() && total <= 64*1024*1024);
    const raw = readFileSync(path);
    assert.equal(raw.length,stat.size);
    let data = raw;
    if (name === "index.js") {
      const first = Buffer.from('const l1BuildRuntimeDigest = "'+expected+'";\n');
      assert(raw.subarray(0,first.length).equals(first));
      data = raw.subarray(first.length);
    }
    hash.update(JSON.stringify([name,sha(data)])+"\n");
    if (name === "index.js" || name === "l1-fixed.wasm" || name.startsWith("vendor/stablelib/"))
      files.set(name,raw);
  }
  assert.equal(hash.digest("hex"),expected);
  return files;
}

let blocked = 0;
function deny() { blocked++; throw Error("offline read only"); }
async function load(files) {
  // Adapt module URLs and WASM imports for Node; trap all dynamic guest
  // loads. Stablelib comes only from the bytes already verified above.
  function vendor(name) {
    const source = files.get("vendor/stablelib/"+name+".mjs").toString("utf8");
    return moduleURL(source.replace(/from "\.\/(int|binary|wipe)\.mjs"/g,
      (_,dep) => "from "+JSON.stringify(vendor(dep))));
  }
  const source = files.get("index.js").toString("utf8")
    .replace('import l1FixedModule from "./l1-fixed.wasm";',
      'const l1FixedModule=new WebAssembly.Module(Uint8Array.from('+
       JSON.stringify([...files.get("l1-fixed.wasm")])+'));')
    .replace('from "./vendor/stablelib/sha256.mjs";','from '+JSON.stringify(vendor("sha256"))+';')
    .replace(/import\("\.\/[^"]+"\)/g,"globalThis.__lxNoGuest()");
  assert(!/\bimport\s*\(/.test(source));
  const mod = await import(moduleURL(source));
  assert.equal(typeof mod.researchCall,"function");
  assert.equal(typeof mod.default.fetch,"function");
  return mod;
}

// Construct a request in memory and call the Worker method directly.
// Using a global network fetch instead is a test failure.
async function test(mod, named) {
  const direct = await checkRunnerReadback(mod.researchCall,named);
  let id = 0;
  const rpc = await checkRunnerReadback(async (bucket,name,args,ctx) => {
    const request = new Request("https://fixture.invalid/mcp", {
      method:"POST",headers:{"content-type":"application/json"},
      body:JSON.stringify({jsonrpc:"2.0",id:++id,method:"tools/call",params:{name,arguments:args}})
    });
    const response = await mod.default.fetch(request,{PROBE_LOG:bucket},ctx);
    assert.equal(response.status,200);
    const data = await response.json();
    assert.equal(data.id,id);
    assert(!data.error && !data.result.isError);
    const dto = data.result.structuredContent;
    if (name === "runner_artifact_read") {
      const resource = data.result.content[0].resource;
      assert.equal(resource.mimeType,"image/png");
      return {...dto,blob:resource.blob};
    }
    return dto;
  },named);
  assert.deepEqual(rpc,direct);
  assert.equal(rpc.reads,named ? 16 : 15);
  assert.equal(blocked,0);
  return {direct,rpc};
}

async function main() {
  const folders = process.argv.slice(2);
  if (folders.length !== builds.length || folders.some(s => !s || s.startsWith("-"))) {
    console.error("Usage: node verify_l1_recovery_packages.mjs V68 HELD_V68 NAMED HELD_NAMED");
    process.exitCode = 2;
    return;
  }
  globalThis.fetch = globalThis.__lxNoGuest = deny;
  const packages = builds.map(([,digest],i) => verify(folders[i],digest));
  const fixture = await checkSyntheticRestoration();
  const results = [];
  for (const [i,[label,build,named]] of builds.entries()) {
    const mod = await load(packages[i]);
    const checks = await test(mod,named);
    const boundaries = await checkRecoveryBoundaries(mod.default.fetch,named);
    results.push({label,build,...checks,boundaries});
  }
  console.log(JSON.stringify({scope:"offline_sealed_synthetic_view",fixture,results,blocked}));
}
main().catch(() => {
  // Do not leak local paths, module bodies, data, or credentials via exceptions.
  console.error("L1 offline recovery check failed: verify paths, exact package identities and reader contract.");
  process.exitCode = 1;
});
