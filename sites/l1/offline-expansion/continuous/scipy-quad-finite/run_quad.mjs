// Local WASI v56. Never dispatch automatically; verification is the default.
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, closeSync, fsyncSync, lstatSync, openSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';

const [, , runtime, metered, assets, mode = '--verify-only', journal] = process.argv;
assert.ok(runtime && metered && assets);
assert.ok(mode === '--verify-only' ? !journal : mode === '--run' && journal);
const here = dirname(fileURLToPath(import.meta.url));
const digest = data => createHash('sha256').update(data).digest('hex');
const pin = (name, expected) => {
  assert.ok(lstatSync(name).isFile(), name);
  const raw = readFileSync(name);
  assert.equal(digest(raw), expected, name);
  return raw;
};
const wasm = pin(metered, '03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652');
const zip = pin(resolve(assets, 'python.zip'), 'b318959a4af86e1dff1c9575d342e1b1107d670ad8e53d0395bc27a079f4c811');
const fonts = pin(resolve(assets, 'fonts.raw'), '4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776');
const manifest = pin(resolve(assets, 'runtime-archive.json'), '4564d0d078787e2a80160853585b7f78c8d6763ada820f70cde593a3c948b038');
const paths = JSON.parse(manifest).paths;
assert.equal(Object.keys(paths).length, 204);
const loader = resolve(runtime, 'site-wasi-runtime.mjs');
const policy = pin(loader, '4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5');
pin(resolve(runtime,'shim/package.json'),'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c');
const inventory = readdirSync(resolve(runtime,'shim/dist')).sort().map(name => {
  const path = resolve(runtime,'shim/dist',name);
  assert.ok(lstatSync(path).isFile(), name);
  return [name,digest(readFileSync(path))];
});
const shim = digest(JSON.stringify(inventory));
assert.equal(shim, '699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
const source = pin(resolve(here,'fixture.py'),'5f12bc9fe730a6f68424839413392e1606c0d38de850fa33fd976211df99df79');
const verifier = pin(resolve(here,'oracle.py'),'54ffee869560a326497ffe0ddedd831bd7d49ac7c497d483102187b2fade04e8');
assert.ok(source.length < 16384 && !source.includes(0));

// For this pinned WASM the memory section declares one memory with
// 640 initial and 1,536 maximum 64 KiB pages. Do not substitute another pair.
function uleb(b,at){
  let n=0;
  for(let k=0;k<5;k++){assert.ok(at<b.length);const x=b[at++];n+=(x&127)*2**(7*k);if(!(x&128)){assert.ok(n<=0xffffffff);return [n,at];}}
  throw Error('invalid Wasm LEB');
}
const sections=new Map();
for(let at=8;at<wasm.length;){
  const id=wasm[at++];const [size,next]=uleb(wasm,at);at=next;
  assert.ok(at+size<=wasm.length && (id===0 || !sections.has(id)));
  if(id)sections.set(id,wasm.subarray(at,at+size)); at+=size;
}
assert.ok(!sections.has(8));
assert.deepEqual(sections.get(5),Buffer.from([1,1,0x80,5,0x80,12]));
assert.ok(sections.get(11).includes(Buffer.from('scipy.integrate._quadpack\0')));

const module = new WebAssembly.Module(wasm);
assert.ok(WebAssembly.Module.imports(module).every(x =>
  x.kind === 'function' && x.module === 'wasi_snapshot_preview1'));
assert.deepEqual(WebAssembly.Module.exports(module).map(x=>x.name),
                 ['memory','_start','__l1_remaining']);
const caps = {
  node:process.version, scope:'local WASI v56; genuine SciPy 1.18.1 finite QUADPACK; not scipy.stats or PyMC', hosted:false,
  wasm_sha256:digest(wasm), zip_sha256:digest(zip), fonts_sha256:digest(fonts),
  manifest_sha256:digest(manifest), loader_sha256:digest(policy), shim_inventory_sha256:shim,
  source_sha256:digest(source), verifier_sha256:digest(verifier),
  runner_sha256:digest(readFileSync(fileURLToPath(import.meta.url))),
  fuel_cap:650000000, memory_cap_mib:96, stdout_cap:4000, stderr_cap:2000
};
globalThis.fetch = () => {throw Error('offline only');};
const { createWasiRunner } = await import(pathToFileURL(loader).href);
const run = createWasiRunner(module, zip, fonts, paths);
if (mode === '--verify-only') {
  console.log(JSON.stringify({...caps,admitted:true,guest_called:false}));
  process.exit(0);
}
assert.ok(!existsSync(journal),'Existing attempt: no replay');
mkdirSync(journal,{mode:0o700});
const dir = lstatSync(journal);
assert.ok(dir.isDirectory() && dir.uid === process.getuid() && (dir.mode & 0o077) === 0);
assert.equal(readdirSync(journal).length, 0, 'Existing attempt: inspect it, do not repeat.');
function record(name, details) {
  const fd = openSync(resolve(journal, name), 'wx', 0o600);
  try { writeFileSync(fd, JSON.stringify(details, null, 2)+'\n'); fsyncSync(fd); }
  finally { closeSync(fd); }
  const d = openSync(journal, 'r');
  try { fsyncSync(d); } finally { closeSync(d); }
}
record('started.json', {...caps, state:'pending_or_started', utc:new Date().toISOString()});
const t = performance.now();
const result = run(source.toString('utf8'), {fuel:caps.fuel_cap});
const elapsed = Number((performance.now()-t).toFixed(3));
const check=spawnSync('python3',['-BI',resolve(here,'oracle.py')],{input:result.stdout,encoding:'utf8',timeout:5000});
const verified=result.exit_code===0 && result.termination===null && result.stderr==='' &&
 Number.isInteger(result.fuel_used) && result.fuel_used>0 && result.fuel_used<=caps.fuel_cap &&
 Buffer.byteLength(result.stdout)<caps.stdout_cap && check.status===0;
const receipt = {...caps, guest_calls:1, stop_observed:true, verified,
  scipy_stats_tested:false,pymc_tested:false,run_ms_excluding_compile:elapsed,
  stdout_sha256:digest(result.stdout), stdout_bytes:Buffer.byteLength(result.stdout),
  oracle:verified?JSON.parse(check.stdout):null, oracle_error:verified?null:check.stderr?.slice(0,500),
  ...result};
record('terminal.json', receipt);
console.log(JSON.stringify(receipt));
if(!verified)process.exitCode=1;
