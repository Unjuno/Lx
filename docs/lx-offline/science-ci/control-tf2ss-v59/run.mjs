/** One true v59 WASI dependency subtest; no rebuild, upload, or Sites. */
import {createHash} from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {openPublicV59} from '../../legacy-numpy-scipy-pandas/archive_smoke.mjs';

const [media,profile,extra]=process.argv.slice(2);
const sha = b=>createHash('sha256').update(b).digest('hex');
const local = n=>fileURLToPath(new URL(n,import.meta.url));
const report={schema:'lx.control-tf2ss-sidecar-run/v1',guest_calls:0,sites_calls:0,
  fitpack_dierckx_tested:false,control_case_passed:false,legacy_scientific_cases_added:0};
function need(condition,note) { if(!condition) throw new Error(note); }
function python(args,input) {
  const p=spawnSync('python3',['-SIB',local('./candidate.py'),...args],
    {input,encoding:'utf8',timeout:10_000,maxBuffer:16_384});
  if(p.error)throw p.error;
  need(p.status===0,p.stderr);
  return JSON.parse(p.stdout);
}
function readBound(p,limit) {
  const s=fs.lstatSync(p);
  need(s.isFile() && s.size>0 && s.size<=limit,'unadmitted local file');
  const bytes=fs.readFileSync(p);
  need(bytes.length===s.size,'candidate file changed');
  return bytes;
}
try {
  need(media&&profile&&!extra,'usage: run.mjs VERIFIED_PUBLIC_V59_DIRECTORY VERIFIED_TF2SS_SIDECAR_ZIP');
  const bytes=readBound(path.resolve(profile),256*1024);
  report.profile=python(['inspect',path.resolve(profile)]);
  need(report.profile.sha256===sha(bytes),'read-side profile bytes changed');
  const code=readBound(local('./guest.py'),8192);
  report.guest_source_sha256=sha(code);
  const wasi=await openPublicV59(path.resolve(media));
  report.guest_calls=1;
  const t=wasi(code.toString('utf8'),{fuel:650_000_000,projectFiles:[{name:'project.zip',data:bytes}]});
  report.terminal={termination:t.termination,exit_code:t.exit_code,fuel_used:t.fuel_used,
    stdout:t.stdout,stderr:t.stderr};
  need(t.termination===null && t.exit_code===0 && Number.isInteger(t.fuel_used)
    && t.fuel_used>0 && t.fuel_used<=650_000_000,'guest did not complete the scoped API');
  report.certificate=python(['verify'],Buffer.from(t.stdout,'utf8'));
  report.outcome='scoped-dependency-verified';
} catch(e) {
  report.outcome='sidecar-or-guest-not-verified';
  report.error=e.path ? (e.name+': '+e.code+': '+path.basename(e.path)) : String(e);
  process.exitCode=1;
}
console.log(JSON.stringify(report));
