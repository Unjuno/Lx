import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import fs from "node:fs";
import test from "node:test";

import { readNamedVtu } from "./read_named_vtu.mjs";
const oldName = "legacy_triangle_vtu", newName = "mesh-vtu";
const fixture = JSON.parse(fs.readFileSync(
  process.env.LX_LEGACY_VTU_FIXTURE ??
    new URL("../legacy-meshio-named-vtu/triangle-a.terminal.json", import.meta.url), "utf8"));
const original = Buffer.from(fixture.saved_fixture_base64, "base64");
const originalSha = "db4b592e1e0a1495488bf5cf146636ca281dd9480dc5b020432b4fd98cbe55bd";
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
const selector = {
  projectId: fixture.execution_manifest.project.project_id,
  expectedFingerprint: fixture.receipt.request_fingerprint,
  jobId: fixture.job_id,
  attemptId: fixture.attempt_id, outputName: oldName,
};
const recovery = {
  projectId: selector.projectId, expectedFingerprint: selector.expectedFingerprint,
  requestId: fixture.request_id, outputName: oldName,
};
const resultQuery = ["runner_result", { job_id: selector.jobId }];
const receiptQuery = ["runner_request_receipt", {
  request_id: fixture.request_id, expected_fingerprint: selector.expectedFingerprint,
}];
const outputQuery = (offset, length, name = oldName) => ["runner_output_read", {
  job_id: selector.jobId, name, offset, length,
}];

function localTranscript({ bytes = original, change = {}, name = oldName } = {}) {
  const artifact = {
    ...fixture.named_output, name, bytes: bytes.length, sha256: hash(bytes), dataset_id: hash(bytes),
  };
  const manifest = structuredClone(fixture.execution_manifest);
  manifest.outputs[0].name = name;
  if (bytes.length > 4096) manifest.outputs[0].max_bytes = bytes.length;
  const calls = [];
  const result = {
    site: "L1", job_id: selector.jobId, attempt_id: selector.attemptId,
    state: fixture.state, stop_observed: fixture.stop_observed,
    execution_manifest: manifest,
    result: {
      exit_code: fixture.exit_code, stdout: fixture.stdout, stderr: fixture.stderr,
      binary_outputs: [artifact],
    },
  };
  return {
    calls,
    call: async (tool, args) => {
      calls.push([tool, args]);
      if (tool === receiptQuery[0]) return change.receipt?.(structuredClone(fixture.receipt)) ??
        structuredClone(fixture.receipt);
      if (tool === resultQuery[0]) return change.result?.(structuredClone(result)) ??
        structuredClone(result);
      if (tool === "runner_output_read") {
        const part = bytes.subarray(args.offset, args.offset + args.length);
        const output = {
          ...artifact, job_id: selector.jobId, attempt_id: selector.attemptId,
          offset: args.offset, length: args.length, chunk_sha256: hash(part),
          base64: part.toString("base64"),
        };
        return change.output?.(output, part) ?? output;
      }
      throw new Error("not a read call: " + tool);
    },
  };
}

test("retrieves the 955 real archived VTU bytes from the known job", async () => {
  const t = localTranscript();
  const result = await readNamedVtu(t.call, selector);
  assert.deepEqual(t.calls, [resultQuery, outputQuery(0, 955)]);
  assert.deepEqual(result.bytes, original);
  assert.equal(result.sha256, originalSha);
  assert.equal(result.jobId, selector.jobId);
  assert.equal(result.attemptId, selector.attemptId);
});

test("defaults to the new mesh-vtu name and permits the non-project entry", async () => {
  const t = localTranscript({ name: newName, change: { result: r => {
    delete r.execution_manifest.project; return r;
  } } });
  const { projectId, outputName, ...opts } = selector;
  const output = await readNamedVtu(t.call, opts);
  assert.deepEqual(t.calls, [resultQuery, outputQuery(0, 955, newName)]);
  assert.deepEqual(output.bytes, original);
});

