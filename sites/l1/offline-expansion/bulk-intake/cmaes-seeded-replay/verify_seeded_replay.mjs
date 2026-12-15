import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {join,resolve} from 'node:path';

const [example,runtime,zip]=process.argv.slice(2);
assert(example&&runtime&&zip&&process.argv.length===5,
       'usage: node verify_seeded_replay.mjs PINNED_CMAES_EXAMPLE LEGACY_RUNTIME SOURCE_ZIP');
const verifier=join(resolve(example),'verify_legacy_wasi.mjs');
const bytes=readFileSync(verifier);
const blob=createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
assert.equal(blob,'b72387dd89fced8167303bee788123d06b48efdf','changed predecessor verifier');
function run() {
  const p=spawnSync(process.execPath,[verifier,resolve(runtime),resolve(zip)],{
    encoding:'utf8',timeout:22_000,maxBuffer:64*1024
  });
  assert(!p.error,p.error?.message);
  assert.equal(p.status,0,p.stderr);
  assert.equal(p.stderr,'');
  const receipt=JSON.parse(p.stdout);
  assert.equal(receipt.exit_code,0);
  assert.equal(receipt.termination,null);
  assert.equal(receipt.stderr,'');
  assert.equal(receipt.python_version,'3.15.2');
  assert.equal(receipt.dependency_sha256,'89b948ca1b70a61411ba35740ab8deb327e0e9e57bec8ced73d3e79db09ad70f');
  const r=JSON.parse(receipt.stdout);
  assert.equal(r.cmaes,'0.13.1');
  assert.equal(r.seed,23);
  assert.equal(r.initial_loss,155.43548583984375);
  assert(Number.isInteger(r.generations)&&r.generations>=1&&r.generations<=48);
  assert.equal(r.evaluations,1+8*r.generations);
  assert(r.evaluations<=385&&r.max_parameter_error<=.002);
  assert.equal(r.best_loss-(12255/16384),r.gap);
  assert(r.gap>=-2e-12&&r.gap<=1e-5);
  const A=[[4,3,-1],[2,-3,2],[3,-1,4],[1,2,3]];
  const Y=[-1.4453125,6.265625,6.6953125,3.1640625];
  assert(r.best_x.length===3);
  assert(r.best_x.every((x,i)=>Number.isFinite(x)&&x>=[-2,-2,0][i]&&x<=[2,1,2][i]));
  const recomputed=A.reduce((sum,row,i)=>sum+(row.reduce((s,a,j)=>s+a*r.best_x[j],0)-Y[i])**2,0);
  assert(Math.abs(recomputed-r.best_loss)<=2e-12);
  assert.equal(createHash('sha256').update(receipt.stdout).digest('hex'),receipt.stdout_sha256);
  assert.equal(Buffer.byteLength(receipt.stdout),receipt.stdout_bytes);
  return {receipt,values:r};
}
const first=run(), second=run();
assert.equal(first.receipt.stdout,second.receipt.stdout,'different result bytes under the same seed and archived runtime');
console.log(JSON.stringify({scope:'archived_local_wasi_legacy_project_mount',replays:2,
 stdout_sha256:first.receipt.stdout_sha256,stdout_bytes:first.receipt.stdout_bytes,
 python:first.receipt.python_version,seed:first.values.seed,exit_codes:[first.receipt.exit_code,second.receipt.exit_code],
 fuel_used:[first.receipt.fuel_used,second.receipt.fuel_used],objective:first.values}));
