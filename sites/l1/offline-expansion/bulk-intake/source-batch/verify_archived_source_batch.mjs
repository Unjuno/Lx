// Offline one-guest qualification for the historical, read-only project mount.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';

const [, , runtimeArg, dependencyArg, mode] = process.argv;
if (mode !== undefined && mode !== 'tqdm-no-monitor') throw Error('unknown case selection');
if (!runtimeArg || !dependencyArg)
  throw Error('usage: verify_legacy_wasi.mjs LEGACY_RUNTIME_DIR CANDIDATE_DIR');
const runtime = resolve(runtimeArg);
const hash = x => createHash('sha256').update(x).digest('hex');
const loader = resolve(runtime, 'site-wasi-runtime.mjs');
assert.equal(hash(readFileSync(loader)), 'a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83');
const shim = {
  'shim/dist/debug.js': 'a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328',
  'shim/dist/fd.js': '9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c',
  'shim/dist/fs_mem.js': '85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324',
  'shim/dist/fs_opfs.js': '4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869',
  'shim/dist/index.js': '7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605',
  'shim/dist/strace.js': 'ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be',
  'shim/dist/wasi.js': '168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa',
  'shim/dist/wasi_defs.js': '0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194',
  'shim/package.json': '4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c',
};
for (const [name, want] of Object.entries(shim))
  assert.equal(hash(readFileSync(resolve(runtime, name))), want, name);
const wasm = gunzipSync(readFileSync(resolve(runtime, 'python315-metered.wasm.gz')),{maxOutputLength:64*1024*1024});
const stdlib = gunzipSync(readFileSync(resolve(runtime, 'research-integrated.zip.gz')),{maxOutputLength:64*1024*1024});

assert.equal(hash(wasm), '03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652');
assert.equal(hash(stdlib), 'b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1');
globalThis.fetch=()=>{throw new Error('offline only')};
const assets=Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]);
const {createWasiRunner}=await import(pathToFileURL(loader).href);
const compiled=new WebAssembly.Module(wasm);
const run=createWasiRunner(compiled,stdlib,new Uint8Array(),assets);
const cases={"cachetools": ["cbfe1fcc52dc1896fa0d4f1198e17420ed03f28b645846ceb7d2a1f1f7177fdb", "import importlib,sys\narchive='/work/project.zip'\nsys.path.insert(0,archive)\nmodule=importlib.import_module('cachetools')\nassert module.__file__.startswith(archive+'/'),module.__file__\n\nc=module.LRUCache(maxsize=2)\nc[\"a\"]=1;c[\"b\"]=2\nassert c[\"a\"]==1\nc[\"c\"]=3\nassert set(c)=={\"a\",\"c\"}\n\nprint('cachetools ok')\n"], "cycler": ["9e4e4978e729a73880528eadad522a9f8750d6bfa22486141126a3d231302610", "import importlib,sys\narchive='/work/project.zip'\nsys.path.insert(0,archive)\nmodule=importlib.import_module('cycler')\nassert module.__file__.startswith(archive+'/'),module.__file__\n\nvalues=list(module.cycler(color=[\"b\",\"r\"])*module.cycler(mark=[\"x\",\"o\"]))\nassert values==[{\"color\":\"b\",\"mark\":\"x\"},{\"color\":\"b\",\"mark\":\"o\"},{\"color\":\"r\",\"mark\":\"x\"},{\"color\":\"r\",\"mark\":\"o\"}]\n\nprint('cycler ok')\n"], "typing-extensions": ["8abb3ccb2345df47e0c9edc029b4e657bb94f74504ca785f15923055164614ec", "import importlib,sys\narchive='/work/project.zip'\nsys.path.insert(0,archive)\nmodule=importlib.import_module('typing_extensions')\nassert module.__file__.startswith(archive+'/'),module.__file__\n\nalias=module.TypeAliasType(\"Index\",int)\nassert alias.__value__ is int and alias.__name__==\"Index\"\n\nprint('typing-extensions ok')\n"], "lazy-loader": ["91012320e2c9298dbd1d0578256fa79092862ac68d1d64b8b727a18f075f6765", "import importlib,sys\narchive='/work/project.zip'\nsys.path.insert(0,archive)\nmodule=importlib.import_module('lazy_loader')\nassert module.__file__.startswith(archive+'/'),module.__file__\n\nm=module.load(\"fractions\")\nassert m.Fraction(1,3)+m.Fraction(2,3)==1\n\nprint('lazy-loader ok')\n"], "click": ["47cd596b5d8ff0675bf2a896cea9f2758db3debb9bb9697835a131b6f8b867c5", "import importlib,sys\narchive='/work/project.zip'\nsys.path.insert(0,archive)\nmodule=importlib.import_module('click')\nassert module.__file__.startswith(archive+'/'),module.__file__\n\nfrom click.testing import CliRunner\n@module.command()\n@module.option(\"--count\",type=module.IntRange(1,5),required=True)\ndef check(count):\n    module.echo(str(count*2))\nrunner=CliRunner()\na=runner.invoke(check,[\"--count\",\"4\"])\nb=runner.invoke(check,[\"--count\",\"9\"])\nassert a.exit_code==0 and a.output.strip()==\"8\" and b.exit_code==2\n\nprint('click ok')\n"], "tqdm": ["36f4ac08ce22e7e236fdb7029db7e139c106ce97785dc86dd5d127c6c4158af0", "import importlib,sys\narchive='/work/project.zip'\nsys.path.insert(0,archive)\nmodule=importlib.import_module('tqdm')\nassert module.__file__.startswith(archive+'/'),module.__file__\n\nassert list(module.tqdm(range(5),disable=True))==list(range(5))\n\nprint('tqdm ok')\n"]};
const results=[];
for(const [name,[sha,original]] of Object.entries(cases)){
  if(mode && name!=='tqdm') continue;
  const source=mode ? original.replace('assert list(module.tqdm(', 'module.tqdm.monitor_interval=0\nassert list(module.tqdm(') : original;
  if (mode) assert.notEqual(source,original);
  const dependency=readFileSync(resolve(dependencyArg,name+'.zip'));
  assert.equal(hash(dependency),sha);
  const r=run(source,{fuel:350_000_000,projectFiles:[{name:'project.zip',data:dependency}]});
  const pass=r.exit_code===0&&r.termination===null&&r.stderr===''&&r.stdout===name+' ok\n';
  results.push({name,artifact_sha256:sha,source_sha256:hash(source),
    status:pass?'pass':'fail', exit_code:r.exit_code,termination:r.termination,
    stderr:r.stderr, stdout:r.stdout,fuel:r.fuel_used,python:r.python_version});
}
console.log(JSON.stringify({scope:'archived local real WASI, one historical readonly project ZIP per calculation; not hosted', wasm_sha256:hash(wasm),stdlib_sha256:hash(stdlib),mode:mode??'default-cases',results},null,2));
