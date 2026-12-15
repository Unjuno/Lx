import asyncio
import hashlib
import sqlite3
from verify_text_result import receipt
import tempfile
import unittest
from pathlib import Path
from lx import Queue, admission

CAP = {
    'site': 'L1', 'automatic_external_execution': False,
    'default': {'tool': 'runner_submit_site_wasi', 'packages': {
        'numpy': {'status': 'bundled'}, 'torch': {'status': 'not_bundled'},
        'sklearn': {'status': 'bundled_subset', 'modules': ['tree.DecisionTreeClassifier']}}},
    'implemented_limits': {'active_jobs': 1, 'python_source_bytes': 16,
                           'wasm_guest_linear_memory_bytes': 96 << 20},
}

PIN = 'pinned_runtime_unavailable'
BUILD, JID, ATTEMPT = 'a'*64, '1'*32, '2'*32
OWNER = {**CAP, 'runtime_build':BUILD}
RID = 'lx-' + hashlib.sha256(b'a').hexdigest()
FP = hashlib.sha256(b'{"code":"print(1)","inputs":{},"language":"site-wasi-python"}').hexdigest()
MANIFEST = {'schema':'l1.execution/v1', 'runtime':'site-wasi-python', 'runtime_build':BUILD,
            'source_sha256':hashlib.sha256(b'print(1)').hexdigest(), 'source_bytes':8,
            'request_fingerprint':FP}
REMOTE = {'site':'L1', 'job_id':JID, 'state':'queued', 'execution_manifest':MANIFEST}
HOLD = {**REMOTE, 'recovery_reason':PIN, 'safe_to_retry':False, 'slot_held':True,
        'automatically_replayed':False}
RECEIPT = {'site':'L1', 'job_id':JID, 'request_id':RID, 'request_fingerprint':FP,
           'state':'succeeded', 'attempt_id':ATTEMPT, 'stop_observed':True}
RESULT = {**REMOTE, **receipt("1\n",""), 'attempt_id':ATTEMPT}

def job(id, **kw):
    return {'id': id, 'code': 'print(1)', **kw}

