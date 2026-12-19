/** A diagnostic using exactly one already-restored public v59 WASI instance. */
import {createHash} from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {openPublicV59} from '../legacy-numpy-scipy-pandas/archive_smoke.mjs';

const [material, extra] = process.argv.slice(2);
const sha = b => createHash('sha256').update(b).digest('hex');
const fuel = 650_000_000;
const report = {schema:'lx.control-v59-probe-run/v1', probe_guest_calls:0,
  control_case_executions:0, legacy_scientific_cases_added:0, sites_calls:0};

function insist(ok,message) { if (!ok) throw new Error(message); }
try {
  insist(material && !extra, 'usage: control_v59_probe.mjs VERIFIED_V59_MEDIA_DIRECTORY');
  const p = fileURLToPath(new URL('./control_scipy_probe_guest.py', import.meta.url));
  const stat = fs.lstatSync(p);
  insist(stat.isFile() && stat.size > 0 && stat.size <= 8192,'unexpected probe source');
  const code = fs.readFileSync(p);
  insist(code.length === stat.size,'probe source changed');
  report.source_sha256 = sha(code);
  const wasi = await openPublicV59(path.resolve(material));
  report.probe_guest_calls = 1;
  const t = wasi(code.toString('utf8'), {fuel});
  report.terminal = {termination:t.termination, exit_code:t.exit_code, fuel_used:t.fuel_used,
    stdout:t.stdout, stderr:t.stderr};
  insist(t.termination === null && t.exit_code === 0 && typeof t.stdout === 'string'
    && typeof t.stderr === 'string','WASI probe did not complete');
  insist(Number.isInteger(t.fuel_used) && t.fuel_used > 0 && t.fuel_used <= fuel,'invalid fuel reading');
  const raw = Buffer.from(t.stdout,'utf8');
  report.stdout_sha256 = sha(raw);
  const verifier = fileURLToPath(new URL('./verify_control_scipy_probe.py', import.meta.url));
  const checked = spawnSync('python3', ['-SIB', verifier],
    {input:raw,encoding:'utf8',timeout:10_000,maxBuffer:16_384});
  if (checked.error) throw checked.error;
  insist(checked.status === 0,checked.stderr);
  report.certificate = JSON.parse(checked.stdout);
  report.outcome = report.certificate.all_dependencies_verified ? 'dependencies-verified' : 'dependencies-blocked';
  if (report.outcome === 'dependencies-blocked') process.exitCode = 2;
} catch (error) {
  report.outcome = 'probe-or-receipt-error';
  report.error = error.path ? (error.name+': '+error.code+': '+path.basename(error.path)) : String(error);
  process.exitCode = 1;
}
console.log(JSON.stringify(report));
