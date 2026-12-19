import { strict as assert } from 'node:assert';
import test from 'node:test';
import { ARCHIVED_RESULT_NAME, attachArchivedResult } from './archive-readback.mjs';

const build = 'a'.repeat(64);
const jobId = 'job_demo_01';
const attempt = 'a_demo_02';
const olderTool = { name: 'runner_result', inputSchema: { type: 'object' } };
const row = (fields = {}) => ({
  job_id: jobId,
  attempt_id: attempt,
  runtime_build: build,
  state: 'succeeded',
  execution_stop_observed: true,
  result: { stdout: 'real archive output\n', exit_code: 0 },
  ...fields,
});

function setup(archiveLoader) {
  const counts = { archive: 0, ordinary: 0 };
  const ownerScope = { internal: 'test auth context' };
  const oldTools = [olderTool];
  const endpoint = attachArchivedResult({
    tools: oldTools,
    callTool(name, args, context) {
      counts.ordinary++;
      assert.equal(context, ownerScope);
      return { name, args, stdout: 'hot-only output\n' };
    },
    readArchivedTerminal(id, context) {
      counts.archive++;
      assert.equal(context, ownerScope);
      return archiveLoader(id);
    },
  });
  return { endpoint, counts, ownerScope, oldTools };
}
const read = (x, args = { job_id: jobId }) =>
  x.endpoint.callTool(ARCHIVED_RESULT_NAME, args, x.ownerScope);

test('normal result and existing Tools are unchanged; new name is read-only', () => {
  const x = setup(() => { throw Error('do not touch archive'); });
  assert.deepEqual(x.oldTools, [olderTool]);
  assert.equal(x.endpoint.tools[0], olderTool);
  assert.equal(x.endpoint.tools[1].name, 'runner_archived_result');
  assert.equal(x.endpoint.tools[1].annotations.readOnlyHint, true);
  assert.equal(x.endpoint.tools[1].inputSchema.additionalProperties, false);
  assert.equal(x.endpoint.callTool('runner_result', { job_id: jobId }, x.ownerScope).stdout,
               'hot-only output\n');
  assert.deepEqual(x.counts, { archive: 0, ordinary: 1 });
});

test('archive-only success ignores a different hot result and re-reads the original attempt', async () => {
  const terminal = row();
  const x = setup(async id => {
    assert.equal(id, jobId);
    return terminal;
  });
  const args = { job_id: jobId, expected_attempt_id: attempt, expected_runtime_build: build };
  const first = await read(x, args);
  const second = await read(x, args);
  assert.equal(first.evidence_schema, 'lx.archived-result/v1');
  assert.equal(first.read_source, 'retained_archive');
  assert.equal(first.job_id, jobId);
  assert.equal(first.attempt_id, attempt);
  assert.equal(first.runtime_build, build);
  assert.deepEqual(first.result, terminal.result);
  assert.equal(first.result.stdout, 'real archive output\n');
  assert.deepEqual(second, first);
  assert.deepEqual(x.counts, { archive: 2, ordinary: 0 });
});

test('missing archive never substitutes a successful hot result', async () => {
  const x = setup(() => null);
  assert.deepEqual(await read(x), { code: 'archive_result_not_found', safe_to_retry: false });
  assert.deepEqual(x.counts, { archive: 1, ordinary: 0 });
});

test('wrong archived identity or incomplete terminal fails closed', async () => {
  for (const bad of [
    row({job_id: 'job_other'}), row({execution_stop_observed: false}),
    row({state: 'running'}), row({attempt_id: null}), row({runtime_build: 'local'}),
    row({result: null}), row({result: []}),
  ]) {
    const x = setup(() => bad);
    assert.deepEqual(await read(x), { code: 'archive_result_integrity_error', safe_to_retry: false });
    assert.deepEqual(x.counts, { archive: 1, ordinary: 0 });
  }
});

test('wrong expected original attempt or execution build hides result', async () => {
  for (const expected of [{expected_attempt_id: 'a_other'}, {expected_runtime_build: 'b'.repeat(64)}]) {
    const x = setup(() => row());
    assert.deepEqual(await read(x, { job_id: jobId, ...expected }),
                     { code: 'archive_result_identity_mismatch', safe_to_retry: false });
    assert.deepEqual(x.counts, { archive: 1, ordinary: 0 });
  }
});

test('malformed arguments never reach the keyed archive reader', async () => {
  const x=setup(() => row());
  for (const bad of [null, {}, [], { job_id: '' }, { job_id: 'job/path' },
    { job_id: jobId, storage_key: 'unknown' }, { job_id: jobId, expected_runtime_build: 'bad' }]) {
    assert.deepEqual(await read(x, bad), { code: 'invalid_archive_result_request', safe_to_retry: false });
  }
  assert.deepEqual(x.counts, { archive: 0, ordinary: 0 });
});

test('backend failure is redacted; failed stopped jobs are valid diagnostic reads', async () => {
  const failed = setup(() => { throw new Error('secret provider error test'); });
  assert.deepEqual(await read(failed), { code: 'archive_result_unavailable', safe_to_retry: false });
  assert.equal(failed.counts.ordinary, 0);
  const x = setup(() => row({ state: 'failed', result: { exit_code: 1, stdout: '', stderr: 'owned result' } }));
  assert.equal((await read(x)).result.exit_code, 1);
});

test('already-registered name is rejected; duplicate handlers are not silently replaced', () => {
  assert.throws(() => attachArchivedResult({
    tools: [{ name: ARCHIVED_RESULT_NAME }], callTool() {}, readArchivedTerminal() {},
  }), /already registered/);
});
