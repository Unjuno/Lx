/** Original portable-FEM L211, separate from the three-level Poisson case. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { inflateSync } from 'node:zlib';
import { openPublicV59, readDiskArchive } from '../legacy-numpy-scipy-pandas/archive_smoke.mjs';
const self=fileURLToPath(import.meta.url);
const here=fileURLToPath(new URL('.',import.meta.url));
const src=fileURLToPath(new URL('../skfem-poisson-vtu/',import.meta.url));
const meshioPin='642ef78794107a42eaf94ea9f44ebd1000ac608c19988feedd35d695e6a6dcb7';
const probePin='102878938647eacd2b492895e288478fc13e3b20edeaea97ece408c9408057ef';
const oraclePin='bd8ec4468968b1f7a2646ecbde789d1a6068ed703cc0aa46ce76e5d2809548d8';
const historyPin='abe698563f16f5c8dc234c32ea9440ed93dc603aeb0ab2fb09e003f0d47188e8';
const maxFuel=650_000_000;
const sha=d=>createHash('sha256').update(d).digest('hex');
function read(file,n){
 const s=fs.lstatSync(file);
 assert(s.isFile()&&s.size>0&&s.size<=n,'invalid bounded local input');
 const b=fs.readFileSync(file);
 assert.equal(b.length,s.size);
 return b;
}
function run(cmd,argv,input) {
 const p=spawnSync(cmd,argv,{input,encoding:'utf8',timeout:25_000,maxBuffer:32_768});
 if(p.error)throw p.error;
 assert.equal(p.status,0,p.stderr.slice(0,1000));
 assert.equal(p.stderr,'');
 return p.stdout;
}
function save(file,o) {
 fs.writeFileSync(file,JSON.stringify(o)+'\n',{flag:'wx',mode:0o600});
}
function identity(mode) {
 assert(['published-wasi-readback','public-v59-wasi'].includes(mode));
 const key=s=>sha('lx/ci-portable-fem/v1:'+mode+':'+probePin+':'+s);
 return{job_id:key('job').slice(0,32),expected_attempt_id:key('attempt').slice(0,32),
        expected_runtime_build:key('local-build')};
}
async function produce(mode,probe,meshio,fem,media) {
 if(mode==='published-wasi-readback') {
  const h=JSON.parse(read(path.join(src,'receipts/terminal.json'),4096));
  assert.equal(h.verified,true);
  assert.equal(h.instances,1);
  assert.equal(h.sha256['probe.py'],probePin);
  assert.equal(sha(h.stdout),historyPin);
  return{t:h,instances:0,profile:null};
 }
 const mesh=read(meshio,71_156);
 assert.equal(mesh.length,71_156);
 assert.equal(sha(mesh),meshioPin);
 const info=JSON.parse(run('python3',['-SIB',path.join(here,'prepare_poisson_profile.py'),'inspect',fem]));
 assert.equal(info.source_commit,'f598e787feadcc63f077e41bf95d93a784f6c172');
 assert.equal(info.source_and_license_members,136);
 assert.equal(info.package_identity_records,1);
 const dep=read(fem,256*1024);
 assert.equal(info.bytes,dep.length);
 assert.equal(info.sha256,sha(dep));
 // The original probe is byte-identical, including its future import.
 // This wrapper checks the public read-only mount package identity before it runs.
 const entry=[
   'import sys,base64',
   'import importlib.metadata as md',
   'sys.path[:0]=["/work/project.zip","/work/dependencies.zip"]',
   'assert md.version("scikit-fem")=="11.0.0"',
   'import numpy,scipy',
   'assert (numpy.__version__,scipy.__version__)==("2.5.4","1.18.1")',
   'exec(compile(base64.b64decode("'+probe.toString('base64')+'"),"portable_fem_probe.py","exec"),{"__name__":"__main__"})',
 ].join('\n')+'\n';
 const wasi=await openPublicV59(media);
 const t=wasi(entry,{fuel:maxFuel,projectFiles:[{name:'project.zip',data:mesh},{name:'dependencies.zip',data:dep}]});
 return{t,instances:1,profile:info.sha256};
}
async function smoke(mode,dir,meshio,fem,media) {
 const ids=identity(mode),probe=read(path.join(src,'probe.py'),1798);
 assert.equal(sha(probe),probePin);
 fs.mkdirSync(dir,{mode:0o700});
 const {t,instances,profile}=await produce(mode,probe,meshio,fem,media);
 assert.equal(t.exit_code,0);
 assert.equal(t.termination,null);
 assert.equal(t.stderr,'');
 assert(t.stdout.endsWith('\n')&&Buffer.byteLength(t.stdout)<4000);
 assert(Number.isInteger(t.fuel_used)&&t.fuel_used>0&&t.fuel_used<=maxFuel);
 const digest=sha(t.stdout);
 save(path.join(dir,'archive.json'),{job_id:ids.job_id,attempt_id:ids.expected_attempt_id,
  runtime_build:ids.expected_runtime_build,state:'succeeded',execution_stop_observed:true,
  result:{stdout:t.stdout,stdout_sha256:digest,probe_sha256:probePin,profile_sha256:profile,
   exit_code:0,fuel_used:t.fuel_used}});
 const reads=[1,2].map(n=>{
  const v=JSON.parse(run(process.execPath,[self,'--read',mode,dir]));
  assert.equal(v.evidence_schema,'lx.archived-result/v1');
  assert.equal(v.read_source,'retained_archive');
  assert.equal(v.job_id,ids.job_id);
  assert.equal(v.attempt_id,ids.expected_attempt_id);
  assert.equal(v.runtime_build,ids.expected_runtime_build);
  assert.equal(v.execution_stop_observed,true);
  assert.equal(v.result.exit_code,0);
  assert.equal(v.result.probe_sha256,probePin);
  assert.equal(v.result.profile_sha256,profile);
  assert.equal(sha(v.result.stdout),digest);
  assert.equal(v.result.stdout_sha256,digest);
  save(path.join(dir,'read-'+n+'.json'),v);
  return v;
 });
 assert.deepEqual(reads[0],reads[1]);
 const stdout=Buffer.from(reads[1].result.stdout,'utf8');
 const oracle=path.join(src,'oracle.py');
 assert.equal(sha(read(oracle,5566)),oraclePin);
 const checked=JSON.parse(run('python3',['-SIB',oracle],stdout));
 assert.equal(checked.points,81);
 assert.equal(checked.triangles,128);
 assert.equal(checked.dofs_free,49);
 const payload=JSON.parse(stdout);
 const blob=Buffer.from(payload.vtu_zlib_base64,'base64');
 assert.equal(blob.toString('base64'),payload.vtu_zlib_base64);
 const vtu=inflateSync(blob,{maxOutputLength:16_384});
 assert.equal(vtu.length,checked.uncompressed_xml_bytes);
 fs.writeFileSync(path.join(dir,'field.vtu'),vtu,{flag:'wx',mode:0o600});
 save(path.join(dir,'metrics.json'),{dofs:payload.dofs,triangles:payload.triangles,
  l2_error:payload.l2_error,vtu_sha256:sha(vtu)});
 const missing=path.join(dir,'missing');
 fs.mkdirSync(missing,{mode:0o700});
 assert.deepEqual(JSON.parse(run(process.execPath,[self,'--read',mode,missing])),
   {code:'archive_result_not_found',safe_to_retry:false});
 assert.deepEqual(fs.readdirSync(missing),[]);
 const proof={case:'portable-fem',mode,archive_scope:'local-disk-support-adapter',
   same_attempt_archive_reads:2,named_fd_tested:false,sites_calls:0,fresh_wasi_executions:instances,
   profile_sha256:profile,stdout_sha256:digest,vtu_sha256:sha(vtu),
   original_config:{refinement:3,amplitude:2},fuel_used:t.fuel_used,certificate:checked};
 save(path.join(dir,'evidence.json'),proof);
 console.log(JSON.stringify(proof));
}
const [mode,dir,meshio,fem,media,extra]=process.argv.slice(2);
if(mode==='--read') {
 assert(dir&&meshio&&!fem&&!media&&!extra);
 console.log(JSON.stringify(await readDiskArchive(path.resolve(meshio),identity(dir))));
} else {
 assert(dir&&!extra&&(mode==='public-v59-wasi'?meshio&&fem&&media:!meshio&&!fem&&!media),
   'usage: archived_portable_fem.mjs MODE NEW_DIR [MESHIO_ZIP SKFEM_ZIP PUBLIC_V59]');
 await smoke(mode,path.resolve(dir),meshio&&path.resolve(meshio),fem&&path.resolve(fem),media&&path.resolve(media));
}
