/** Single legacy 1D execution; re-read solely from the local retained result. */
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash, randomBytes} from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {readDiskArchive} from '../../legacy-numpy-scipy-pandas/archive_smoke.mjs';

const self = fileURLToPath(import.meta.url);
const here = path.dirname(self);
const hash = b => createHash('sha256').update(b).digest('hex');
const pin = {
  baseline_wasm: '7109a7980aa3450683b28132254628c9957e6d28a7665448d95e8204692a07b6',
  baseline_zip: '94cc47c737de59e47c282ef0dfd2e9670de01b0641a39cb283cf980c63b8b0ff',
  fixture: '18e3048d09cc551f295818eda069c1a921dea82ff35dc247563e36bc7e88ccba',
  oracle: 'be02f4995b42d6a529f080d7003e781c9456755a9fca61be4c25ddb199161323',
  loader: '4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5',
  shimPackage: '4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c',
  shim: '699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9',
};
const maxFuel = 650_000_000;
const byteCap = 32 * 1024 * 1024;
function read(file, cap) {
  const st = fs.lstatSync(file);
  assert(st.isFile() && st.size > 0 && st.size <= cap, 'local input cap');
  const bytes = fs.readFileSync(file);
  assert.equal(bytes.length, st.size, 'file changed during read');
  return bytes;
}
function exact(file, expected, cap) {
  const b = read(file, cap);
  assert.equal(hash(b), expected, path.basename(file) + ': SHA-256');
  return b;
}
function syncDir(dir) {
  const fd = fs.openSync(dir, 'r');
  try { fs.fsyncSync(fd); } finally { fs.closeSync(fd); }
}
function save(directory, name, value) {
  const output = path.join(directory, name);
  const fd = fs.openSync(output, 'wx', 0o600);
  try { fs.writeFileSync(fd, JSON.stringify(value) + '\n'); fs.fsyncSync(fd); } finally { fs.closeSync(fd); }
  syncDir(directory);
}
function child(binary, args, input) {
  const p = spawnSync(binary, args, {input, encoding:'utf8', timeout:6_000, maxBuffer:16_384});
  if (p.error) throw p.error;
  assert.equal(p.status, 0, p.stderr.slice(0, 1000));
  return JSON.parse(p.stdout);
}
function reread(dir, args) {
  return child(process.execPath, [self, '--read', dir, args.job_id, args.expected_attempt_id,
    args.expected_runtime_build]);
}
function confirm(result, ids, terminal) {
  assert.equal(result.evidence_schema, 'lx.archived-result/v1');
  assert.equal(result.read_source, 'retained_archive');
  assert.equal(result.job_id, ids.job_id);
  assert.equal(result.attempt_id, ids.expected_attempt_id);
  assert.equal(result.runtime_build, ids.expected_runtime_build);
  assert.equal(result.state, 'succeeded');
  assert.equal(result.execution_stop_observed, true);
  assert.equal(result.result.stdout_sha256, terminal.stdout_sha256);
  assert.equal(hash(result.result.stdout), terminal.stdout_sha256, 'saved stdout bytes changed');
  assert.deepEqual(result.result, terminal);
  return result;
}

