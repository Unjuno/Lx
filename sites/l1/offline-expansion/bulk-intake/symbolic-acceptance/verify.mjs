import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readdirSync,readFileSync} from 'node:fs';
import {dirname,join,resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const args=process.argv.slice(2);
const [runtime, mode, logicDir, archive]=args;
assert(runtime && (mode==='sympy'&&args.length===2||mode==='missing-logic'&&args.length===4),
   'usage: node verify.mjs ARCHIVED_PREFLIGHT {sympy|missing-logic LOGIC_RECIPE MISSING_ZIP}');
const here=dirname(fileURLToPath(import.meta.url));
const pin=(path,digest)=>{
  const bytes=readFileSync(path);
  assert.equal(sha(bytes),digest,'wrong SHA-256: '+path);
  return bytes;
};
function sha(bytes){return createHash('sha256').update(bytes).digest('hex');}
const wasm=pin(join(runtime,'l1-numpy-metered.wasm'),'ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f');
const stdlib=pin(join(runtime,'python315-l1.zip'),'6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276');
let shim=pin(join(runtime,'shim-candidate/runtime.mjs'),'e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3').toString();
const dist=join(resolve(runtime),'shim-candidate/shim/dist');
const files=readdirSync(dist,{withFileTypes:true});
assert(files.length===9&&files.every(f=>f.isFile()));
assert.equal(sha(JSON.stringify(files.map(x=>x.name).sort().map(n=>[n,sha(readFileSync(join(dist,n)))]))),
 '699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9');
function swap(a,b){assert.equal(shim.split(a).length,2);shim=shim.replace(a,b);}
swap("'./shim/dist/index.js'",JSON.stringify(pathToFileURL(join(dist,'index.js')).href));
let source, options={};
if (mode==='missing-logic') {
  swap('fuel=650_000_000,workspaceFiles','fuel=650_000_000,workspaceFiles,localFixtureZip');
  swap('  const wasi=new WASI',`  if(!(localFixtureZip instanceof Uint8Array))throw Error('wrong fixture');
  fds.push(new PreopenDirectory('/dependency',[['logic-stack.zip',new File(localFixtureZip,{readonly:true})]]));
  const wasi=new WASI`);
  const code=pin(join(logicDir,'logic_canary.py'),'39e16dad4998f0dcddb0f09436ed1a5fd39c195837d3a39460ae9cff86786ae2');
  options={localFixtureZip:new Uint8Array(pin(archive,'f0b750357ede840771ab594a4245e920fe87ce549eea47d13fe7350d20df4599'))};
  source='import sys\nINPUT_ARCHIVE="/dependency/logic-stack.zip"\nsys.path.insert(0,INPUT_ARCHIVE)\n'+code.toString('utf8');
} else {
  source=pin(join(here,'sympy_canary.py'),'08ce09e397a48b60c92e32554901bc2caafba8c72557f8323b25d8467ba81d20').toString('utf8');
}
globalThis.fetch=()=>{throw Error('archived offline verification');};
const {createWasiRunner}=await import('data:text/javascript;base64,'+Buffer.from(shim).toString('base64'));
const run=createWasiRunner(new WebAssembly.Module(wasm),new Uint8Array(stdlib));
const start=performance.now();
const result=run(source,options);
const report={scope:'archived_local_wasi_only_no_hosted_route',mode,source_sha256:sha(source),
 stdout_bytes:Buffer.byteLength(result.stdout),stdout_sha256:sha(result.stdout),exit_code:result.exit_code,
 termination:result.termination,python:result.python_version,fuel:result.fuel_used,elapsed_ms:Math.round(performance.now()-start),
 stderr_bytes:Buffer.byteLength(result.stderr),stderr_sha256:sha(result.stderr)};
if (mode==='missing-logic') {
  assert.equal(result.exit_code,1,JSON.stringify(result));
  assert.equal(result.termination,null);
  assert.equal(result.stdout,'');
  const final=result.stderr.trimEnd().split('\n').at(-1);
  assert.equal(final,"ModuleNotFoundError: No module named 'typing_extensions'",result.stderr);
  report.error=final;
  report.dependency_zip_sha256=sha(options.localFixtureZip);
} else {
  assert.equal(result.exit_code,0,JSON.stringify(result));
  assert.equal(result.termination,null);
  assert.equal(result.stderr,'');
  assert.equal(sha(result.stdout),'f902ca0a65787c3817724fc4971cfc096185dd3a1c5a024abbf430156cb738d8');
  const parsed=JSON.parse(result.stdout);
  assert.deepEqual(parsed,{factor:'(x - 2)*(x - 1)*(x + 1)*(x + 2)',integral:'25/12',mpmath:'1.3.0',
    sqrt2_80:'1.4142135623730950488016887242096980785696718753769480731766797379907324784621070',sympy:'1.14.0'});
  report.values=parsed;
}
console.log(JSON.stringify(report));
