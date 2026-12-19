import { createHash } from "node:crypto";

const is = (pattern, value) => typeof value === "string" && pattern.test(value);
const id = /^[a-f0-9]{32}$/;
const hash = /^[a-f0-9]{64}$/;
const request = /^[A-Za-z0-9_-]{1,80}$/;
const name = /^[a-z0-9][a-z0-9_-]{0,31}$/;
const mime = "application/octet-stream";
const sha = bytes => createHash("sha256").update(bytes).digest("hex");
const one = (list, entry) => {
  if (!Array.isArray(list)) return undefined;
  const matches = list.filter(x => x?.name === entry);
  return matches.length === 1 ? matches[0] : undefined;
};
const check = (condition, reason) => {
  if (!condition) throw new Error("LX mesh VTU readback: " + reason);
};

// The caller supplies an existing, authorized read-only MCP adapter returning
// the decoded tool-result object. This helper never submits, retries, or saves.
export async function readNamedVtu(callTool, {
  jobId, requestId, expectedFingerprint, attemptId, projectId, outputName = "mesh-vtu",
} = {}) {
  check(typeof callTool === "function", "a tool adapter is required");
  check((jobId === undefined) !== (requestId === undefined), "choose a job ID or the original request ID");
  check(is(hash, expectedFingerprint), "the original request fingerprint is required");
  check(attemptId === undefined || is(id, attemptId), "invalid attempt ID");
  check(projectId === undefined || is(hash, projectId), "invalid project ID");
  check(is(name, outputName), "invalid output name");
  if (jobId === undefined) {
    check(is(request, requestId), "invalid original request ID");
    const receipt = await callTool("runner_request_receipt", {
      request_id: requestId, expected_fingerprint: expectedFingerprint,
    });
    check(receipt && !receipt.code && receipt.request_id === requestId &&
      receipt.request_fingerprint === expectedFingerprint && receipt.dispatch === "not_requested" &&
      is(id, receipt.job_id), "receipt unavailable or did not match; do not resubmit");
    check(receipt.state === "succeeded" && receipt.stop_observed === true &&
      is(id, receipt.attempt_id), "the original receipt does not show a completed attempt");
    check(attemptId === undefined || attemptId === receipt.attempt_id, "receipt attempt mismatch");
    jobId = receipt.job_id;
    attemptId = receipt.attempt_id;
  }
  check(is(id, jobId), "invalid job ID");

  const done = await callTool("runner_result", { job_id: jobId });
  check(done && !done.code && done.job_id === jobId && is(id, done.attempt_id) &&
    (attemptId === undefined || done.attempt_id === attemptId), "result job or attempt mismatch");
  check(done.state === "succeeded" && done.stop_observed === true &&
    done.result?.exit_code === 0, "the attempt did not finish successfully");
  attemptId = done.attempt_id;
  const manifest = done.execution_manifest;
  check(manifest?.request_fingerprint === expectedFingerprint &&
    (projectId === undefined || manifest.project?.project_id === projectId),
  "result execution identity mismatch");
  check(manifest.result_retention === "archived", "the result was not opted into archival");
  const limits = one(manifest.outputs, outputName);
  const file = one(done.result.binary_outputs, outputName);
  const bytes = file?.bytes;
  const artifact = file?.sha256;
  check(Number.isSafeInteger(limits?.max_bytes) && limits.max_bytes > 0 &&
    limits.max_bytes <= 65_536 && Number.isSafeInteger(bytes) && bytes > 0 &&
    bytes <= limits.max_bytes && is(hash, artifact) && file.dataset_id === artifact &&
    file.mime_type === mime, "named output metadata or size did not match");

  const chunks = [];
  for (let offset = 0; offset < bytes; offset += 8192) {
    const length = Math.min(bytes - offset, 8192);
    const piece = await callTool("runner_output_read", {
      job_id: jobId, name: outputName, offset, length,
    });
    check(piece && !piece.code && piece.job_id === jobId && piece.attempt_id === attemptId &&
      piece.name === outputName && piece.offset === offset && piece.length === length &&
      piece.bytes === bytes && piece.sha256 === artifact && piece.dataset_id === artifact &&
      piece.mime_type === mime, "output range did not match the verified attempt");
    check(typeof piece.base64 === "string" && piece.base64.length === 4 * Math.ceil(length / 3),
      "output range did not contain the declared bytes");
    const chunk = Buffer.from(piece.base64, "base64");
    check(chunk.length === length && chunk.toString("base64") === piece.base64 &&
      sha(chunk) === piece.chunk_sha256, "output range failed base64 or checksum verification");
    chunks.push(chunk);
  }

  const complete = Buffer.concat(chunks, bytes);
  check(sha(complete) === artifact, "complete VTU checksum mismatch");
  return { jobId, attemptId, sha256: artifact, bytes: complete };
}
