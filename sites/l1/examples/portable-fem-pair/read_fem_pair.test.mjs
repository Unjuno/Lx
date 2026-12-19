import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import test from "node:test";

import { readFemPair } from "./read_fem_pair.mjs";
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
const requestId = "fixture-outer-fem";
const jobId = "1".repeat(32), attemptId = "2".repeat(32);
const projectId = "3".repeat(64), expectedFingerprint = "4".repeat(64);
const expectedInputSha256 = hash(Buffer.from("synthetic input"));
const byJob = { jobId, attemptId, projectId, expectedFingerprint, expectedInputSha256 };
const byReceipt = { requestId, projectId, expectedFingerprint, expectedInputSha256 };
const metricsName = "fem-metrics", fieldName = "fem-field";
const fieldBytes = Buffer.from('<VTKFile type="UnstructuredGrid"><!--' + "a".repeat(8200) +
  "--></VTKFile>\n");
const fieldDigest = hash(fieldBytes);
const expectedMetrics = {
  schema: "lx.portable-fem-result/v1",
  mode: "heat",
  input_sha256: expectedInputSha256,
  vtu_sha256: fieldDigest,
  points: 81,
  triangles: 128,
  temperature: Array.from({ length: 9 }, (_, y) => Array.from({ length: 9 }, (_, x) => x + y / 8)),
  l2_error: null,
  flux_max: 1.25,
};
const metricsBytes = obj => Buffer.from(JSON.stringify(obj) + "\n");
const resultCall = ["runner_result", { job_id: jobId }];
const artifactCall = (name, offset, length) => ["runner_output_read", {
  job_id: jobId, name, offset, length,
}];
const receiptCall = ["runner_request_receipt", {
  request_id: requestId, expected_fingerprint: expectedFingerprint,
}];

function synthetic({ metrics = metricsBytes(expectedMetrics), field = fieldBytes,
  changeResult, changeChunk, changeReceipt } = {}) {
  const calls = [];
  let resultCount = 0;
  const payloads = new Map([[metricsName, metrics], [fieldName, field]]);
  const describe = (name, bytes) => ({ name, bytes: bytes.length,
    mime_type: "application/octet-stream", sha256: hash(bytes), dataset_id: hash(bytes) });
  const result = {
    job_id: jobId, attempt_id: attemptId, state: "succeeded", stop_observed: true,
    execution_manifest: {
      request_fingerprint: expectedFingerprint, project: { project_id: projectId },
      result_retention: "archived",
      outputs: [{ name: metricsName, max_bytes: 8192 }, { name: fieldName, max_bytes: 16384 }],
    },
    result: { exit_code: 0, binary_outputs: [...payloads].map(([n, b]) => describe(n, b)) },
  };
  const call = async (name, args) => {
    calls.push([name, args]);
    if (name === "runner_request_receipt") {
      const receipt = {
        request_id: requestId, request_fingerprint: expectedFingerprint, dispatch: "not_requested",
        job_id: jobId, attempt_id: attemptId, state: "succeeded", stop_observed: true,
      };
      return changeReceipt ? changeReceipt(receipt) : receipt;
    }
    if (name === "runner_result") {
      const reply = structuredClone(result);
      resultCount++;
      return changeResult ? changeResult(reply, resultCount) : reply;
    }
    if (name === "runner_output_read") {
      const bytes = payloads.get(args.name);
      const part = bytes.subarray(args.offset, args.offset + args.length);
      const reply = { ...describe(args.name, bytes), job_id: jobId, attempt_id: attemptId,
        offset: args.offset, length: args.length, chunk_sha256: hash(part), base64: part.toString("base64") };
      return changeChunk ? changeChunk(reply) : reply;
    }
    throw Error("unexpected method: " + name);
  };
  return { call, calls };
}

test("returns both bounded artifacts on one job and attempt, reading ranges only", async () => {
  const t = synthetic();
  const out = await readFemPair(t.call, byJob);
  assert.deepEqual([out.jobId, out.attemptId], [jobId, attemptId]);
  assert.equal(out.metrics.sha256, hash(metricsBytes(expectedMetrics)));
  assert.equal(out.field.sha256, fieldDigest);
  assert.deepEqual(out.metrics.bytes, metricsBytes(expectedMetrics));
  assert.deepEqual(out.field.bytes, fieldBytes);
  assert.deepEqual(t.calls, [resultCall, artifactCall(metricsName, 0, out.metrics.bytes.length),
    resultCall, artifactCall(fieldName, 0, 8192), artifactCall(fieldName, 8192, fieldBytes.length - 8192)]);
});

