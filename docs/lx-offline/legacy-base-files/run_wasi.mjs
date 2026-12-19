/** Use the same already-restored public v59 media as the existing #192 smoke. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {lstatSync,readFileSync,readdirSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {exercise} from './suite.mjs';

const [root,extra] = process.argv.slice(2);
assert(root&&!extra,'usage: node run_wasi.mjs EXISTING_PUBLIC_V59_RESTORE_DIRECTORY');
const here=fileURLToPath(new URL('.',import.meta.url));
const material=path.resolve(root);
assert(lstatSync(material).isDirectory(),'public restore directory must exist');
const hash=b=>createHash('sha256').update(b).digest('hex');
const pins={
  'python315-metered.wasm':[44_926_129,'03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652'],
  'python.zip':[33_388_683,'7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3'],
  'plot-assets.bin':[9_647_776,'4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776'],
  'site-wasi-runtime.mjs':[6570,'4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5'],
  'shim/package.json':[1373,'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c'],
};
function read(file,cap) {
  const stat=lstatSync(file);
  assert(stat.isFile()&&stat.size>0&&stat.size<=cap,'unexpected local material');
  const bytes=readFileSync(file);
  assert.equal(bytes.length,stat.size,'material changed while reading');
  return bytes;
}
const bytes={};
for (const [name,[n,sha]] of Object.entries(pins)) {
  bytes[name]=read(path.join(material,name),n);
  assert.equal(bytes[name].length,n,name);
  assert.equal(hash(bytes[name]),sha,name);
}
const dir=path.join(material,'shim','dist');
assert(lstatSync(path.join(material,'shim')).isDirectory()&&lstatSync(dir).isDirectory());
const shim=readdirSync(dir).sort().map(name=>[name,hash(read(path.join(dir,name),65536))]);
assert.equal(hash(JSON.stringify(shim)),'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
const spec=read(path.resolve(here,'../../../recovery/v59/source/fixtures/site-wasi/runtime-archive.json'),200_000);
const blob=Buffer.concat([Buffer.from('blob '+spec.length+'\0'),spec]);
assert.equal(createHash('sha1').update(blob).digest('hex'),'bf6cc67d6f3e16b344b537d8bb426338384c8d94');
let attemptedFetch=0;
globalThis.fetch=()=>{attemptedFetch++;throw Error('network disabled in local base-files smoke');};
const {createWasiRunner}=await import(pathToFileURL(path.join(material,'site-wasi-runtime.mjs')));
const program=new WebAssembly.Module(bytes['python315-metered.wasm']);
const run=createWasiRunner(program,bytes['python.zip'],bytes['plot-assets.bin'],JSON.parse(spec).paths);
const original=WebAssembly.Instance;
let instances=0;
WebAssembly.Instance=new Proxy(original,{construct(target,args){
  if (args[0]===program) instances++;
  return Reflect.construct(target,args,target);
}});
try {
  const report=await exercise(run);
  assert.equal(instances,2,'expected two genuine fixed guests');
  assert.equal(attemptedFetch,0);
  console.log(JSON.stringify({schema:'lx.legacy-base-files-ci/v1',scope:'public v59 WASI + public source handler + memory bucket',
    wasm_sha256:pins['python315-metered.wasm'][1],python_zip_sha256:pins['python.zip'][1],
    loader_sha256:pins['site-wasi-runtime.mjs'][1],guest_instances:instances,sites_calls:0,...report}));
} finally {
  WebAssembly.Instance=original;
}