async function run(product, media, proof) {
  assert.equal(process.versions.node.split('.')[0], '24');
  assert(process.execArgv.includes('--wasm-max-mem-pages=1536'));
  const link = JSON.parse(read(path.join(product, 'link-evidence.json'), 4096));
  assert.equal(link.state, 'metered_and_validated_no_guest');
  assert.equal(link.guest_instances, 0);
  assert.equal(link.baseline_wasm, pin.baseline_wasm);
  assert.equal(link.baseline_zip, pin.baseline_zip);
  const wasm = exact(path.join(product, 'pywt-metered.wasm'), link.wasm_sha256, byteCap);
  const zip = exact(path.join(product, 'pywt-stdlib.zip'), link.zip_sha256, byteCap);
  const launch = exact(path.join(here, 'guest_wavelet_cases.py'), pin.fixture, 8192);
  const oracle = path.join(here, 'verify_legacy_db2_stdout.py');
  exact(oracle, pin.oracle, 8192);
  const loader = path.join(media, 'loader.mjs');
  exact(loader, pin.loader, 6570);
  exact(path.join(media, 'shim/package.json'), pin.shimPackage, 1373);
  const sd = path.join(media, 'shim/dist');
  const inventory = fs.readdirSync(sd).sort().map(n => [n, hash(read(path.join(sd,n), 65536))]);
  assert.equal(hash(JSON.stringify(inventory)), pin.shim);

  const mod = new WebAssembly.Module(wasm);
  const imports = WebAssembly.Module.imports(mod);
  assert.equal(imports.length, 42);
  assert(imports.every(x => x.module === 'wasi_snapshot_preview1' && x.kind === 'function'));
  assert.deepEqual(WebAssembly.Module.exports(mod).map(x => x.kind + ':' + x.name).sort(),
    ['function:_start', 'global:__l1_remaining', 'memory:memory']);
  globalThis.fetch = () => { throw new Error('offline-only PyWavelets fixture'); };
  let instances = 0;
  WebAssembly.Instance = new Proxy(WebAssembly.Instance, {construct(constructor, args) {
    assert.equal(instances++, 0, 'refusing any guest replay');
    return Reflect.construct(constructor, args);
  }});
  const {createWasiRunner} = await import(pathToFileURL(loader).href);
  // Same empty, unused plotting fixture as scipy-highs-milp/run_once.mjs.
  // The wavelet guest runs real native Python and does not import Matplotlib.
  const noPlots = Object.fromEntries([['matplotlibrc',[0,0]],
    ...Array.from({length:203},(_,n)=>['unused'+n,[0,0]])]);
  const guest = createWasiRunner(mod, new Uint8Array(zip), new Uint8Array(0), noPlots);
  assert.equal(instances, 0);
  const ids = {job_id:randomBytes(16).toString('hex'), expected_attempt_id:randomBytes(16).toString('hex'),
    expected_runtime_build:hash(JSON.stringify([link.wasm_sha256, link.zip_sha256, pin.loader, pin.shim]))};

  fs.mkdirSync(proof, {mode:0o700});
  syncDir(path.dirname(proof));
  save(proof, 'started.json', {...ids, state:'pending_or_started', fixture_sha256:pin.fixture});
  const t0 = performance.now();
  const t = guest(launch.toString('utf8'), {fuel:maxFuel});
  const elapsed = performance.now() - t0;
  assert.equal(instances, 1);
  assert.equal(t.exit_code, 0, String(t.stderr).slice(0, 1000));
  assert.equal(t.termination, null);
  assert.equal(t.stderr, '');
  assert(t.stdout.endsWith('\n') && Buffer.byteLength(t.stdout) < 4000, 'bounded complete scientific result');
  assert(Number.isInteger(t.fuel_used) && t.fuel_used > 0 && t.fuel_used <= maxFuel);
  const result = {fixture_sha256:pin.fixture, stdout:t.stdout, stdout_sha256:hash(t.stdout),
    exit_code:t.exit_code, termination:t.termination, fuel_used:t.fuel_used};
  const archive = {job_id:ids.job_id, attempt_id:ids.expected_attempt_id,
    runtime_build:ids.expected_runtime_build, state:'succeeded', execution_stop_observed:true, result};
  save(proof, 'archive.json', archive);
  const r1 = confirm(reread(proof, ids), ids, result);
  save(proof, 'read-1.json', r1);
  const r2 = confirm(reread(proof, ids), ids, result);
  save(proof, 'read-2.json', r2);
  assert.deepEqual(r1, r2);
  const independent = child('python3', ['-SIB', oracle], Buffer.from(r2.result.stdout));

  // Negative checks only after the real result passed; never edit the real archive.
  const missing = path.join(proof,'missing');
  fs.mkdirSync(missing, {mode:0o700});
  assert.deepEqual(reread(missing,ids), {code:'archive_result_not_found',safe_to_retry:false});
  assert.deepEqual(reread(proof,{...ids,expected_attempt_id:'not-the-original-attempt'}),
    {code:'archive_result_identity_mismatch',safe_to_retry:false});
  const altered = path.join(proof,'altered-example');
  fs.mkdirSync(altered, {mode:0o700});
  save(altered,'archive.json',{...archive,result:{...result,stdout:result.stdout+' '}});
  assert.throws(()=>confirm(reread(altered,ids),ids,result), /saved stdout bytes changed/);

  const terminal = {schema:'lx.ci-pywavelets-legacy-db2/v1', state:'verified',
    archive_scope:'local-disk-support-adapter', ...ids, native_wasm_sha256:link.wasm_sha256,
    python_zip_sha256:link.zip_sha256, baseline_wasm_sha256:pin.baseline_wasm,
    baseline_zip_sha256:pin.baseline_zip, fixed_launcher_sha256:pin.fixture,
    elapsed_ms:elapsed, fuel_used:t.fuel_used, fresh_wasi_executions:instances,
    verified_same_attempt_reads:2, rejection_probes:3, sites_calls:0,
    stdout_bytes:Buffer.byteLength(t.stdout), stdout_sha256:result.stdout_sha256,
    archived_stdout:r2.result.stdout, independent};
  save(proof, 'terminal.json', terminal);
  console.log(JSON.stringify(terminal));
}
const [cmd,a,b,c,d,extra] = process.argv.slice(2);
if (cmd === '--read') {
  assert(a && b && c && d && !extra);
  console.log(JSON.stringify(await readDiskArchive(path.resolve(a),
    {job_id:b, expected_attempt_id:c,expected_runtime_build:d})));
} else {
  assert(cmd === 'run' && a && b && c && !d, 'usage: run_archived_old1d.mjs run PRODUCT ODE_MEDIA NEW_PROOF_DIR');
  await run(...[a,b,c].map(x=>path.resolve(x)));
}