class TestQueue(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'q'
        self.q = Queue(self.path)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.q.db.close)

    def step(self, reply, expect=None, queue=None, cap=OWNER):
        calls = []
        async def call(name, args):
            calls.append((name, args))
            if isinstance(reply, Exception):
                raise reply
            return reply
        outcome = asyncio.run((queue or self.q).tick(call, cap))
        self.assertEqual([name for name, _ in calls], [expect] if expect else [])
        return outcome

    def test_batch_single_slot_and_hold(self):
        self.q.enqueue([job('a'), job('gpu', device='gpu'), job('b'), job('torch', packages=['torch'])])
        for local, remote in [('a', '1'), ('b', '2')]:
            self.assertEqual(self.step({'site':'L1','job_id':remote}, 'runner_submit_site_wasi'), 'submitted')
            self.assertEqual(self.step({'site':'L1','job_id':remote,'state':'succeeded'},
                                       'runner_result'), 'awaiting_stop')
            self.assertEqual(self.step({'site':'L1','job_id':remote,'state':'succeeded',
                                        'stop_observed':True}, 'runner_result'), 'collected')
        self.assertEqual(self.step({}), 'idle')
        self.assertEqual([j['state'] for j in self.q.snapshot()], ['succeeded','held','succeeded','held'])

    def test_timeout_then_restart_never_resubmits(self):
        self.q.enqueue([job('a'), job('b')])
        with self.assertRaises(TimeoutError):
            self.step(TimeoutError(), 'runner_submit_site_wasi')
        resumed = Queue(self.path)
        self.addCleanup(resumed.db.close)
        self.assertEqual(self.step({}, queue=resumed), 'awaiting_submission_receipt')
        self.assertEqual([j['state'] for j in resumed.snapshot()], ['sending', 'queued'])

    def test_busy_can_be_retried(self):
        self.q.enqueue([job('a')])
        self.assertEqual(self.step({'code':'busy'}, 'runner_submit_site_wasi'), 'awaiting_capacity')
        self.assertEqual(self.q.snapshot()[0]['state'], 'queued')
        self.assertEqual(self.step({'site':'L1','job_id':'1'}, 'runner_submit_site_wasi'), 'submitted')

    def test_dedupe_and_atomic_batch(self):
        self.q.enqueue([job('a')])
        self.q.enqueue([job('a')])
        with self.assertRaises(ValueError):
            self.q.enqueue([job('b'), job('a', code='print(2)')])
        self.assertEqual([j['id'] for j in self.q.snapshot()], ['a'])

    def test_admission(self):
        self.assertIsNone(admission(job('a', packages=['numpy','sklearn:tree.DecisionTreeClassifier']), CAP))
        self.assertTrue(admission(job('a', packages=['sklearn']), CAP))
        self.assertTrue(admission(job('a', input_bytes=1), CAP))
        self.assertTrue(admission(job('a', memory_bytes=97<<20), CAP))
        self.assertTrue(admission(job('a', code='あ'*6), CAP))
        self.assertTrue(admission(job('a'), {**CAP, 'site':'L2'}))

    def test_attempt_must_match(self):
        self.q.enqueue([job('a')])
        self.step({'site':'L1','job_id':'1','attempt_id':'x'}, 'runner_submit_site_wasi')
        self.assertEqual(self.step({'site':'L1','job_id':'1','attempt_id':'y',
                                    'state':'succeeded','stop_observed':True}, 'runner_result'),
                         'awaiting_matching_result')
        self.assertEqual(self.q.snapshot()[0]['state'], 'active')


    def test_pinned_submit_blocks_restart_and_next_job(self):
        self.q.enqueue([job('a'), job('b')])
        self.assertEqual(self.step(HOLD, 'runner_submit_site_wasi'), PIN)
        restarted = Queue(self.path)
        self.addCleanup(restarted.db.close)
        self.assertEqual(self.step({}, queue=restarted), PIN)
        a, b = restarted.snapshot()
        self.assertEqual((a['state'], a['reason'], a['remote_id'], a['pinned_build']),
                         ('active', PIN, JID, BUILD))
        self.assertIsNone(a['result'])
        self.assertEqual(b['state'], 'queued')

    def test_pinned_result_does_not_continue(self):
        self.q.enqueue([job('a')])
        self.step(REMOTE, 'runner_submit_site_wasi')
        self.assertEqual(self.step(HOLD, 'runner_result'), PIN)
        self.assertEqual(self.step({}), PIN)

    def test_legacy_unflagged_receiver_must_match_owner(self):
        self.q.enqueue([job('a')])
        self.assertEqual(self.step(REMOTE, 'runner_submit_site_wasi', cap=OWNER), 'submitted')
        wrong = {**OWNER, 'runtime_build':'f'*64}
        self.assertEqual(self.step(REMOTE, 'runner_result', cap=wrong), PIN)
        self.assertEqual(self.step({}, cap=OWNER), PIN)

    def test_wrong_site_cannot_continue_even_with_matching_build(self):
        self.q.enqueue([job('a')])
        self.step(REMOTE, 'runner_submit_site_wasi')
        self.assertEqual(self.step(REMOTE, 'runner_result', cap={**OWNER, 'site':'L2'}), PIN)
        self.assertEqual(self.step({}), PIN)

    def test_earlier_pin_survives_conflicting_hold(self):
        self.q.enqueue([job('a')])
        self.step(REMOTE, 'runner_submit_site_wasi')
        restarted = Queue(self.path)
        self.addCleanup(restarted.db.close)
        bad = {**HOLD, 'execution_manifest':{**MANIFEST, 'runtime_build':'f'*64}}
        self.assertEqual(self.step(bad, 'runner_result', queue=restarted), PIN)
        self.assertEqual(restarted.snapshot()[0]['pinned_build'], BUILD)
        self.assertEqual(self.recover(cap={**OWNER,'runtime_build':'f'*64}, reads=0), PIN)
        self.assertEqual(self.recover(), 'collected')

    def test_held_while_result_in_flight(self):
        self.q.enqueue([job('a')])
        self.step(REMOTE, 'runner_submit_site_wasi')
        peer = Queue(self.path)
        self.addCleanup(peer.db.close)
        calls = []
        async def hold(name, args):
            calls.append(name)
            return HOLD
        async def slow(name, args):
            calls.append(name)
            self.assertEqual(await peer.tick(hold, OWNER), PIN)
            return REMOTE
        self.assertEqual(asyncio.run(self.q.tick(slow, OWNER)), PIN)
        self.assertEqual(calls, ['runner_result', 'runner_result'])
        self.assertEqual(self.step({}), PIN)

    def test_stale_terminal_cannot_release_held_row(self):
        self.q.enqueue([job('a'), job('b')])
        self.step(REMOTE, 'runner_submit_site_wasi')
        peer = Queue(self.path)
        self.addCleanup(peer.db.close)
        async def hold(name, args):
            return HOLD
        async def slow(name, args):
            self.assertEqual(await peer.tick(hold, OWNER), PIN)
            return RESULT
        self.assertNotEqual(asyncio.run(self.q.tick(slow, OWNER)), 'collected')
        self.assertEqual(self.step({}), PIN)
        a, b = self.q.snapshot()
        self.assertEqual((a['state'], a['reason'], a['result'], b['state']), ('active', PIN, None, 'queued'))

    def test_racing_running_attempt_beats_stale_terminal(self):
        self.q.enqueue([job('a')])
        self.step(REMOTE, 'runner_submit_site_wasi')
        peer = Queue(self.path)
        self.addCleanup(peer.db.close)
        async def running(name, args):
            return {**REMOTE, 'state':'running', 'attempt_id':'c'*32}
        async def slow(name, args):
            self.assertEqual(await peer.tick(running, OWNER), 'awaiting_stop')
            return RESULT
        self.assertEqual(asyncio.run(self.q.tick(slow, OWNER)), 'awaiting_matching_result')
        active, = self.q.snapshot()
        self.assertEqual((active['state'],active['attempt_id'],active['result']),('active','c'*32,None))

    def test_unverified_queued_reply_cannot_continue(self):
        self.q.enqueue([job('a')])
        self.step(REMOTE, 'runner_submit_site_wasi')
        self.assertEqual(self.step({**REMOTE, 'execution_manifest':None}, 'runner_result'), PIN)
        self.assertEqual(self.step({}), PIN)

    def test_reopens_old_journal_without_discarding_ids(self):
        path = Path(self.tmp.name) / 'old.db'
        db = sqlite3.connect(path)
        db.execute("""CREATE TABLE jobs (seq INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, spec TEXT NOT NULL,
                     state TEXT NOT NULL DEFAULT 'queued', reason TEXT, remote_id TEXT, attempt_id TEXT, result TEXT)""")
        db.execute("""INSERT INTO jobs(id,spec,state,remote_id) VALUES ('a','{"id":"a","code":"print(1)"}','active',?)""", (JID,))
        db.execute("""INSERT INTO jobs(id,spec) VALUES ('b','{"id":"b","code":"print(2)"}')""")
        db.commit()
        db.close()
        q = Queue(path)
        self.addCleanup(q.db.close)
        self.assertEqual(self.step(HOLD, 'runner_result', queue=q), PIN)
        self.assertEqual(self.step({}, queue=q), PIN)
        a,b = q.snapshot()
        self.assertEqual((a['id'],a['remote_id'],a['pinned_build'],b['id'],b['state']),('a',JID,BUILD,'b','queued'))

    def test_held_during_continue_race(self):
        self.q.enqueue([job('a')])
        self.step(REMOTE, 'runner_submit_site_wasi')
        calls = []
        async def call(name, args):
            calls.append(name)
            self.assertEqual(args, {'job_id': JID})
            return REMOTE if name == 'runner_result' else HOLD
        self.assertEqual(asyncio.run(self.q.tick(call, OWNER)), PIN)
        self.assertEqual(calls, ['runner_result', 'runner_continue'])
        self.assertEqual(self.step({}), PIN)

    def test_plain_queued_and_running(self):
        self.q.enqueue([job('a')])
        self.step(REMOTE, 'runner_submit_site_wasi')
        calls = []
        async def call(name, args):
            calls.append(name)
            return REMOTE
        self.assertEqual(asyncio.run(self.q.tick(call, OWNER)), 'awaiting_stop')
        self.assertEqual(calls, ['runner_result', 'runner_continue'])
        self.assertEqual(self.step({**REMOTE, 'state':'running', 'attempt_id':ATTEMPT},
                                   'runner_result'), 'awaiting_stop')
        self.assertEqual(self.step(RESULT, 'runner_result'), 'collected')

    def recover(self, *, receipt=RECEIPT, result=RESULT, cap=OWNER, jid=JID, reads=2):
        calls = []
        async def call(name, args):
            calls.append(name)
            if name == 'runner_request_receipt':
                self.assertEqual(args, {'request_id': RID, 'expected_fingerprint': FP})
                return receipt
            self.assertEqual(args, {'job_id': JID})
            return result
        outcome = asyncio.run(self.q.recover_pinned(call, cap, jid))
        self.assertEqual(calls, ['runner_request_receipt', 'runner_result'][:reads])
        return outcome

    def test_explicit_recovery_only_with_complete_owner_proof(self):
        self.q.enqueue([job('a'), job('b')])
        self.step(HOLD, 'runner_submit_site_wasi')
        before = self.q.snapshot()
        for kwargs in ({'jid':'d'*32}, {'cap':CAP}, {'cap':{**OWNER,'runtime_build':'f'*64}}):
            self.assertEqual(self.recover(**kwargs, reads=0), PIN)
        for delta in ({'state':'queued'}, {'state':'running'}, {'stop_observed':False},
                      {'request_fingerprint':'0'*64}, {'request_id':'other'}, {'job_id':'d'*32}):
            self.assertEqual(self.recover(receipt={**RECEIPT, **delta}, reads=1), PIN)
        for delta in ({'execution_manifest':None}, {'attempt_id':'c'*32}, {'job_id':'b'*32},
                      {'stop_observed':False}, {'result':None},
                      {'result':{**RESULT['result'], 'stdout_truncated':True}},
                      {'execution_manifest':{**MANIFEST, 'source_sha256':'0'*64}},
                      {'execution_manifest':{**MANIFEST, 'runtime_build':'0'*64}},
                      {'execution_manifest':{**MANIFEST, 'request_fingerprint':'0'*64}}):
            self.assertEqual(self.recover(result={**RESULT, **delta}), PIN)
        self.assertEqual(self.q.snapshot(), before)
        self.assertEqual(self.recover(), 'collected')
        a, b = self.q.snapshot()
        self.assertEqual(a['result'], RESULT)
        self.assertIsNone(a['reason'])
        self.assertEqual(b['state'], 'queued')

    def test_unproven_owner_stays_held_even_when_ready(self):
        self.q.enqueue([job('a')])
        self.assertEqual(self.step({**HOLD, 'execution_manifest':None}, 'runner_submit_site_wasi'), PIN)
        self.assertEqual(self.recover(reads=0), PIN)
        self.assertEqual(self.step({}), PIN)
        self.assertIsNone(self.q.snapshot()[0]['result'])

    def test_recover_failed_without_turning_into_success(self):
        self.q.enqueue([job('a')])
        self.step(HOLD, 'runner_submit_site_wasi')
        failed = {**RESULT, 'state':'failed', 'result':None, 'error':'unsupported_or_invalid_program'}
        self.assertEqual(self.recover(receipt={**RECEIPT,'state':'failed'}, result=failed), 'collected')
        self.assertEqual(self.q.snapshot()[0]['state'], 'failed')

if __name__ == '__main__':
    unittest.main()
