// The original LX loader performs actual execution only in run mode.
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { resolve, join } from "node:path";
import { pathToFileURL } from "node:url";
import { createHash } from "node:crypto";
import assert from "node:assert/strict";

const [mode, archive, rawFile, metered, profileFile, oracleFile, artifactSha, out] = process.argv.slice(2);
assert(["preflight","run"].includes(mode));
const sha = b => createHash("sha256").update(b).digest("hex");
const profile = readFileSync(profileFile);
assert.equal(sha(profile),"7dd629a1892c3f2a811d850456a1aafea8dcf0b1987aabd9d76e994c079a208a");
assert.equal(process.version, "v24.24.0");
assert.equal(sha(readFileSync(process.execPath)), "564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd");
for (const [k,v] of Object.entries(JSON.parse(profile)).filter(([k])=>k.startsWith("shim-candidate/"))) {
  assert.equal(sha(readFileSync(join(archive,k))),v,k);
}
const bytes = readFileSync(metered);
assert.equal(sha(bytes),artifactSha);
const rawBytes = readFileSync(rawFile);
const raw = await WebAssembly.compile(rawBytes);
const compiled = await WebAssembly.compile(bytes);
const imports = WebAssembly.Module.imports(compiled);
assert.deepEqual(imports,WebAssembly.Module.imports(raw));
assert(imports.length && imports.every(x=>x.module==="wasi_snapshot_preview1"&&x.kind==="function"));
assert.deepEqual(WebAssembly.Module.exports(compiled),[...WebAssembly.Module.exports(raw),{name:"__l1_remaining",kind:"global"}]);
const {createWasiRunner} = await import(pathToFileURL(resolve(archive,"shim-candidate/runtime.mjs")));
const pyZip = readFileSync(join(archive,"python315-l1.zip"));
assert.equal(sha(pyZip), JSON.parse(profile)["python315-l1.zip"]);
const run = createWasiRunner(compiled,new Uint8Array(pyZip));
const verified = {format:"PASS",import_policy:"PASS",node:process.version,profile_sha256:sha(profile),
  raw_sha256:sha(rawBytes),module_sha256:artifactSha,module_bytes:bytes.length,imports};
if (mode==="preflight") {
  console.log(JSON.stringify({...verified,guest_started:false},null,2));
} else {
  const oracle = readFileSync(oracleFile);
  assert.equal(sha(oracle),"b567a4c6694eb911be3adfdeaef38d7c94d3ada463aab592c6d6611ce962e68b");
  const fixture=readFileSync(new URL("./heldout.json",import.meta.url));
  assert.equal(sha(fixture),"26fc02684b4af55235010287905931f97a15c71f332ca8935ef741987f311d05");
  assert(fixture.length<=8192);
  const expected = JSON.parse(oracle).scores;
  assert.equal(expected.length,5);
  const fuel = 2_000_000;
  const save = (k,v) => writeFileSync(join(out,k),JSON.stringify(v,null,2)+"\n",{flag:"wx"});
  mkdirSync(out);
  save("attempt.json",{...verified,oracle_sha256:sha(oracle),fixture_sha256:sha(fixture),fuel,started_at_utc:new Date().toISOString()});
  const begin = performance.now();
  let result;
  try {
    result=run("",{fuel,workspaceFiles:[{name:"heldout.json",content:fixture.toString("utf8")}]});
  } catch (error) {
    const terminal={attempt_sha256:sha(readFileSync(join(out,"attempt.json"))),
      stop_observed:true,wasi_start_confirmed:false,loader_error:{name:error.name,message:error.message},
      elapsed_ms:+(performance.now()-begin).toFixed(3)};
    save("terminal.json",terminal);
    console.log(JSON.stringify(terminal,null,2));
    process.exit(1);
  }
  const elapsed_ms=+(performance.now()-begin).toFixed(3);
  let matched=false;
  try {
    assert.equal(result.exit_code,0);
    assert.equal(result.stderr,"");
    assert.equal(result.termination,null);
    assert(Number.isInteger(result.fuel_used)&&result.fuel_used>0&&result.fuel_used<fuel);
    assert.deepEqual(result.stdout.trim().split(/\n/).map(x=>Math.fround(Number(x))),expected.map(Math.fround));
    matched=true;
  } catch {}
  const terminal={attempt_sha256:sha(readFileSync(join(out,"attempt.json"))),stop_observed:true,
    guest_started:true,elapsed_ms,...result,matched_host_oracle:matched,
    stdout_sha256:sha(result.stdout),stdout_bytes:Buffer.byteLength(result.stdout)};
  save("terminal.json",terminal);
  console.log(JSON.stringify(terminal,null,2));
  if (!matched) process.exitCode=1;
}
