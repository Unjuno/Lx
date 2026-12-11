import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const projectRoot = resolve(fileURLToPath(new URL("..", import.meta.url)));
const workerPath = resolve(projectRoot, "dist/server/index.js");
const manifestPath = resolve(projectRoot, "dist/.openai/hosting.json");

const [source, manifest] = await Promise.all([
  readFile(workerPath, "utf8"),
  readFile(manifestPath, "utf8"),
]);
JSON.parse(manifest);

// Sites imports a compiled WebAssembly.Module as a default export. Reproduce
// that platform binding in Node, and resolve lazy JS imports by file URL.
const fixed = await readFile(resolve(projectRoot, "dist/server/l1-fixed.wasm"));
const prepared = source
  .replace('import l1FixedModule from "./l1-fixed.wasm";',
    `const l1FixedModule = new WebAssembly.Module(Uint8Array.from(${JSON.stringify([...fixed])}));`)
  .replace(/import\("(\.\/[^"]+)"\)/g, (_, specifier) =>
    `import(${JSON.stringify(new URL(specifier,pathToFileURL(workerPath)).href)})`);
const moduleUrl = `data:text/javascript;base64,${Buffer.from(prepared).toString("base64")}`;
const workerModule = await import(moduleUrl);
assert.equal(
  typeof workerModule.default?.fetch,
  "function",
  `${pathToFileURL(workerPath)} must export default.fetch`,
);

const catalog=await workerModule.researchCall({},'runner_capabilities',{});
const spec=JSON.parse(await readFile(resolve(projectRoot,'fixtures/site-wasi/runtime-archive.json'),'utf8'));
const summary=({compressed_bytes,compressed_sha256,zip_bytes,zip_sha256})=>({compressed_bytes,compressed_sha256,zip_bytes,zip_sha256});
assert.deepEqual(catalog.default.runtime_archive.python,summary(spec.python));
assert.deepEqual(catalog.default.runtime_archive.fonts,summary(spec.fonts));
assert.ok(!catalog.default.packages.scipy.not_bundled.includes('spatial'));
assert.ok(catalog.default.packages.scipy.partial_modules.includes('spatial'));
console.log("Worker ESM and read-only catalog match the packaged archive descriptor");

// Exercise the Worker wire path without a Site, connector refresh, or guest rerun.
const jobId='1'.repeat(32),attempt='2'.repeat(32),finished=Date.now();
const sample=Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a1P8AAAAASUVORK5CYII=','base64');
const artifact={filename:'plot.png',mime_type:'image/png',bytes:sample.length,width:1,height:1,
 sha256:Buffer.from(await crypto.subtle.digest('SHA-256',sample)).toString('hex')};
const result={exit_code:0,artifact};
const receipt={job_id:jobId,attempt_id:attempt,finished_at:finished,stop_observed:true,outcome:{state:'succeeded',result}};
const state={active:null,requests:[],past:[{id:jobId,attempt_id:attempt,finished_at:finished,stop_observed:true,state:'succeeded',result}]};
const bucket={get:async key=>{
 if(key.endsWith('/state.json'))return {json:async()=>state};
 if(key.endsWith('/terminal/'+jobId+'/'+attempt+'.json'))return {json:async()=>receipt};
 if(key.endsWith('/artifacts/'+jobId+'/'+attempt+'/'+artifact.sha256))return {size:sample.length,arrayBuffer:async()=>new Uint8Array(sample).buffer};
 return null;
}};
for(const name of ['runner_result','runner_artifact_read']){
 const req=new Request('https://example.invalid/mcp',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',method:'tools/call',id:1,params:{name,arguments:{job_id:jobId}}})});
 const r=(await (await workerModule.default.fetch(req,{PROBE_LOG:bucket})).json()).result;
 assert.equal(r.content[0].type,'resource');
 assert.equal(r.content[0].resource.mimeType,'image/png');
 assert.deepEqual(Buffer.from(r.content[0].resource.blob,'base64'),sample);
 assert.ok(!JSON.stringify(r.structuredContent).includes(r.content[0].resource.blob));
}
console.log('MCP runner_result and runner_artifact_read return the same real PNG bytes');
