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

console.log("Artifact is valid ESM and exports default.fetch");
