// Offline accepted-input / same-size substitution controls. Never compile or start Wasm.
import assert from "node:assert/strict";
import {closeSync, ftruncateSync, mkdtempSync, openSync, rmSync, writeSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {createHash} from "node:crypto";
import {KMEANS_OVERLAY_PIN, KMEANS_WASM_PIN, readVerifiedKMeansOverlayPair}
  from "./verify-kmeans-overlay-pair.mjs";
const [overlay, original, wasm] = process.argv.slice(2);
assert.ok(overlay && original, "usage: node test-kmeans-overlay-preflight.mjs OVERLAY BASE_V59 [EXACT_METERED_WASM]");
const sha = buf => createHash("sha256").update(buf).digest("hex");
const tmp = mkdtempSync(join(tmpdir(), "lx-overlay-preflight-"));
let admitted = 0;
function admission(zip, candidate) {
  const pair = readVerifiedKMeansOverlayPair(zip, candidate);
  admitted++;
  return pair;
}
function sparse(name, header, size) {
  const file = join(tmp, name);
  const fd = openSync(file, "wx");
  try {
    assert.equal(writeSync(fd,header),header.length);
    ftruncateSync(fd,size);
  } finally { closeSync(fd); }
  return file;
}
try {
  const wrongZip = sparse("same-length-wrong-zip", Buffer.from("504b0304","hex"), 33429007);
  const wrongWasm = sparse("same-length-wrong-wasm", Buffer.from("0061736d01000000","hex"), 57189096);
  assert.throws(() => admission(wrongZip, join(tmp, "not-opened.wasm")), /overlay ZIP SHA-256 mismatch/);
  assert.throws(() => admission(overlay, wrongWasm), /metered WASM SHA-256 mismatch/);
  assert.throws(() => admission(original, join(tmp, "not-opened.wasm")), /overlay ZIP length mismatch/);
  assert.equal(admitted,0);
  const observed = {
    controls_passed:3,
    rejects_same_length_wrong_overlay_sha256:true,
    rejects_same_length_wrong_wasm_sha256:true,
    rejects_original_base_instead_of_overlay:true,
    rejected_controls_guest_starts:0,
    actual_overlay_accepted_by_hash:true,
    real_exact_pair_tested:false,
    wasm_compiled:false,
    guest_starts:0,
  };
  if (wasm) {
    const pair = admission(overlay,wasm);
    assert.equal(admitted,1);
    assert.equal(pair.pythonZip.length,33429007);
    assert.equal(pair.wasm.length,57189096);
    assert.equal(sha(pair.pythonZip),"12b6144deae974f6a89187b250455fdf76fb45093639d92ce83692579246decf");
    assert.equal(sha(pair.wasm),"0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819");
    assert.equal(KMEANS_OVERLAY_PIN.sha256,sha(pair.pythonZip));
    assert.equal(KMEANS_WASM_PIN.sha256,sha(pair.wasm));
    observed.real_exact_pair_tested=true;
    observed.controls_passed++;
  }
  console.log(JSON.stringify(observed,null,2));
} finally { rmSync(tmp,{recursive:true,force:true}); }
