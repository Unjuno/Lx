import { readNamedVtu } from "../mesh-vtu-app/read_named_vtu.mjs";

const caps = Object.freeze({ "fem-metrics": 8192, "fem-field": 16384 });
const keys = new Set([
  "schema", "mode", "input_sha256", "vtu_sha256", "points", "triangles",
  "temperature", "l2_error", "flux_max",
]);
const hex = value => typeof value === "string" && /^[a-f0-9]{64}$/.test(value);
const check = (ok, detail) => {
  if (!ok) throw Error("LX portable-FEM readback: " + detail);
};

function pairLimits(reply) {
  const declarations = reply.execution_manifest?.outputs;
  const files = reply.result?.binary_outputs;
  check(Array.isArray(declarations) && declarations.length === 2 &&
    Array.isArray(files) && files.length === 2, "the result does not declare both named outputs");
  for (const [name, cap] of Object.entries(caps)) {
    const spec = declarations.find(item => item?.name === name);
    const file = files.find(item => item?.name === name);
    check(spec?.max_bytes === cap && Number.isSafeInteger(file?.bytes) &&
      file.bytes > 0 && file.bytes <= cap, name + " has invalid metadata or size");
  }
}

function metricsLink(bytes, expectedInputSha256) {
  let text, parsed;
  try {
    text = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(bytes);
    parsed = JSON.parse(text);
  } catch {
    throw Error("LX portable-FEM readback: invalid metrics JSON");
  }
  check(text.endsWith("\n") && !/[\r\n]/u.test(text.slice(0, -1)), "metrics are not a single JSON line");
  check(parsed && typeof parsed === "object" && !Array.isArray(parsed) &&
    Object.keys(parsed).length === keys.size &&
    Object.keys(parsed).every(key => keys.has(key)), "metrics keys do not match");
  // No metrics value is an object. Count decoded JSON member names before
  // accepting JSON.parse's last-value-wins behavior for duplicate keys.
  const members = [...text.matchAll(/("(?:[^"\\]|\\[\s\S])*")(\s*:)?/gu)]
    .filter(token => token[2]).map(token => JSON.parse(token[1]));
  check(members.length === keys.size && new Set(members).size === keys.size, "duplicate metrics key");
  check(parsed.schema === "lx.portable-fem-result/v1" &&
    (parsed.mode === "legacy-sine" || parsed.mode === "heat") &&
    parsed.points === 81 && parsed.triangles === 128, "metrics identity or grid shape did not match");
  check(parsed.input_sha256 === expectedInputSha256 && hex(parsed.vtu_sha256),
    "metrics input or VTU digest did not match");
  check(Array.isArray(parsed.temperature) && parsed.temperature.length === 9 &&
    parsed.temperature.every(row => Array.isArray(row) && row.length === 9 && row.every(Number.isFinite)) &&
    Number.isFinite(parsed.flux_max) && parsed.flux_max >= 0 &&
    (parsed.mode === "heat" ? parsed.l2_error === null
      : Number.isFinite(parsed.l2_error) && parsed.l2_error >= 0), "metrics values did not match the schema");
  return parsed.vtu_sha256;
}

// An existing authorized MCP adapter is supplied by the caller. No transport,
// credentials, retries, filesystem writes, or job submission is performed here.
export async function readFemPair(callTool, {
  jobId, requestId, attemptId, projectId, expectedFingerprint, expectedInputSha256,
} = {}) {
  check(typeof callTool === "function", "a tool adapter is required");
  check(hex(projectId) && hex(expectedInputSha256), "original project and input digests are required");
  const guard = async (method, args) => {
    const reply = await callTool(method, args);
    if (method === "runner_result" && reply?.state === "succeeded") pairLimits(reply);
    return reply;
  };
  const metrics = await readNamedVtu(guard, { jobId, requestId, attemptId, projectId,
    expectedFingerprint, outputName: "fem-metrics" });
  const vtuSha256 = metricsLink(metrics.bytes, expectedInputSha256);
  const field = await readNamedVtu(guard, { jobId: metrics.jobId,
    attemptId: metrics.attemptId, projectId, expectedFingerprint, outputName: "fem-field" });
  check(field.jobId === metrics.jobId && field.attemptId === metrics.attemptId &&
    field.sha256 === vtuSha256, "metrics and VTU did not come from the same verified result pair");
  return { metrics, field, jobId: metrics.jobId, attemptId: metrics.attemptId };
}
