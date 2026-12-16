import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const [wasmPath, zipPath, loaderPath, journal, mode, problemArg, proofArg] = process.argv.slice(2);
assert.equal(process.argv.length, 9);
assert.ok(wasmPath && zipPath && loaderPath && journal && problemArg && proofArg && ['verify', 'run'].includes(mode));
assert.equal(process.version, 'v24.24.0');
assert.ok(process.execArgv.includes('--wasm-max-mem-pages=1536'));
const sha = buf => createHash('sha256').update(buf).digest('hex');
function pinned(q, hex, length) {
  const st = fs.lstatSync(q);
  assert.ok(st.isFile(), 'regular file required');
  if (length !== undefined) assert.equal(st.size, length);
  const b = fs.readFileSync(q);
  assert.equal(sha(b), hex, 'SHA-256 mismatch');
  return b;
}
const base = name => new URL(name, import.meta.url);
const expected = {
  wasm: '7109a7980aa3450683b28132254628c9957e6d28a7665448d95e8204692a07b6',
  zip: '94cc47c737de59e47c282ef0dfd2e9670de01b0641a39cb283cf980c63b8b0ff',
  job_code: '1c2636987a155bcaf0c09758b3f4a23d0ead27c55ed9b95acc979b8586e77353',
  independent_verifier: '8e31d5269d70c17c7bf3c5a503fb1b93cf412f84010ac315eae060864b7f8344',
  loader: '4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5',
};
const wasm = pinned(wasmPath, expected.wasm, 31880986);
const zip = pinned(zipPath, expected.zip, 15134095);
const code = pinned(base('job.py'), expected.job_code, 5470);
const verifier = base('verify_result.py');
pinned(verifier, expected.independent_verifier);
const problemPath = path.resolve(problemArg);
const proofPath = path.resolve(proofArg);
const known = new Map([
  ['bf813cecb6ff986bbde09c1dca383d654c22f13178fb79ba8bf34691519cf706',
   ['254e51da7f3485d16e4cf5b829e88b97848dab357c5ac1796826b952a54f4476','18457/21','continuous_lp']],
  ['d43e958d413371ae0db8fd07f352dc1f41481d8209f273049a7b08cd03fc8f67',
   ['c8c244ad88516da8ad1cb439f6c3364e0a912d15e7f621ba27b29f3a16ec87bc','898','integer_milp']],
]);
assert.ok(fs.lstatSync(problemPath).isFile());
const datasetBytes = new Uint8Array(fs.readFileSync(problemPath));
const problemId = sha(datasetBytes);
assert.ok(datasetBytes.byteLength === 1963 && known.has(problemId), 'unknown test dataset');
const [proofId, exactLowerBound, problemType] = known.get(problemId);
pinned(proofPath, proofId);
const lp = path.resolve(loaderPath);
pinned(lp, expected.loader);
const shim = path.resolve(path.dirname(lp), 'shim/dist');
const shimSet = fs.readdirSync(shim).sort().map(name => [name, sha(fs.readFileSync(path.join(shim, name)))]);
assert.equal(sha(JSON.stringify(shimSet)), '699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
pinned(path.resolve(shim, '../package.json'), '4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c');
assert.ok(code.length <= 16384 && !code.includes(0));

function leb(buf, i) {
  let n = 0;
  for (let k = 0; k < 5; k++) {
    assert.ok(i < buf.length);
    const b = buf[i++]; n += (b & 127) * 2 ** (7 * k);
    if (!(b & 128)) { assert.ok(n <= 0xffffffff); return [n, i]; }
  }
  throw Error('invalid WASM section length');
}
const sections = new Map();
assert.ok(wasm.subarray(0, 8).equals(Buffer.from([0, 97, 115, 109, 1, 0, 0, 0])));
for (let i = 8; i < wasm.length;) {
  const id = wasm[i++];
  const [n, p] = leb(wasm, i);
  assert.ok(p + n <= wasm.length && (!id || !sections.has(id)));
  if (id) sections.set(id, wasm.subarray(p, p + n));
  i = p + n;
}
assert.ok(!sections.has(8)); // No implicit start.
assert.deepEqual(sections.get(5), Buffer.from([1, 1, 0x80, 5, 0x80, 12])); // 640/1536 pages, unshared.
const mod = new WebAssembly.Module(wasm);
const imports = WebAssembly.Module.imports(mod);
assert.equal(imports.length, 42);
assert.ok(imports.every(x => x.module === 'wasi_snapshot_preview1' && x.kind === 'function'));
assert.deepEqual(WebAssembly.Module.exports(mod).map(x => x.kind + ':' + x.name).sort(),
  ['function:_start', 'global:__l1_remaining', 'memory:memory']);
assert.throws(() => fs.lstatSync(journal), { code: 'ENOENT' });
globalThis.fetch = () => { throw Error('offline'); };
let instances = 0;
WebAssembly.Instance = new Proxy(WebAssembly.Instance, { construct(t, a) {
  assert.equal(mode, 'run');
  assert.equal(instances, 0, 'refusing guest replay');
  instances++;
  return Reflect.construct(t, a);
} });
const { createWasiRunner } = await import(pathToFileURL(lp).href);
const emptyPlotTable = Object.fromEntries([
  ['matplotlibrc', [0, 0]], ...Array.from({ length: 203 }, (_, n) => ['unused' + n, [0, 0]]),
]);
const run = createWasiRunner(mod, new Uint8Array(zip), new Uint8Array(0), emptyPlotTable);
const fuel = 650000000;
const id = { ...expected, dataset_sha256: problemId, certificate_sha256: proofId,
  problem_type: problemType, mount: '/work/dataset.bin', launcher: sha(fs.readFileSync(new URL(import.meta.url))),
  scope: 'offline-local-only', fuel_cap: fuel, memory_max_mib: 96,
  stdout_cap: 4000, stderr_cap: 2000, highs_threads: 1 };
assert.equal(instances, 0);
if (mode === 'verify') { console.log(JSON.stringify({ ...id, admitted: true, instances })); process.exit(0); }
function syncDir(q) {
  const fd = fs.openSync(q, 'r');
  try { fs.fsyncSync(fd); } finally { fs.closeSync(fd); }
}
function save(name, value) {
  const filename = path.join(journal, name);
  const fd = fs.openSync(filename, 'wx', 0o600);
  try { fs.writeFileSync(fd, JSON.stringify(value) + '\n'); fs.fsyncSync(fd); } finally { fs.closeSync(fd); }
  syncDir(journal);
  return sha(fs.readFileSync(filename));
}
fs.mkdirSync(journal, { mode: 0o700 });
syncDir(path.dirname(path.resolve(journal)));
const started_sha256 = save('started.json', { ...id, state: 'pending_or_started', utc: new Date().toISOString() });
const t = performance.now();
let result, oracle, error, verified = false;
try {
  result = run(code.toString('utf8'), { fuel, datasetBytes });
  assert.equal(instances, 1);
  assert.equal(result.exit_code, 0);
  assert.equal(result.termination, null);
  assert.equal(result.stderr, '');
  assert.ok(Buffer.byteLength(result.stdout) <= 4000 &&
    Number.isInteger(result.fuel_used) && result.fuel_used > 0 && result.fuel_used <= fuel);
  pinned(problemPath, problemId, 1963);
  pinned(proofPath, proofId);
  pinned(verifier, expected.independent_verifier);
  const q = spawnSync('python3', ['-BI', fileURLToPath(verifier), problemPath,
    '--stdout', '-', '--certificate', proofPath],
    { input: result.stdout, encoding: 'utf8', timeout: 5000, maxBuffer: 16384 });
  assert.equal(q.status, 0, q.stderr || 'oracle did not complete');
  oracle = JSON.parse(q.stdout);
  assert.equal(oracle.problem_sha256, problemId);
  assert.equal(oracle.reported_status, 0);
  assert.equal(oracle.feasibility_checked, true);
  assert.equal(oracle.optimality_checked, true);
  assert.equal(oracle.certified_lower_bound, exactLowerBound);
  verified = true;
} catch (e) { error = String(e).slice(0, 500); }
const terminal = { ...id, state: 'terminal', started_sha256, utc: new Date().toISOString(),
  instances, verified, elapsed_ms: performance.now() - t, result, oracle, error };
const terminal_sha256 = save('terminal.json', terminal);
console.log(JSON.stringify({ terminal_sha256, terminal }));
if (!verified) process.exitCode = 1;