test("recovering from an original receipt still uses the same attempt and reads the receipt once", async () => {
  const t = synthetic({ metrics: metricsBytes({ ...expectedMetrics, mode: "legacy-sine", l2_error: 0.042 }) });
  const out = await readFemPair(t.call, byReceipt);
  assert.deepEqual([out.metrics.jobId, out.field.attemptId], [jobId, attemptId]);
  assert.deepEqual(t.calls[0], receiptCall);
  assert.equal(t.calls.filter(([method]) => method === receiptCall[0]).length, 1);
});

test("invalid input pin or missing project is refused locally", async () => {
  const t = synthetic();
  await assert.rejects(readFemPair(t.call, { ...byJob, expectedInputSha256: "missing" }));
  await assert.rejects(readFemPair(t.call, { ...byJob, projectId: undefined }));
  assert.deepEqual(t.calls, []);
});

for (const [reason, mutation] of [
  ["wrong input", { input_sha256: "0".repeat(64) }],
  ["wrong grid", { points: 64 }],
  ["nonexistent encoding", { schema: "other" }],
  ["finite numeric fields required", { flux_max: "nan" }],
  ["temperature must be 9x9", { temperature: [[7, 8]] }],
  ["wrong mode", { mode: "mystery" }],
  ["inconsistent mode/l2_error", { l2_error: 0 }],
  ["extra fields", { field_id: "unregistered" }],
]) {
  test("does not try the field when metrics have " + reason, async () => {
    const t = synthetic({ metrics: metricsBytes({ ...expectedMetrics, ...mutation }) });
    await assert.rejects(readFemPair(t.call, byJob));
    assert.equal(t.calls.some(([, args]) => args.name === fieldName), false);
  });
}

test("does not accept two JSON spellings of the same metrics key", async () => {
  const dup = metricsBytes(expectedMetrics).toString("utf8").replace(
    '"mode":"heat"', '"mo\\u0064e":"heat","mode":"heat"');
  assert.equal(JSON.parse(dup).mode, "heat");
  const t = synthetic({ metrics: Buffer.from(dup) });
  await assert.rejects(readFemPair(t.call, byJob));
  assert.equal(t.calls.some(([, args]) => args.name === fieldName), false);
});

for (const [why, spec] of [
  ["metrics and VTU swapped", { metrics: fieldBytes.subarray(0, 300), field: metricsBytes(expectedMetrics) }],
  ["different VTU with a valid range/hash", { field: Buffer.from("<VTKFile>other</VTKFile>") }],
  ["a field result from a new attempt", { changeResult: (r, n) => n === 2 ? { ...r, attempt_id: "f".repeat(32) } : r }],
  ["a field chunk from another attempt", { changeChunk: r => r.name === fieldName ? { ...r, attempt_id: "f".repeat(32) } : r }],
  ["a field missing at the start", { changeResult: r => { r.result.binary_outputs.pop(); return r; } }],
  ["an increased field limit", { changeResult: r => { r.execution_manifest.outputs[1].max_bytes = 32768; return r; } }],
  ["a file above the fixed field cap", { changeResult: r => { r.result.binary_outputs[1].bytes = 16385; return r; } }],
  ["a wrong original receipt", { changeReceipt: r => ({ ...r, request_fingerprint: "f".repeat(64) }) }],
]) {
  test("returns no pair on " + why, async () => {
    const t = synthetic(spec);
    await assert.rejects(readFemPair(t.call, why === "a wrong original receipt" ? byReceipt : byJob));
    assert(t.calls.every(([n]) => ["runner_result", "runner_request_receipt", "runner_output_read"].includes(n)));
  });
}

test("refuses oversize metadata before requesting binary ranges", async () => {
  const t = synthetic({ changeResult: r => { r.result.binary_outputs[0].bytes = 8193; return r; } });
  await assert.rejects(readFemPair(t.call, byJob));
  assert.deepEqual(t.calls, [resultCall]);
});
