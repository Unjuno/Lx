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
const wasm = pin(metered, 'bb878c60818deec9fc1fccbba1879b1a72ace341633ad28131740086095d2066');
const zip = pin(resolve(here, '../rich-sensor/rich-stdlib.zip'), 'dd754d7bff2e91c392d05e0a2413c1440dece63858d4a6dbfe24bc9ed0475864');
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
const source = pin(resolve(here,'fixture.py'),'790bdb5471600ed94fffcdb51b1094126edcbb4e4987ff0c4d5c4459ddb2a14b');
const verifier = pin(resolve(here,'oracle.py'),'25f8b0edee739d37c0805ab76ca1f2001a87df45489475750273a7f81edc40a7');
assert.ok(source.length < 16384 && !source.includes(0));

// For this pinned WASM the memory section declares one memory with
// 640 initial and 1,536 maximum 64 KiB pages. Do not substitute another pair.
const module = new WebAssembly.Module(wasm);
assert.ok(WebAssembly.Module.imports(module).every(x =>
  x.kind === 'function' && x.module === 'wasi_snapshot_preview1'));
assert.deepEqual(WebAssembly.Module.exports(module).map(x=>x.name),
                 ['memory','_start','__l1_remaining']);
const caps = {
  node:process.version, scope:'local WASI v56; upstream Markdown parser and Pygments scientific report; no SQL execution/Sites', hosted:false,
  wasm_sha256:digest(wasm), zip_sha256:digest(zip), fonts_sha256:digest(fonts),
  manifest_sha256:digest(manifest), loader_sha256:digest(policy), shim_inventory_sha256:shim,
  source_sha256:digest(source), verifier_sha256:digest(verifier),
  runner_sha256:digest(readFileSync(fileURLToPath(import.meta.url))),
  fuel_cap:250000000, memory_cap_mib:96, stdout_cap:4000, stderr_cap:2000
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
const result = run(source.toString('utf8'), {fuel:caps.fuel_cap});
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
