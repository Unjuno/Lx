// Verify retained results only. No Python, WASM or network access.
import {readFileSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {join} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";

const dir = fileURLToPath(new URL(".", import.meta.url));
const out = process.argv[2] || dir;
const sha = bytes => createHash("sha256").update(bytes).digest("hex");
const read = (p, root=dir) => readFileSync(join(root,p), "utf8");
const pins = JSON.parse(read("provenance.json"));
for (const [file,hash] of Object.entries(pins.fixtures)) assert.equal(sha(read(file)),hash,file);
assert.equal(sha(read("tree_shap.py")),pins.kernel.extracted_sha256);
assert.equal(sha(read("SHAP-LICENSE")),pins.kernel.license_sha256);
if (!process.argv[2]) assert.equal(sha(read("terminal.json")),pins.guest.terminal_sha256);
const attempt = JSON.parse(read("attempt.json",out));
const terminal = JSON.parse(read("terminal.json",out));
const cases = ["xgb-legacy", "xgb-interaction", "lgb-legacy", "lgb-interaction"];
assert.equal(attempt.scope,"archived-local-wasi");
assert.equal(sha(read("profile.json")),attempt.profile_sha256);
assert.equal(sha('"""'+read("SHAP-LICENSE")+'"""\n'+read("guest.py")),attempt.code_sha256);
assert.equal(sha(read("attempt.json",out)),terminal.attempt_sha256);
assert.equal(terminal.exit_code,0);
assert.equal(terminal.termination,null);
assert.equal(terminal.stderr,"");
assert.equal(terminal.python_version,"3.15.2");
assert.equal(attempt.fuel,650_000_000);
assert(Number.isSafeInteger(terminal.fuel_used) && terminal.fuel_used > 0 && terminal.fuel_used <= attempt.fuel);
assert.equal(sha(terminal.stdout),terminal.stdout_sha256);
assert.equal(Buffer.byteLength(terminal.stdout),terminal.stdout_bytes);
const result = JSON.parse(terminal.stdout);
assert.deepEqual(Object.keys(result).sort(), [...cases].sort());
const expectedFiles = ["lx_trees.py", "tree_shap.py"].map(name => ({name,content:read(name)}));
const abs = (x,y) => {
  assert(Number.isFinite(x) && Number.isFinite(y));
  return Math.abs(x-y);
};
const report = {};
for (const id of cases) {
  const name = id+".json";
  const {kind,model,rows,reference} = JSON.parse(read(name));
  expectedFiles.push({name,content:JSON.stringify({kind,model,rows})});
  const {score,contributions} = result[id];
  const n = rows.length, tol = kind==="xgb" ? 1e-6 : 1e-12;
  for (const a of [score,contributions,reference.score,reference.contributions]) assert.equal(a.length,n);
  let prediction=0, shap=0, additivity=0;
  for (let i=0;i<n;i++) {
    prediction = Math.max(prediction,abs(score[i],reference.score[i]));
    const row = contributions[i], target = reference.contributions[i];
    assert.equal(row.length,rows[i].length+1);
    assert.equal(row.length,target.length);
    for(let j=0;j<row.length;j++) shap=Math.max(shap,abs(row[j],target[j]));
    additivity=Math.max(additivity,abs(score[i],row.reduce((a,b)=>a+b,0)));
  }
  assert(Math.max(prediction,shap,additivity)<=tol,id);
  report[id]={rows:n,prediction,shap,additivity,tolerance:tol};
}
assert.deepEqual(attempt.workspace,expectedFiles.map(({name,content})=>({
  name,bytes:Buffer.byteLength(content),sha256:sha(content)
})));
console.log(JSON.stringify({verified:"saved-tree-ml-only",guest_execution:false,report},null,2));
