// Local WASI v56. Never dispatch automatically; verification is the default.
import { createHash } from 'node:crypto';
import { closeSync, fsyncSync, lstatSync, openSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';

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
const zip = pin(resolve(here, 'xarray-stdlib.zip'), 'af6ae2865ca2a7ccde7400435ce62a387b7cf12ffe3c9b265166ac1ddc92437b');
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
const source = pin(resolve(here,'fixture.py'),'99a988af5417e0bb4a9ecc97dd5d3ae1c26dadad8b5e05b68bc9697db3b2d90b');
const verifier = pin(resolve(here,'oracle.py'),'dfbf2038a65d123c6c7dfcde71892c010d4a63dc29b51c0595f1348b1c7c6564');
const project = pin(resolve(here,'einstats.zip'),'27c05ce8fcb87c5abfdc42d85b1a523d5094ebb9b8d3ddca6956fd712774c98d');
assert.ok(source.length < 16384 && !source.includes(0));

// For this pinned WASM the memory section declares one memory with
// 640 initial and 1,536 maximum 64 KiB pages. Do not substitute another pair.
const module = new WebAssembly.Module(wasm);
assert.ok(WebAssembly.Module.imports(module).every(x =>
  x.kind === 'function' && x.module === 'wasi_snapshot_preview1'));
assert.deepEqual(WebAssembly.Module.exports(module).map(x=>x.name),
                 ['memory','_start','__l1_remaining']);
const caps = {
  node:process.version, scope:'local WASI v56; xarray-einstats 0.11.0 calibration on pinned archived xarray 2026.9.0', hosted:false,
  wasm_sha256:digest(wasm), zip_sha256:digest(zip), fonts_sha256:digest(fonts),
  manifest_sha256:digest(manifest), loader_sha256:digest(policy), shim_inventory_sha256:shim,
  project_sha256:digest(project),source_sha256:digest(source), verifier_sha256:digest(verifier),
  runner_sha256:digest(readFileSync(fileURLToPath(import.meta.url))),
  fuel_cap:650000000, memory_cap_mib:96, stdout_cap:4000, stderr_cap:2000
};
globalThis.fetch = () => {throw Error('offline only');};
const { createWasiRunner } = await import(pathToFileURL(loader).href);
const run = createWasiRunner(module, zip, fonts, paths);
if (mode === '--verify-only') {
  console.log(JSON.stringify(caps));
  process.exit(0);
}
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
record('started.json', {...caps, state:'pending_or_started'});
const t = performance.now();
const result = run(source.toString('utf8'), {fuel:caps.fuel_cap,projectFiles:[{name:'project.zip',data:project}]});
const elapsed = Number((performance.now()-t).toFixed(3));
const receipt = {...caps, guest_calls:1, stop_observed:true, run_ms_excluding_compile:elapsed,
  stdout_sha256:digest(result.stdout), stdout_bytes:Buffer.byteLength(result.stdout),
  ...result};
record('terminal.json', receipt);
console.log(JSON.stringify({exit:result.exit_code, stop:receipt.stop_observed,
  stdout_bytes:receipt.stdout_bytes, stdout_sha256:receipt.stdout_sha256,
  fuel:result.fuel_used, run_ms_excluding_compile:elapsed, stderr:result.stderr}));
assert.ok(result.exit_code===0 && !result.termination);
assert.ok(receipt.stdout_bytes < caps.stdout_cap);
