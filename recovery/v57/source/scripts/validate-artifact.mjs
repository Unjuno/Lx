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
