// Install only inside the existing owner-authorized LX tools dispatcher.
export const ARCHIVED_RESULT_NAME = 'runner_archived_result';

const id = value => typeof value === 'string' && /^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/.test(value);
const build = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const failure = code => ({ code, safe_to_retry: false });
const allowed = new Set(['job_id', 'expected_attempt_id', 'expected_runtime_build']);
const terminalStates = new Set(['succeeded', 'failed', 'cancelled']);

function tool() {
  return {
    name: ARCHIVED_RESULT_NAME,
    description: 'Read a stopped job directly from its retained archive. Does not read the hot ledger, dispatch, or start a job. Use the original job ID.',
    inputSchema: {
      type: 'object',
      properties: {
        job_id: {type: 'string', minLength: 1, maxLength: 128, pattern: '^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$'},
        expected_attempt_id: {type: 'string', minLength: 1, maxLength: 128, pattern: '^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$'},
        expected_runtime_build: {type: 'string', minLength: 64, maxLength: 64, pattern: '^[a-f0-9]{64}$'},
      },
      required: ['job_id'],
      additionalProperties: false,
    },
    annotations: {readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false},
  };
}

/**
 * Extend only the authenticated read route. The injected readArchivedTerminal
 * must perform the existing validated retained-storage lookup BY JOB ID. It
 * must return null if absent, not the normal mixed-source result lookup.
 * The result is the existing safe owner-facing result serialization, not raw
 * storage content. The original callTool remains untouched for all other names.
 */
export function attachArchivedResult({tools, callTool, readArchivedTerminal}) {
  if (!Array.isArray(tools) || typeof callTool !== 'function' || typeof readArchivedTerminal !== 'function') {
    throw new TypeError('an existing dispatcher and the dedicated archive reader are required');
  }
  if (tools.some(entry => entry?.name === ARCHIVED_RESULT_NAME)) {
    throw new TypeError('the archive result tool is already registered');
  }

  async function archived(args, context) {
    if (!object(args) || !Object.hasOwn(args, 'job_id') || Object.keys(args).some(k => !allowed.has(k)) ||
        !id(args.job_id) || (Object.hasOwn(args, 'expected_attempt_id') && !id(args.expected_attempt_id)) ||
        (Object.hasOwn(args, 'expected_runtime_build') && !build(args.expected_runtime_build))) {
      return failure('invalid_archive_result_request');
    }
    const {job_id: jobId, expected_attempt_id: expectedAttempt,
      expected_runtime_build: expectedBuild} = args;
    let row;
    try {
      row = await readArchivedTerminal(jobId, context);
    } catch {
      return failure('archive_result_unavailable');
    }
    if (row == null) return failure('archive_result_not_found');
    if (!object(row) || row.job_id !== jobId || !id(row.attempt_id) || !build(row.runtime_build) ||
        !terminalStates.has(row.state) || row.execution_stop_observed !== true || !object(row.result)) {
      return failure('archive_result_integrity_error');
    }
    if ((expectedAttempt !== undefined && expectedAttempt !== row.attempt_id) ||
        (expectedBuild !== undefined && expectedBuild !== row.runtime_build)) {
      return failure('archive_result_identity_mismatch');
    }
    return {
      evidence_schema: 'lx.archived-result/v1',
      read_source: 'retained_archive',
      job_id: row.job_id,
      attempt_id: row.attempt_id,
      runtime_build: row.runtime_build,
      state: row.state,
      execution_stop_observed: true,
      result: row.result,
    };
  }

  return {
    tools: [...tools, tool()],
    callTool(name, args, context) {
      return name === ARCHIVED_RESULT_NAME ? archived(args, context) : callTool(name, args, context);
    },
  };
}