test("two sessions recover the same artifact without submission, in 8192-byte ranges", async () => {
  const bytes = Buffer.concat([original, Buffer.from("<!--" + "x".repeat(7500) + "-->")]);
  assert.equal(bytes.length, 8462);
  const a = localTranscript({ bytes }), b = localTranscript({ bytes });
  const first = await readNamedVtu(a.call, recovery);
  const second = await readNamedVtu(b.call, recovery);
  const expected = [receiptQuery, resultQuery, outputQuery(0, 8192), outputQuery(8192, 270)];
  assert.deepEqual(a.calls, expected);
  assert.deepEqual(b.calls, expected);
  assert.deepEqual(first.bytes, bytes);
  assert.deepEqual(second, first);
});

for (const [description, invalidReceipt] of [
  ["not found", () => ({ code: "receipt_not_found", safe_to_retry: false })],
  ["from another request", r => ({ ...r, request_id: "wrong-123" })],
  ["with a different request hash", r => ({ ...r, request_fingerprint: "f".repeat(64) })],
  ["without a terminal stop", r => ({ ...r, state: "queued", stop_observed: false })],
]) {
  test("stops after receipt lookup when the receipt is " + description, async () => {
    const t = localTranscript({ change: { receipt: invalidReceipt } });
    await assert.rejects(readNamedVtu(t.call, recovery));
    assert.deepEqual(t.calls, [receiptQuery]);
  });
}

for (const [description, invalidResult] of [
  ["wrong job", r => ({ ...r, job_id: "f".repeat(32) })],
  ["wrong attempt", r => ({ ...r, attempt_id: "f".repeat(32) })],
  ["failed result", r => ({ ...r, state: "failed" })],
  ["stopped flag missing", r => ({ ...r, stop_observed: false })],
  ["nonzero exit", r => { r.result.exit_code = 1; return r; }],
  ["different project", r => { r.execution_manifest.project.project_id = "f".repeat(64); return r; }],
  ["different request hash", r => { r.execution_manifest.request_fingerprint = "f".repeat(64); return r; }],
  ["not opted into archival", r => { delete r.execution_manifest.result_retention; return r; }],
  ["recognizable output missing", r => { r.result.binary_outputs[0].name = "other"; return r; }],
  ["duplicate name", r => { r.result.binary_outputs.push(r.result.binary_outputs[0]); return r; }],
  ["outside declared cap", r => { r.execution_manifest.outputs[0].max_bytes = 800; return r; }],
  ["above 64 KiB", r => { r.execution_manifest.outputs[0].max_bytes = 65537; return r; }],
]) {
  test("does not fetch output on " + description, async () => {
    const t = localTranscript({ change: { result: invalidResult } });
    await assert.rejects(readNamedVtu(t.call, selector));
    assert.deepEqual(t.calls, [resultQuery]);
  });
}

for (const [description, invalidChunk] of [
  ["wrong attempt", q => ({ ...q, attempt_id: "f".repeat(32) })],
  ["wrong offset", q => ({ ...q, offset: q.offset + 1 })],
  ["wrong length", q => ({ ...q, length: q.length - 1 })],
  ["wrong whole hash declaration", q => ({ ...q, sha256: "f".repeat(64) })],
  ["wrong chunk hash", q => ({ ...q, chunk_sha256: "f".repeat(64) })],
  ["noncanonical base64", q => ({ ...q, base64: q.base64.slice(0, -1) + " " })],
  ["valid chunk hash but wrong assembled bytes", (q, b) => {
    const bad = Buffer.from(b); bad[0] ^= 1;
    return { ...q, base64: bad.toString("base64"), chunk_sha256: hash(bad) };
  }],
  ["interrupted read", () => { throw new Error("fixture transport interrupted"); }],
]) {
  test("never returns bytes or retries on " + description, async () => {
    const t = localTranscript({ change: { output: invalidChunk } });
    await assert.rejects(readNamedVtu(t.call, selector));
    assert.deepEqual(t.calls, [resultQuery, outputQuery(0, 955)]);
  });
}

test("rejects a missing selector or ambiguous job plus request locally", async () => {
  const t = localTranscript();
  await assert.rejects(readNamedVtu(t.call, { ...selector, jobId: undefined }));
  await assert.rejects(readNamedVtu(t.call, { ...selector, requestId: recovery.requestId }));
  await assert.rejects(readNamedVtu(t.call, { ...selector, expectedFingerprint: "bad" }));
  assert.deepEqual(t.calls, []);
});
