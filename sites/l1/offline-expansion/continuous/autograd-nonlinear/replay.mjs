// One offline call on the historical Autograd image. No automatic replay.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, readdirSync, lstatSync, openSync, fsyncSync, closeSync, writeFileSync} from 'node:fs';
import {resolve, dirname} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
const here = dirname(fileURLToPath(import.meta.url));
import {gunzipSync} from 'node:zlib';
const [, , archive, mode = '--verify-only', attempt] = process.argv;
assert.ok(archive && (mode === '--verify-only' ? !attempt : mode === '--run' && attempt));
const pins = JSON.parse(readFileSync(resolve(here,'pins.json')));
const digest = value => createHash('sha256').update(value).digest('hex');
function pin(file, expected) {
  assert.ok(lstatSync(file).isFile());
  const bytes = readFileSync(file);
  assert.equal(digest(bytes), expected, file);
  return bytes;
}
const wasm = gunzipSync(pin(resolve(archive,'python315-metered.wasm.gz'), pins.wasm_gz_sha256),
                        {maxOutputLength:44926129});
const zip = gunzipSync(pin(resolve(archive,'research-integrated.zip.gz'), pins.archive_gz_sha256),
                       {maxOutputLength:17059767});
assert.equal(digest(wasm),pins.wasm_sha256);
assert.equal(digest(zip),pins.archive_sha256);
const probe = pin(resolve(here,'interaction.py'),pins.source_sha256);
const loader = resolve(archive, 'site-wasi-runtime.mjs');
pin(loader, pins.loader_sha256);
pin(resolve(archive, 'shim/package.json'),pins.shim_package_sha256);
const dist = resolve(archive, 'shim/dist');
const files = readdirSync(dist).sort();
assert.ok(files.length === 9 && files.every(n => lstatSync(resolve(dist,n)).isFile()));
assert.equal(digest(JSON.stringify(files.map(n=>[n,digest(readFileSync(resolve(dist,n)))]))),pins.shim_inventory_sha256);
assert.ok(probe.length <= 16384 && !probe.includes(0));
if (mode === '--verify-only') {
  console.log('Verified all offline inputs; no guest started.');
  process.exit(0);
}
const info = lstatSync(attempt);
assert.ok(info.isDirectory() && info.uid === process.getuid() && (info.mode & 0o077) === 0);
assert.equal(readdirSync(attempt).length, 0, 'Attempt exists: inspect outcome, do not retry.');
globalThis.fetch = () => {throw Error('Offline only');};
const {createWasiRunner} = await import(pathToFileURL(loader).href);
// This calculation requests no plotting assets. Supply the historical
// runner's 204 mandatory directory entries with zero bytes, as in its tests.
const plots={matplotlibrc:[0,0]};
for(let i=0;i<203;i++) plots['unused'+i]=[0,0];
const run = createWasiRunner(new WebAssembly.Module(wasm),zip,new Uint8Array(),plots);
const fuel = 350000000;
const context = {scope:'archived-local-WASI-Autograd-interaction', node:process.version,
                 pins_sha256:digest(readFileSync(resolve(here,'pins.json'))),fuel_cap:fuel};
function save(name, result) {
  const fd=openSync(resolve(attempt,name),'wx',0o600);
  try { writeFileSync(fd,JSON.stringify(result,null,2)+'\n'); fsyncSync(fd); }
  finally { closeSync(fd); }
  const dir=openSync(attempt,'r');
  try { fsyncSync(dir); } finally { closeSync(dir); }
}
save('started.json',{...context,state:'pending_or_started'});
const start=performance.now();
const r=run(probe.toString('utf8'),{fuel});
const receipt = {...context,guest_calls:1,stop_observed:true,
                 local_guest_ms:Number((performance.now()-start).toFixed(3)),
                 stdout_sha256:digest(r.stdout),...r};
save('terminal.json',receipt);
console.log(JSON.stringify(receipt));
assert.ok(r.exit_code===0 && !r.termination && !r.stderr && r.fuel_used>0 && r.fuel_used<=fuel);
assert.equal(receipt.stdout_sha256, pins.expected_stdout_sha256);
assert.deepEqual(JSON.parse(r.stdout),{autograd:'1.9.1',observed:[9.3125,[16.75,-3.25],[[28.5,-3],[-3,14.5]]]});
